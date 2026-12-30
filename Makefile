# make            build the program
# make rom        metroid.nes -> build/metroidv.nes
# make test       play through the game and check every picture (about 20 minutes on two processors)
# make quicktest  the same without the doors and the playthrough
# make screenshots  the pictures for the readme
# make lint       check the Python code (needs ruff)
# make release    the downloads for every computer (needs: pip install ziglang)
# make runtime    reassemble transformer/runtime.s (needs cc65)
ROM    ?= metroid.nes
CORE   ?= ../vertnes-libretro
CC     ?= cc
PYTHON ?= python3
CFLAGS ?= -O2 -Wall -Wextra

BUILD     = build
PROGRAM   = $(BUILD)/vertnes-metroid
VERTICAL  = $(BUILD)/metroidv.nes
TEST_CORE = $(BUILD)/testcore.so
SOURCES   = $(wildcard transformer/*.c)
TEST_ENV  = METROID_ROM="$(ROM)" METROID_VERT=$(VERTICAL) TEST_CORE=$(TEST_CORE)
PLAYTEST  = $(TEST_ENV) $(PYTHON) tests/playtest.py

all: $(PROGRAM)
$(PROGRAM): $(SOURCES) $(wildcard transformer/*.h) | $(BUILD)
	$(CC) -std=c11 $(CFLAGS) -o $@ $(SOURCES)

rom: $(VERTICAL)
$(VERTICAL): $(PROGRAM) $(ROM)
	$(PROGRAM) "$(ROM)" $@

testcore: $(TEST_CORE)
$(TEST_CORE): tests/core/testcore.c $(wildcard $(CORE)/src/* $(CORE)/include/*) | $(BUILD)
	@test -f $(CORE)/src/libretro_core.c || { echo "No core source in $(CORE). Use make CORE=/path/to/vertnes-libretro"; exit 1; }
	$(CC) -O2 -w -fPIC -shared -I$(CORE)/include -I$(CORE)/src -o $@ $<

test: $(VERTICAL) $(TEST_CORE)
	$(PLAYTEST)
quicktest: $(VERTICAL) $(TEST_CORE)
	$(PLAYTEST) quick
screenshots: $(VERTICAL) $(TEST_CORE)
	$(TEST_ENV) $(PYTHON) tests/screenshots.py
lint:
	ruff check .
release:
	$(PYTHON) transformer/release.py
runtime:
	$(PYTHON) transformer/mkruntime.py

$(BUILD):
	mkdir -p $@
clean:
	rm -rf $(BUILD)

.PHONY: all rom testcore test quicktest screenshots lint release runtime clean
