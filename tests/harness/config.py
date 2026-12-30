"""Which files the tests use. `make test` sets these; any of them can be overridden in the environment."""
import os
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
BUILD = REPO / 'build'


def _path(variable, default):
    return Path(os.environ.get(variable, default)).resolve()


ORIGINAL_ROM = _path('METROID_ROM', REPO / 'metroid.nes')
VERTICAL_ROM = _path('METROID_VERT', BUILD / 'metroidv.nes')
TEST_CORE = _path('TEST_CORE', BUILD / 'testcore.so')
OUTPUT = _path('TEST_OUT', BUILD / 'out')
RUNTIME_HEADER = REPO / 'transformer' / 'runtime_bin.h'
