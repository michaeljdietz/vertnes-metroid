# make                      build the transformer
# make rom                  metroid.nes -> build/metroidv.nes
# make test / quicktest     play through the game and check every picture (22 min / a few minutes)
# make runtime              reassemble transformer/runtime.s (needs cc65)
ROM  ?= metroid.nes
CORE ?= ../vertical-nes-libretro
CC   ?= cc
PYTHON ?= python3
B = build
VERT = $(B)/metroidv.nes
T = $(B)/testcore.so
RUN = METROID_ROM=$(ROM) METROID_VERT=$(VERT) TEST_CORE=$(T) $(PYTHON)

all: $(B)/metroid_transform
$(B)/metroid_transform: transformer/metroid_transform.c transformer/runtime_bin.h
	@mkdir -p $(B)
	$(CC) -O2 -Wall -Wextra -o $@ transformer/metroid_transform.c
rom: $(VERT)
$(VERT): $(B)/metroid_transform $(ROM)
	$(B)/metroid_transform "$(ROM)" $@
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
runtime:
	$(PYTHON) transformer/mkruntime.py
clean:
	rm -rf $(B)
.PHONY: all rom testcore corehost test quicktest runtime clean
