; Metroid (NES) tall view runtime for the nes_vert core.
; Lives in unused cartridge RAM, copied there from bank 7 at power-on: $7400-$77EF and $7800-$7FFF.
; $77F0-$77FF belongs to the Metroids in Tourian - keep out.
; Assemble:  ca65 runtime.s && ld65 -C runtime.cfg runtime.o -o runtime.bin
        .setcpu "6502"

; ---- game variables -------------------------------------------------------
NMIStatus   = $1A
GameMode    = $1D
MainRoutine = $1E
TitleRoutine= $1F
CurrentBank = $23
SwitchUpr   = $28
RoomPtrTab  = $3B
ScrollDir   = $49          ; 0 up, 1 down, 2 left, 3 right
PageIndex   = $4B
MapPosY     = $4F
MapPosX     = $50
DoorStatus  = $56
SprPos      = $5B
InArea      = $74
ScrollY     = $FC
ScrollX     = $FD
PPUCtl      = $FF
PPUMask     = $FE
SpriteRAM   = $0200
EnY         = $0400
EnX         = $0401
EnFlags     = $0405        ; bit 1 = was on screen
TileAnim    = $0500
WorldMap    = $7000
EnStatus    = $6AF4
EnAnim      = $6AF7        ; frame, delay, reset index, index
EnNT        = $6AFB
; ---- game routines --------------------------------------------------------
WriteScroll     = $C29A
ClearNameTables = $C158
MMCWriteReg3    = $C4FA
IsSlotTaken     = $EB7A
GetEnemyData    = $EB0C
GetNameTable    = $EB85
UpdateEnemies   = $F345
DoOneEnemy2     = $F356
EnemyShots      = $F93B
DisplayBar      = $E0C1
; ---- the console's picture chip -------------------------------------------
PPUCTRL   = $2000
PPUSTATUS = $2002
PPUADDR   = $2006
PPUDATA   = $2007
; ---- vertical core --------------------------------------------------------
V_CTRL=$4100
V_PADT=$4105
V_PADB=$4106
V_HUDM=$4107
V_PFH =$4108
V_HUDH=$4109
V_BACK=$410A
V_TURBO=$410E
V_SEL =$4110
V_X   =$4111
V_Y   =$4112
V_TILE=$4113
V_ATTR=$4114
V_FX  =$4115
V_FY  =$4116
V_CLR =$4117
V_SQ  =$4120
; ---- tables in bank 7 (built by the transformer) --------------------------
TABBANK = 7
CELLID  = $9000            ; 5 areas x 1024 map screens -> id in the area
STRIPT  = $A400            ; per area 1024 bytes: up bank, up page, down bank, down page (256 each)
ATTRBASE= $B300            ; in each strip bank: 64 bytes a strip, one palette number a block
PAD     = 52
FREE    = 2                ; $410E: every instruction takes no time (nes_vert 3.0.4)
HUDUP   = 60               ; the energy display moves up this far

; ---- variables ------------------------------------------------------------
SQ      = $7D00            ; sprite parts outside the game's own picture: x, y lo, y hi, tile, attr
SQMAX   = 72
        .segment "VARS"
SQX:    .res SQMAX
SQY:    .res SQMAX
SQYH:   .res SQMAX
SQT:    .res SQMAX
SQA:    .res SQMAX
SQN:    .res 1
TallOn: .res 1
CX:     .res 1             ; map screen at the top left of the game's picture
CY:     .res 1
Horiz:  .res 1
K0:     .res 1
K1:     .res 1
K2:     .res 1
KMode:  .res 1
KX:     .res 1
KY:     .res 1
KArea:  .res 1
NewK1:  .res 1
NewK2:  .res 1
Force:  .res 1
Tick:   .res 1
; strips of the left/upper (0) and right/lower (1) screen
UPB:    .res 2
UPG:    .res 2
DNB:    .res 2
DNG:    .res 2
AbvReal:.res 1
BlwReal:.res 1
ATB:    .res 16
ZSave:  .res 16
EdgeCol:.res 1
EdgeCX: .res 1
YBlo:   .res 1             ; 16-bit line of the object being drawn, relative to the picture
YBhi:   .res 1
Free:   .res 1             ; 1 = the core lets the running enemy code take no time
Ctx:    .res 1             ; 1 = enemies, 2 = their shots
BufX:   .res 2             ; map screen held in each of the game's two room buffers
BufY:   .res 2
LoadX:  .res 1
LoadY:  .res 1
SeenA:  .res 1
SeenB:  .res 1
PrevNT: .res 1
PrevOn: .res 1
PrevBase:.res 1
Tmp:    .res 4
EnCellX:.res 6
EnCellY:.res 6
EnSpawn:.res 6
EnPar:  .res 6
EnKnown:.res 6             ; 0 = the slot was empty: whoever fills it belongs to the loaded screen
Ghost:  .res 32
VARSEND:

        .segment "LOW"
; ===========================================================================
; every frame, in the blanking period, only when the game finished its frame
; ===========================================================================
; the sprite copy: when the game has not finished its frame, keep the last complete picture
DmaHook:
        lda NMIStatus
        beq :+
        lda TallOn
        bne :++
:       lda #2
        sta $4014
:       rts

NmiHook:
        jsr WriteScroll
        lda #FREE
        sta V_TURBO
        jsr TabBank
        jsr NmiMain             ; in bank 7
        lda CurrentBank
        ora SwitchUpr
        jsr MMCWriteReg3
        lda #0
        sta V_TURBO
        rts

        .segment "BANK7"
NmiMain:
        lda GameMode
        beq :+
        jmp Scene
:       lda MainRoutine
        cmp #3
        beq @tall
        cmp #5
        beq @tall
        cmp #8
        beq @tall
        cmp #7
        beq @keep
        cmp #9
        bne @native
@keep:  lda TallOn
        bne @tall
@native:
        lda #0
        sta TallOn
        sta SQN
        sta KMode
        sta V_CTRL
        rts
@tall:  lda PPUMask             ; the game has its picture off (loading an area): so have we
        and #8
        bne :+
        sta KMode
        sta V_CTRL
        rts
:       ldx #15
:       lda $00,x
        sta ZSave,x
        dex
        bpl :-
        lda #0
        sta Force
        lda TallOn
        bne :+
        lda #1
        sta TallOn
        sta Force
        lda #0
        sta KMode               ; redraw everything
:       jsr TallViewOn
        jsr View
        inc Tick                ; blocks shot or healed inside the added area
        lda Tick
        and #7
        bne :+
        inc Force
:       ldx #$C0
:       lda TileAnim,x
        beq :+
        inc Force
:       txa
        sec
        sbc #$10
        tax
        bcs :--
        lda Horiz
        bne @h
        jsr DrawVert
        jmp @bands
@h:     jsr DrawHorz
@bands:
        ; sprite parts outside the game's own picture
        sta V_SQ
        ldx #0
:       cpx SQN
        beq :+
        lda SQX,x
        sta V_SQ+1
        lda SQY,x
        sta V_SQ+2
        lda SQYH,x
        sta V_SQ+3
        lda SQT,x
        sta V_SQ+4
        lda SQA,x
        sta V_SQ+5
        inx
        bne :-
:       ldx #15
:       lda ZSave,x
        sta $00,x
        dex
        bpl :-
        rts

TallViewOn:
        lda #PAD
        sta V_PADT
        sta V_PADB
        lda #0
        sta V_HUDM
        lda #240
        sta V_PFH
        lda #0
        sta V_HUDH
        lda #$0F
        sta V_BACK
        lda #$2F                ; on, extra sprites, no flicker, extra rows, sprites as on the console
        sta V_CTRL
        rts

        .segment "SCENES"
; ===========================================================================
; title, menus and ending: everything that is not play
; ===========================================================================
; Below the picture: its last two tile rows go on. That is ground in the title and the ending, black in
; the menus. The credits scroll, so there it is the rows to come, which are in video memory already.
; Above: black, with some more of the scene's stars. In the credits the rows that have just scrolled out.
; The game reuses their place in video memory a bit too early, so they are kept in SavedRows.
ENDING    = $1D            ; TitleRoutine from Samus on the planet to THE END
CREDITS   = 3              ; KMode while the credits scroll
BLANK     = $FF
GROUNDROW = 28
MORESTARS = 10
LASTROW   = 196           ; last tile row of the credits, counted from the first page
LASTSTAR  = 63             ; the game keeps its stars in the last sprites
SavedRows = SQX            ; 8 rows of 32 tiles; the sprite queue is not in use here
SavedPal  = SQX + $100
        .assert <SavedRows = 0, error, "SavedRows has to start a page"

Scene:  lda #0
        sta TallOn
        sta SQN
        sta V_CTRL
        lda PPUMask
        and #8
        bne :+
        sta KMode               ; the picture is off
        rts
:       jsr TallViewOn
        lda #4
        sta V_CLR               ; no edge column
        lda #$FF
        sta EdgeCol
        lda PPUCtl
        and #$FB                ; read video memory along the rows
        sta PPUCTRL

        lda TitleRoutine
        cmp #ENDING
        bne @still
        lda KMode
        cmp #CREDITS
        beq @credits
        lda #GROUNDROW + 1
        jsr FindRow
        lda PPUDATA
        cmp #BLANK
        beq @credits
@still: jsr ForgetRows
        lda #0
        sta Tmp+1               ; scroll within a tile, above and below
        sta Tmp+2
        jsr DrawAbove
        ldx #0
:       txa
        and #1
        clc
        adc #GROUNDROW
        jsr DrawBelow
        cpx #8
        bne :-
        beq @stars              ; always

@credits:
        lda KMode
        cmp #CREDITS
        beq :+
        jsr ForgetRows
        lda #CREDITS
        sta KMode
:       lda ScrollY             ; the first row above is (scroll + 4) / 8 - 7, as in a shaft
        clc
        adc #4
        pha
        and #7
        sta Tmp+1
        pla
        jsr RowOnPage
        cmp K1
        beq :+
        sta K1
        jsr SaveRow
:       jsr DrawAbove
        lda ScrollY
        and #7
        sta Tmp+2
        eor #7                  ; K2 = (scroll + 4) / 8, counted on over the pages
        cmp #4
        lda K2
        sbc #0                  ; - 1 in the second half of a tile
        clc
        adc #30
        sta KX                  ; number of the first row below
        ldx #0
        lda K2                  ; the screen blinks a few times before the credits start:
        ora ScrollY             ; show nothing until they move
        beq @end
:       stx Tmp
        txa
        clc
        adc KX
        cmp #LASTROW + 1
        bcs @end                ; what is there in video memory is an old page
        lda ScrollY
        jsr RowOnPage
        clc
        adc #30                 ; the rows after the picture
        adc Tmp
        cmp #60
        bcc :+
        sbc #60
:       jsr DrawBelow
        cpx #8
        bne :--
        beq @stars              ; always
@end:   jsr BlankBelow
        cpx #8
        bne @end

@stars: sta V_SQ
        ldx #MORESTARS - 1
        ldy #(LASTSTAR - MORESTARS + 1) * 4
:       lda SpriteRAM,y
        cmp #$EF
        bcs :+                  ; not shown now
        lda StarX,x
        sta V_SQ+1
        lda StarY,x
        sta V_SQ+2
        lda #$FF                ; above the picture
        sta V_SQ+3
        lda SpriteRAM+1,y       ; same tile and palette, so they twinkle and fade with the others
        sta V_SQ+4
        lda SpriteRAM+2,y
        sta V_SQ+5
:       iny
        iny
        iny
        iny
        dex
        bpl :--
        lda PPUCtl              ; reading has moved the scroll position
        sta PPUCTRL
        jmp WriteScroll

StarX:  .byte 14, 41, 67, 88, 117, 139, 171, 196, 220, 243
StarY:  .byte <-19, <-44, <-9, <-31, <-49, <-15, <-38, <-24, <-47, <-11

; A = line of the current page. Returns its tile row, 0-59 over two pages.
RowOnPage:
        lsr a
        lsr a
        lsr a
        pha
        lda PPUCtl
        and #2
        beq @first
        pla
        clc
        adc #30
        cmp #60
        bcc :+
        sbc #60
:       rts
@first: pla
        rts

; A = tile row, 0-59. The next read from PPUDATA is its first tile. Tmp+3 = its palette. Keeps X.
; (All rows here have one palette.)
FindRow:
        ldy #$20
        cmp #30
        bcc :+
        sbc #30
        ldy #$28
:       sty Tmp+3
        pha
        lda PPUCtl
        and #1
        asl a
        asl a
        ora Tmp+3
        sta Tmp+3               ; name table
        bit PPUSTATUS
        ora #3
        sta PPUADDR
        pla
        pha
        and #$1C
        asl a
        ora #$C0
        sta PPUADDR             ; attribute byte
        lda PPUDATA
        pla
        pha
        and #2
        beq :+
        lda PPUDATA
        lsr a
        lsr a
        lsr a
        lsr a
        jmp :++
:       lda PPUDATA
:       and #3
        tay
        pla
        pha
        lsr a
        lsr a
        lsr a
        ora Tmp+3
        sta PPUADDR
        pla
        asl a
        asl a
        asl a
        asl a
        asl a
        sta PPUADDR
        lda PPUDATA             ; the first read is late
        sty Tmp+3
        rts

; the band above, from SavedRows, oldest row first
DrawAbove:
        lda #0
        sta V_SEL
        sta V_FX
        sta V_X
        sta V_Y
        lda Tmp+1
        sta V_FY
        ldx K2                  ; its last three bits are the slot of the newest row
        inx
        lda #8
        sta Tmp
@row:   txa
        and #7
        tax
        lda SavedPal,x
        sta Tmp+3
        txa
        pha
        lsr a
        ror a
        ror a
        ror a
        and #$E0
        tax
        ldy #32
:       lda Tmp+3
        sta V_ATTR
        lda SavedRows,x
        sta V_TILE
        inx
        dey
        bne :-
        pla
        tax
        inx
        dec Tmp
        bne @row
        rts

; A = tile row to draw as row X of the band below. X goes on to the next.
DrawBelow:
        jsr RowBelow
        jsr FindRow
        ldy #32
:       lda Tmp+3
        sta V_ATTR
        lda PPUDATA
        sta V_TILE
        dey
        bne :-
        inx
        rts

; the same without a tile
BlankBelow:
        jsr RowBelow
        ldy #32
        lda #BLANK
:       sta V_TILE
        dey
        bne :-
        inx
        rts

; the next tiles go to row X of the band below
RowBelow:
        ldy #1
        sty V_SEL
        dey
        sty V_FX
        sty V_X
        stx V_Y
        ldy Tmp+2
        sty V_FY
        rts

; keep the tile row A
SaveRow:
        jsr FindRow
        inc K2                  ; number of the newest row
        lda K2
        and #7
        tax
        lda Tmp+3
        sta SavedPal,x
        txa
        lsr a
        ror a
        ror a
        ror a
        and #$E0
        tax
        ldy #32
:       lda PPUDATA
        sta SavedRows,x
        inx
        dey
        bne :-
        rts

ForgetRows:
        lda #BLANK
        sta K1                  ; = -1, no row yet
        sta K2
        ldx #0
        stx KMode
:       sta SavedRows,x
        inx
        bne :-
        rts

        .segment "LOW"
; map screen shown at the top left, and the scroll direction class
View:
        ldx MapPosX
        ldy MapPosY
        lda ScrollDir
        and #2
        sta Horiz
        beq @v
        lda ScrollDir
        lsr a
        bcc @done               ; left: MapPosX is the left screen
        lda ScrollX
        beq @done
        dex
        jmp @done
@v:     lda ScrollDir
        beq @done               ; up: MapPosY is the upper screen
        lda ScrollY
        beq @done
        dey
@done:  stx CX
        sty CY
        rts

        .segment "BANK7"
; X,Y = map screen, A = 0/1 slot: fetch where its strips are (bank 7 must be in)
Lookup:
        sta $0F
        stx $0E
        tya
        and #7
        asl a
        asl a
        asl a
        asl a
        asl a
        ora $0E
        sta $00
        tya
        lsr a
        lsr a
        lsr a
        sta $01                 ; y * 32 + x
        lda InArea
        and #$0F
        asl a
        asl a
        pha
        clc
        adc $01
        adc #>CELLID
        sta $01
        ldy #0
        lda ($00),y
        tay                     ; id
        pla
        clc
        adc #>STRIPT
        sta $01
        lda #0
        sta $00
        ldx $0F
        lda ($00),y
        sta UPB,x
        inc $01
        lda ($00),y
        sta UPG,x
        inc $01
        lda ($00),y
        sta DNB,x
        inc $01
        lda ($00),y
        sta DNG,x
        rts

        .segment "LOW"
TabBank:
        lda #TABBANK
        jmp MMCWriteReg3
        .segment "BANK7"

; ---------------------------------------------------------------------------
; shafts: 8 rows above and 8 rows below the picture
; ---------------------------------------------------------------------------
DrawVert:
        lda #4
        sta V_CLR               ; no edge column, a shaft never scrolls sideways
        lda #$FF
        sta EdgeCol
        lda ScrollY
        clc
        adc #4
        tax
        and #7
        ldy #0
        sty V_SEL
        sty V_FX
        sta V_FY
        txa
        lsr a
        lsr a
        lsr a
        sta NewK1               ; first row above = NewK1 - 7
        ldy #1
        sty V_SEL
        dey
        sty V_FX
        lda ScrollY
        and #7
        sta V_FY
        lda ScrollY
        beq @whole
        lsr a
        lsr a
        lsr a
        jmp :+
@whole: lda #30                 ; one screen fills the picture
:       sta NewK2
        ; anything new?
        lda Force
        bne @draw
        lda KMode
        cmp #1
        bne @draw
        lda NewK1
        cmp K1
        bne @draw
        lda NewK2
        cmp K2
        bne @draw
        lda CX
        cmp KX
        bne @draw
        lda CY
        cmp KY
        bne @draw
        lda InArea
        cmp KArea
        bne @draw
        rts
@draw:
        ldx CX
        ldy CY
        lda #0
        jsr Lookup
        ldx CX
        ldy CY
        iny
        lda #1
        jsr Lookup
        lda NewK2
        cmp #30
        bne :+
        ldx DNB                 ; below the only screen on view
        stx DNB+1
        ldx DNG
        stx DNG+1
:       lda UPB
        and #$80
        eor #$80
        sta AbvReal
        lda DNB+1
        and #$80
        eor #$80
        sta BlwReal
        ; above
        lda PPUCtl
        and #1
        asl a
        asl a
        ora #$60
        sta $0D                 ; upper screen's room buffer
        lda #0
        sta V_SEL
        sta V_X
        sta V_Y
        sta $0C
@up:    lda NewK1
        clc
        adc $0C
        sec
        sbc #7
        bcs @upram              ; row of the upper screen itself
        and #7                  ; -7..-1 -> strip row 1..7
        ldx UPB
        ldy UPG
        jsr StripRow
        jmp @upput
@upram: ldy $0D
        jsr RamRow
        jsr PutRow
@upput:
        inc $0C
        lda $0C
        cmp #8
        bne @up
        ; below
        lda $0D
        eor #4
        sta $0D
        lda #1
        sta V_SEL
        lda #0
        sta V_X
        sta V_Y
        sta $0C
@dn:    lda NewK2
        clc
        adc $0C
        cmp #30
        bcc @dnram
        sbc #30
        ldx DNB+1
        ldy DNG+1
        jsr StripRow
        jmp @dnput
@dnram: ldy $0D
        jsr RamRow
        jsr PutRow
@dnput:
        inc $0C
        lda $0C
        cmp #8
        bne @dn
        lda #1
        sta KMode
        lda NewK1
        sta K1
        lda NewK2
        sta K2
SaveKey:
        lda CX
        sta KX
        lda CY
        sta KY
        lda InArea
        sta KArea
        rts

        .segment "LOW"
; A = strip row, X = bank (bit 7 = fill), Y = page: draw that row
StripRow:
        pha
        txa
        and #$7F
        sty $0B
        jsr MMCWriteReg3
        pla
        jsr StripPtr
        ldy #15
:       lda ($02),y
        sta ATB,y
        dey
        bpl :-
        jsr PutRow
        jmp TabBank
; A = row, $0B = page number: tiles in ($00), palettes in ($02)
StripPtr:
        tax
        and #7
        asl a
        asl a
        asl a
        asl a
        asl a
        sta $00
        lda $0B
        ora #$80
        sta $01
        lda $0B                 ; ATTRBASE + page * 64 + (row / 2) * 16
        lsr a
        lsr a
        sta $03
        lda $0B
        and #3
        lsr a
        ror a
        ror a
        sta $02
        txa
        and #6
        asl a
        asl a
        asl a
        ora $02
        sta $02
        lda $03
        clc
        adc #>ATTRBASE
        sta $03
        rts

        .segment "BANK7"
; A = row, Y = high byte of the room buffer
RamRow:
        sta $04
        sty $05
        lsr a
        lsr a
        lsr a
        ora $05
        sta $01
        lda $04
        asl a
        asl a
        asl a
        asl a
        asl a
        sta $00
        lda $04
        lsr a
        lsr a
        asl a
        asl a
        asl a
        ora #$C0
        sta $02
        lda $05
        ora #3
        sta $03
        ldx #15
        ldy #7
@a:     lda ($02),y
        sta $06
        lda $04
        and #2
        beq :+
        lsr $06
        lsr $06
        lsr $06
        lsr $06
:       lda $06
        and #3
        sta ATB-1,x
        lda $06
        lsr a
        lsr a
        and #3
        sta ATB,x
        dex
        dex
        dey
        bpl @a
        rts

        .segment "LOW"
; 32 tiles from ($00) with palettes from ATB; the core's cursor moves on by itself
PutRow:
        ldy #0
:       tya
        lsr a
        tax
        lda ATB,x
        sta V_ATTR              ; the core sets the palette of one tile at a time
        lda ($00),y
        sta V_TILE
        iny
        lda ATB,x
        sta V_ATTR
        lda ($00),y
        sta V_TILE
        iny
        cpy #32
        bne :-
        rts

        .segment "BANK7"
; ---------------------------------------------------------------------------
; corridors: rows above and below come only from the strips of the one or two
; screens on view. The core's row is a ring of 32 tiles: ring column c belongs
; to the right screen when c < split.
; ---------------------------------------------------------------------------
DrawHorz:
        ldy #0
        sty V_SEL
        lda ScrollX
        sta V_FX
        lda #4
        sta V_FY
        iny
        sty V_SEL
        lda ScrollX
        sta V_FX
        lda #0
        sta V_FY
        lda ScrollX             ; split = (ScrollX + 7) / 8, 0-32
        clc
        adc #7
        ror a
        lsr a
        lsr a
        sta NewK1
        lda KMode
        cmp #2
        bne @full
        lda KY
        cmp CY
        bne @full
        lda KArea
        cmp InArea
        bne @full
        lda CX
        cmp KX
        beq @same
        sec
        sbc KX
        cmp #1
        bne @left
        lda K1                  ; moved on one screen: all 32 columns were its own
        cmp #32
        bne @full
        lda #0
        sta K1
        jmp @load
@left:  cmp #$FF
        bne @full
        lda K1
        bne @full
        lda #32
        sta K1
@load:  jsr Pair
@same:  lda NewK1
        cmp K1
        beq @edge
        bcc @less
        ; columns K1..NewK1-1 now belong to the right screen
        ldx #1
        lda K1
        sta $08
        lda NewK1
        sta $09
        jsr Columns
        jmp @edge
@less:  ldx #0
        lda NewK1
        sta $08
        lda K1
        sta $09
        jsr Columns
        jmp @edge
@full:  jsr Pair
        lda #0
        sta $08
        lda NewK1
        sta $09
        beq :+
        ldx #1
        jsr Columns
:       lda NewK1
        sta $08
        lda #32
        sta $09
        cmp $08
        beq :+
        ldx #0
        jsr Columns
:       lda #$FF
        sta EdgeCol
@edge:  ldx #0
        lda ScrollDir
        cmp #3
        bne :+
        lda ScrollX
        beq :+
        inx
:       lda UPB,x               ; does the arriving screen have real rooms above / below?
        and #$80
        eor #$80
        sta AbvReal
        lda DNB,x
        and #$80
        eor #$80
        sta BlwReal
        lda #2
        sta KMode
        lda NewK1
        sta K1
        jsr SaveKey
        ; the partly visible column at the left edge
        lda ScrollX
        and #7
        bne :+
        lda #4
        sta V_CLR
        lda #$FF
        sta EdgeCol
        rts
:       tax
        lda #2
        sta V_SEL
        stx V_FX
        lda #4
        sta V_FY
        lda ScrollX
        lsr a
        lsr a
        lsr a
        cmp EdgeCol
        bne @edraw
        ldx CX
        cpx EdgeCX
        bne @edraw
        ldx Force
        bne @edraw
        rts
@edraw: sta EdgeCol
        ldx CX
        stx EdgeCX
        sta $0A                 ; column
        jsr EdgeStrips
        ; the room itself
        lda PPUCtl
        and #1
        asl a
        asl a
        ora #$60
        sta $0D
        lda #0
        sta $0C
@room:  lda $0C
        ldy $0D
        jsr RamRow
        lda $0C
        clc
        adc #7
        sta V_Y
        lda $0A
        tay
        lsr a
        tax
        lda ATB,x
        sta V_ATTR
        lda ($00),y
        sta V_TILE
        inc $0C
        lda $0C
        cmp #30
        bne @room
        rts

        .segment "LOW"
EdgeStrips:
        ldx #0
        jsr StripUp
        ldy #0
        ldx #1
:       jsr EdgeTile
        inx
        iny
        cpy #7
        bne :-
        ldx #0
        jsr StripDn
        ldy #37
        ldx #0
:       jsr EdgeTile
        inx
        iny
        cpy #44
        bne :-
        jmp TabBank

; X = strip row, Y = surface row, $0A = column, strip selected by StripUp/StripDn
EdgeTile:
        sty V_Y
        stx $07
        sty $06
        txa
        jsr StripPtr
        lda $0A
        tay
        lsr a
        sty $05
        tay
        lda ($02),y
        sta V_ATTR
        ldy $05
        lda ($00),y
        sta V_TILE
        ldx $07
        ldy $06
        rts

        .segment "BANK7"
Pair:   ldx CX
        ldy CY
        lda #0
        jsr Lookup
        ldx CX
        inx
        ldy CY
        lda #1
        jmp Lookup

        .segment "LOW"
StripUp:
        lda UPG,x
        sta $0B
        lda UPB,x
        jmp :+
StripDn:
        lda DNG,x
        sta $0B
        lda DNB,x
:       and #$7F
        jmp MMCWriteReg3

; X = 0 left / 1 right screen: draw its ring columns $08..$09-1 in both bands
Columns:
        stx $0E
        jsr StripUp
        ldy #0
        sty V_SEL
        ldx #1                  ; the added 52 lines are strip rows 1-7
        jsr ColRows
        ldx $0E
        jsr StripDn
        ldy #1
        sty V_SEL
        dey
        ldx #0
        jsr ColRows
        jmp TabBank
ColRows:
        stx $07                 ; strip row
        sty $06                 ; surface row
@row:   lda $07
        jsr StripPtr
        lda $06
        sta V_Y
        ldy $08
        sty V_X
@col:   tya
        lsr a
        sty $05
        tay
        lda ($02),y
        sta V_ATTR
        ldy $05
        lda ($00),y
        sta V_TILE
        iny
        cpy $09
        bne @col
        inc $07
        inc $06
        lda $06
        cmp #7
        bne @row
        rts

; ===========================================================================
; main loop hooks
; ===========================================================================
        .segment "CODE"
; start of the world update: empty the sprite queue, wake up the next room's enemies
WorldHook:
        lda #FREE
        sta V_TURBO
        lda #0
        sta SQN
        sta Ctx
        lda TallOn
        beq :+
        jsr View
        lda Horiz
        bne @h
        lda CX
        sta LoadX
        lda PPUCtl
        sta PrevBase
        jsr Preview
        jmp :+
@h:     jsr PreviewDoor
:       lda #0
        sta V_TURBO
        lda #1
        sta Ctx
        jsr UpdateEnemies
        lda #0
        sta Ctx
        rts

ShotHook:
        lda #2
        sta Ctx
        jsr EnemyShots
        lda #0
        sta Ctx
        rts

; the energy display goes to the top of the tall view
; (free of charge: pays for the doors and hits that only the tall view shows)
HudHook:
        lda TallOn
        bne :+
        jmp DisplayBar
:       lda #FREE
        sta V_TURBO
        lda SprPos
        pha
        jsr DisplayBar
        pla
        tax
        stx Tmp
@lp:    cpx SprPos
        beq @done
        lda SpriteRAM,x
        sec
        sbc #HUDUP-1
        sta Tmp+1
        lda #$FF
        sta Tmp+2
        jsr Enqueue
        inx
        inx
        inx
        inx
        jmp @lp
@done:  lda Tmp
        sta SprPos              ; gives the hardware sprites back
        lda #0
        sta V_TURBO
        rts

; end of one sprite part (replaces four INX)
PartHook:
        lda #FREE
        sta V_TURBO
        jsr Part
        lda Free
        sta V_TURBO
        rts
Part:
        lda TallOn
        beq @own
        lda SpriteRAM,x
        clc
        adc #1                  ; displayed line, low byte
        pha
        sec
        sbc YBlo                ; signed distance from the object's line
        tay
        pla
        sta Tmp+1
        lda YBhi
        sta Tmp+2
        tya
        bmi @neg
        lda Tmp+1               ; went past a page upward?
        cmp YBlo
        bcs @have
        inc Tmp+2
        bcc @have
@neg:   lda Tmp+1
        cmp YBlo
        bcc @have
        dec Tmp+2
@have:  lda Tmp+2
        bne @queue
        lda Tmp+1
        beq @queue
        cmp #240
        bcs @queue
@own:   inx
        inx
        inx
        inx
        rts
@queue:
Enqueue:                        ; sprite X at line Tmp+1/Tmp+2, removed from the game's own list
        ldy SQN
        cpy #SQMAX
        bcs @drop
        lda Tmp+1
        sta SQY,y
        lda Tmp+2
        sta SQYH,y
        lda SpriteRAM+3,x
        sta SQX,y
        lda SpriteRAM+1,x
        sta SQT,y
        lda SpriteRAM+2,x
        sta SQA,y
        inc SQN
@drop:  lda #$F4
        sta SpriteRAM,x
        rts

; is the object at ($0A = y, $0B = x, $06 = name table) on view?
VisHook:
        lda #FREE
        sta V_TURBO
        jsr Vis
        lda Free
        sta V_TURBO
        cpx #2
        beq @orig
        rts
@orig:  ldx #1                  ; what the patch replaced
        lda $0A
        jmp $DFE3
Vis:
        lda $0A
        sta YBlo
        lda #0
        sta YBhi
        lda TallOn
        beq @old
        lda ScrollDir
        and #2
        beq @vert
        lda Ctx
        cmp #1
        bne @old
        ldx PageIndex           ; sideways: only the enemies above and below need more
        jsr Track
        lda EnCellY,y
        cmp MapPosY
        beq @old
        jsr View
        ldx PageIndex
        jsr SlotNo
        jsr CellSide
        bne @far
        lda EnCellY,y
        jsr CellLine
        jmp @range
@old:   ldx #2                  ; the game's own test will do
        rts
@far:   jmp @hidden
@vert:  jsr View
        lda Ctx
        cmp #1
        bne @other
        ldx PageIndex
        jsr Track
        lda EnCellX,y
        cmp CX
        bne @hidden
        lda EnCellY,y
        jsr CellLine
        jmp @range
@other: ldx PageIndex
        lda Ctx
        bne @near
        cpx #0
        beq @near
        cpx #$D0
        bcs @near
        lda $06                 ; doors, items, lifts: the screen their buffer holds
        and #1
        tax
        lda BufX,x
        cmp CX
        bne @hidden
        lda BufY,x
        jsr CellLine
        jmp @range
@near:  lda $06                 ; Samus and shots are always close to the picture
        eor PPUCtl
        and #1
        clc
        adc CY
        jsr CellLine
        lda YBhi
        cmp #1
        bne @range
        lda YBlo
        cmp #<350
        bcc @range
        lda YBlo                ; 480 lines round
        sec
        sbc #<480
        sta YBlo
        lda YBhi
        sbc #>480
        sta YBhi
@range: lda YBlo                ; visible from line -68 to 307
        clc
        adc #68
        tay
        lda YBhi
        adc #0
        beq @vis
        cmp #1
        bne @hidden
        cpy #<376
        bcs @hidden
@vis:   lda YBlo
        sta $10
        lda $0B
        sec
        sbc ScrollX
        sta $0E
        ldx #1
        rts
@hidden:
        lda $0B
        sta $0E
        lda #0
        sta YBhi
        sta YBlo
        ldx #0
        rts

; is the screen of the enemy in slot Y on view while scrolling sideways, and the enemy in it? Z = yes
CellSide:
        lda EnCellX,y
        sec
        sbc CX
        beq @left
        cmp #1
        bne @no
        lda $0B                 ; right screen: only its left part is in view
        cmp ScrollX
        bcs @no
        lda #0
        rts
@left:  lda $0B
        cmp ScrollX
        bcc @no
        lda #0
        rts
@no:    lda #1
        rts

; A = map row of the object's screen: YB = (A - CY) * 240 + y - scroll
CellLine:
        sec
        sbc CY
        ldy #0
        ldx #0
        cmp #0
        beq @go
        cmp #1
        beq @p1
        cmp #2
        beq @p2
        cmp #$FF
        beq @m1
        ldy #$40                ; far away
        jmp @go
@p1:    ldx #240
        jmp @go
@p2:    ldx #<480
        ldy #>480
        jmp @go
@m1:    ldx #<(-240)
        ldy #>(-240)
@go:    txa
        clc
        adc $0A
        sta YBlo
        tya
        adc #0
        sta YBhi
        lda YBlo
        sec
        sbc ScrollY
        sta YBlo
        lda YBhi
        sbc #0
        sta YBhi
        rts

; one enemy (replaces STX PageIndex / LDY EnStatus,X)
EnHook:
        lda #FREE
        sta V_TURBO
        stx PageIndex
        lda TallOn
        beq @run
        jsr SlotNo
        lda EnStatus,x
        bne :+
        sta EnKnown,y
        beq @run
:       lda EnKnown,y
        bne @known
        lda #1                  ; made by another enemy, a pipe or a boss
        sta EnKnown,y
        lda #$FF
        sta EnSpawn,y
        lda EnNT,x
        and #1
        sta EnPar,y
        stx Tmp+3
        tax
        lda BufX,x
        sta EnCellX,y
        lda BufY,x
        sta EnCellY,y
        ldx Tmp+3
@known: jsr Track
        lda ScrollDir
        and #2
        beq @shaft
        lda EnCellY,y
        cmp MapPosY
        beq @run
        stx Tmp+3
        jmp @ghost
@shaft: lda EnPar,y
        stx Tmp+3
        tax
        lda BufY,x              ; its room is loaded: a normal enemy
        cmp EnCellY,y
        bne @ghost
        lda BufX,x
        cmp EnCellX,y
        bne @ghost
        ldx Tmp+3
@run:   jsr RunEnemy
        lda #0
        sta Free
        sta V_TURBO
        rts

; its room is not loaded (yet, or any more): show it, but let nothing it does last
@ghost: ldx Tmp+3
        lda EnY,x
        sta $0A
        lda EnX,x
        sta $0B
        lda EnNT,x
        sta $06
        jsr Vis
        cpx #0
        bne @show
        ldx PageIndex           ; not in view: keep it only while its room may still come up
        jsr SlotNo
        lda ScrollDir
        and #2
        beq :+
        lda EnCellX,y           ; sideways: until its screen has scrolled out
        sec
        sbc CX
        beq @wait
        cmp #1
        bne @gone
        lda ScrollX
        beq @gone
        bne @wait
:       lda EnCellX,y
        cmp CX
        bne @gone
        lda EnCellY,y
        sec
        sbc CY
        ldy ScrollY
        cmp #$FF
        beq @above
        cmp #1
        beq @wait
        cmp #2
        bne @gone
        cpy #144
        bcs @wait
@gone:  lda #0
        sta EnStatus,x
@wait:  lda #0
        sta V_TURBO
        rts
@above: cpy #96
        bcc @wait
        bcs @gone
@show:  ldx PageIndex
        ldy #0
:       lda EnY,x
        sta Ghost,y
        lda EnStatus,x
        sta Ghost+16,y
        inx
        iny
        cpy #16
        bne :-
        lda #FREE
        sta Free
        ldx PageIndex
        ldy EnStatus,x
        jsr DoOneEnemy2
        lda #0
        sta Free
        ldx PageIndex
        ldy #0
:       lda Ghost,y
        sta EnY,x
        cpy #1                  ; keep size and animation, restore the rest
        bcc @rest
        cpy #7
        bcc @skip
@rest:  lda Ghost+16,y
        sta EnStatus,x
@skip:  inx
        iny
        cpy #16
        bne :-
        ldx PageIndex
        lda EnFlags,x
        ora #2
        sta EnFlags,x
        lda Free
        sta V_TURBO
        rts

; X = enemy: keep the map screen it belongs to up to date. Returns its slot in Y.
Track:
        jsr SlotNo
        lda EnNT,x              ; walked into the next screen?
        and #1
        cmp EnPar,y
        beq @still
        sta EnPar,y
        lda ScrollDir
        and #2
        beq @wv
        lda EnX,x
        bmi @wl
        lda EnCellX,y
        clc
        adc #1
        sta EnCellX,y
        jmp @still
@wl:    lda EnCellX,y
        sec
        sbc #1
        sta EnCellX,y
        jmp @still
@wv:    lda EnY,x
        cmp #120
        bcs @wu
        lda EnCellY,y
        clc
        adc #1
        sta EnCellY,y
        jmp @still
@wu:    lda EnCellY,y
        sec
        sbc #1
        sta EnCellY,y
@still: rts

; X = enemy. Whatever the original would have left asleep below or above its picture is free.
RunEnemy:
        lda TallOn
        beq @go
        lda ScrollDir
        and #2
        bne @go
        lda EnStatus,x
        beq @go
        lda EnY,x
        sta $0A
        lda EnX,x
        sta $0B
        lda InArea              ; the tall view wakes more Metroids at once: only three slots cost time
        and #$0F
        cmp #3
        bne :+
        cpx #$30
        bcc @free
:       jsr Vis
        lda YBhi
        beq :+
@free:  lda #FREE
        sta Free
        bne @go
:       lda YBlo
        cmp #240
        bcs @free
@go:    ldx PageIndex
        lda Free
        sta V_TURBO
        ldy EnStatus,x
        jmp DoOneEnemy2

; a room is about to be loaded into a buffer (replaces LDX ScrollDir / DEX / LDY #0)
RoomHook:
        lda #FREE
        sta V_TURBO
        jsr Room
        lda Free
        sta V_TURBO
        ldx ScrollDir
        dex
        ldy #0
        rts
Room:
        jsr GetNameTable
        sta PrevNT
        ldx #$50
@lp:    lda EnStatus,x
        beq @next
        lda EnNT,x
        and #1
        cmp PrevNT
        bne @next
        txa
        lsr a
        lsr a
        lsr a
        lsr a
        tay
        lda TallOn
        beq @next
        lda ScrollDir
        and #2
        bne @h
        lda EnFlags,x           ; the game keeps enemies whose on-screen flag is set
        ora #2
        sta EnFlags,x
        bne @next
@h:     lda EnCellY,y           ; above or below the shaft we are leaving: stays until out of view
        cmp MapPosY
        beq @next
        lda EnFlags,x
        ora #2
        sta EnFlags,x
@next:  txa
        sec
        sbc #$10
        tax
        bcs @lp
        ldx PrevNT
        lda ScrollDir
        and #2
        bne @store
        lda BufY,x              ; the screen that leaves its buffer needs no preview
        ldy ScrollDir
        beq @wasb
        sta SeenA
        jmp @store
@wasb:  sta SeenB
@store: lda MapPosX
        sta BufX,x
        sta LoadX
        lda MapPosY
        sta BufY,x
        sta LoadY
        rts

; which slot does this enemy get? (replaces JSR IsSlotTaken; Z set = free, X = slot)
SlotHook:
        lda TallOn
        beq @orig
        lda ScrollDir
        and #2
        bne @side
        stx Tmp                 ; wanted slot
        ldx #$50                ; already here from the preview?
@f:     lda EnStatus,x
        beq @n
        jsr SlotNo
        lda EnSpawn,y
        cmp Tmp
        bne @n
        lda EnCellX,y
        cmp LoadX
        bne @n
        lda EnCellY,y
        cmp LoadY
        beq @taken
@n:     txa
        sec
        sbc #$10
        tax
        bcs @f
        ldx Tmp
        jsr IsSlotTaken
        beq @take
        ldx #$50                ; in use on view: any free slot will do
@g:     lda EnStatus,x
        beq @take
        txa
        sec
        sbc #$10
        tax
        bcs @g
        ldx Tmp
@taken: lda #1
        rts
@side:  stx Tmp
        jsr IsSlotTaken
        beq @take
        jsr SlotNo
        lda EnCellY,y
        cmp LoadY
        beq @taken
        ldx #$50                ; held by an enemy of the shaft we are leaving
@i:     lda EnStatus,x
        beq @take
        txa
        sec
        sbc #$10
        tax
        bcs @i
        ldx Tmp
        bcc @take
@orig:  stx Tmp
        jsr IsSlotTaken
        bne @taken
@take:  jsr SlotNo
        lda Tmp
        sta EnSpawn,y
        lda #1
        sta EnKnown,y
        lda LoadX
        sta EnCellX,y
        lda LoadY
        sta EnCellY,y
        lda PrevOn
        beq :+
        lda PrevNT
        jmp :++
:       stx Tmp+1
        sty Tmp+2
        jsr GetNameTable
        ldx Tmp+1
        ldy Tmp+2
:       sta EnPar,y
        ldy #0
        lda #0                  ; Z set: free
        rts

SlotNo: txa
        lsr a
        lsr a
        lsr a
        lsr a
        tay
        rts

        .segment "LOW"
; ---------------------------------------------------------------------------
; shafts: enemies of the screens just above and below the two loaded ones
; ---------------------------------------------------------------------------
Preview:
        lda ScrollY
        cmp #88
        bcs @noa
        lda AbvReal
        beq @b
        ldx CY
        dex
        cpx SeenA
        beq @b
        stx SeenA
        lda #0
        jsr PrevRoom
        jmp @b
@noa:   lda #$FF
        sta SeenA
@b:     ldx CY
        inx
        lda ScrollY
        beq @chk
        inx
        cmp #152
        bcc @nob
@chk:   lda BlwReal
        beq @out
        cpx SeenB
        beq @out
        stx SeenB
        lda #1
        jmp PrevRoom
@nob:   lda #$FF
        sta SeenB
@out:   rts

; while a door scrolls: the enemies above and below the shaft that is coming into view
PreviewDoor:
        lda DoorStatus
        beq @none
        lda ScrollX
        beq @out
        ldx CX
        lda ScrollDir
        and #1
        beq :+
        inx                     ; the right screen is the new one
:       eor PPUCtl              ; its half of the game's two buffers
        sta PrevBase
        stx LoadX
        lda AbvReal
        beq :+
        ldx CY
        dex
        cpx SeenA
        beq :+
        stx SeenA
        lda #0
        jsr PrevRoom
:       lda BlwReal
        beq @out
        ldx CY
        inx
        cpx SeenB
        beq @out
        stx SeenB
        lda #1
        jmp PrevRoom
@none:  lda #$FF
        sta SeenA
        sta SeenB
@out:   rts

; X = map row, A = 0 above / 1 below
PrevRoom:
        sta Tmp+3
        stx LoadY
        txa
        sec
        sbc CY
        and #1
        eor PrevBase
        and #1
        sta PrevNT
        tay                     ; already loaded?
        lda BufX,y
        cmp LoadX
        bne @go
        lda BufY,y
        cmp LoadY
        beq @out
@go:    lda LoadY
        cmp #32
        bcs @out
        and #7
        asl a
        asl a
        asl a
        asl a
        asl a
        ora LoadX
        sta $00
        lda LoadY
        lsr a
        lsr a
        lsr a
        clc
        adc #>WorldMap
        sta $01
        ldy #0
        lda ($00),y
        cmp #$F0
        bcs @out
        asl a
        tay
        lda (RoomPtrTab),y
        sta $00
        iny
        lda (RoomPtrTab),y
        sta $01
        lda #1                  ; skip the palette byte, then the structures
@obj:   jsr Skip
        ldy #0
        lda ($00),y
        cmp #$FF
        beq @out
        cmp #$FD
        beq @ents
        cmp #$FE
        beq @one
        lda #3
        bne @obj
@one:   lda #1
        bne @obj
@out:   rts
@ents:  lda #1
@ent:   jsr Skip
        ldy #0
        lda ($00),y
        cmp #$FF
        beq @out
        and #$0F
        cmp #1
        beq @enemy
        cmp #7
        beq @three
        cmp #6
        beq @s1
        lda #2
        bne @ent
@s1:    lda #1
        bne @ent
@three: lda #3
        bne @ent
@enemy: ldy #2
        lda ($00),y             ; only those that can show in the added rows
        ldx Tmp+3
        bne @bel
        cmp #$90
        bcc @three
        bcs @spawn
@bel:   cmp #$60
        bcs @three
@spawn: lda Tmp+3
        pha
        lda $00
        pha
        lda $01
        pha
        lda #1
        sta PrevOn
        ldy #0
        jsr GetEnemyData
        lda #0
        sta PrevOn
        pla
        sta $01
        pla
        sta $00
        ldx #$50                ; put it into the right buffer half
@fix:   jsr SlotNo
        lda EnStatus,x
        beq @fn
        lda EnCellY,y
        cmp LoadY
        bne @fn
        lda EnPar,y
        sta EnNT,x
@fn:    txa
        sec
        sbc #$10
        tax
        bcs @fix
        pla
        sta Tmp+3
        jmp @three

Skip:   clc
        adc $00
        sta $00
        bcc :+
        inc $01
:       rts

        .segment "INFO"         ; entry points for the transformer
        .word NmiHook, WorldHook, ShotHook, HudHook, PartHook, VisHook, EnHook, RoomHook, SlotHook
        .word NmiMain, TallOn, SQN, SQX, SQY, SQYH, SQT, SQA, EnCellX, DmaHook, VARSEND
