# make                      build the transformer
# make rom                  metroid.nes -> build/metroidv.nes
# make test / quicktest     play through the game and check every picture (22 min / a few minutes)
# make release              the downloads for every computer (needs: pip install ziglang)
# make runtime              reassemble transformer/runtime.s (needs cc65)
ROM  ?= metroid.nes
CORE ?= ../vertnes-libretro
CC   ?= cc
PYTHON ?= python3
B = build
VERT = $(B)/metroidv.nes
T = $(B)/testcore.so
RUN = METROID_ROM=$(ROM) METROID_VERT=$(VERT) TEST_CORE=$(T) $(PYTHON)

all: $(B)/vertnes-metroid
$(B)/vertnes-metroid: transformer/vertnes_metroid.c transformer/runtime_bin.h
	@mkdir -p $(B)
	$(CC) -O2 -Wall -Wextra -o $@ transformer/vertnes_metroid.c
rom: $(VERT)
$(VERT): $(B)/vertnes-metroid $(ROM)
	$(B)/vertnes-metroid "$(ROM)" $@
testcore: $(T)
$(T): tests/core/nvtest.c $(wildcard $(CORE)/src/*.c $(CORE)/src/*.h $(CORE)/include/*.h)
	@test -f $(CORE)/src/libretro_core.c || { echo "Vertical NES core source not found in $(CORE); use make CORE=/path/to/it"; exit 1; }
	@mkdir -p $(B)
	$(CC) -O2 -w -fPIC -shared -I$(CORE)/include -I$(CORE)/src -o $@ tests/core/nvtest.c
corehost: $(B)/corehost
$(B)/corehost: tests/core/corehost.c
	@mkdir -p $(B)
	$(CC) -O2 -I$(CORE)/include -o $@ $< -ldl
test: $(VERT) $(T)
	$(RUN) tests/playtest.py
quicktest: $(VERT) $(T)
	$(RUN) tests/playtest.py quick
release:
	$(PYTHON) transformer/release.py
runtime:
	$(PYTHON) transformer/mkruntime.py
clean:
	rm -rf $(B)
.PHONY: all rom testcore corehost test quicktest release runtime clean
