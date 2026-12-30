"""Runs a game in the test build of the core (tests/core/testcore.c) and looks inside it."""
import ctypes as C
import shutil
import tempfile
from enum import IntEnum
from pathlib import Path

import numpy as np

from .config import TEST_CORE

WIDTH, HEIGHT = 256, 344


class Button(IntEnum):
    """libretro's button numbers"""
    B = 0
    SELECT = 2
    START = 3
    UP = 4
    DOWN = 5
    LEFT = 6
    RIGHT = 7
    A = 8


class _GameInfo(C.Structure):
    _fields_ = [('path', C.c_char_p), ('data', C.c_void_p), ('size', C.c_size_t), ('meta', C.c_char_p)]


_CALLBACKS = {
    'environment': C.CFUNCTYPE(C.c_bool, C.c_uint, C.c_void_p),
    'video_refresh': C.CFUNCTYPE(None, C.c_void_p, C.c_uint, C.c_uint, C.c_size_t),
    'audio_sample': C.CFUNCTYPE(None, C.c_int16, C.c_int16),
    'audio_sample_batch': C.CFUNCTYPE(C.c_size_t, C.c_void_p, C.c_size_t),
    'input_poll': C.CFUNCTYPE(None),
    'input_state': C.CFUNCTYPE(C.c_int16, C.c_uint, C.c_uint, C.c_uint, C.c_uint),
}
_SET_PIXEL_FORMAT = 10


class Memory:
    """The game's address space: memory[0x30E] reads, memory[0x30E] = 5 writes, ROM included."""

    def __init__(self, library):
        self._peek, self._poke = library.tc_peek, library.tc_poke

    def __getitem__(self, address):
        return self._peek(address)

    def __setitem__(self, address, value):
        self._poke(address, int(value) & 0xFF)


class Emulator:
    def __init__(self, rom_path):
        # A private copy of the library has its own globals, so several games can run side by side.
        with tempfile.TemporaryDirectory() as folder:
            private = shutil.copy(TEST_CORE, Path(folder) / 'core.so')
            self._lib = C.CDLL(str(private))
        self._held = set()
        self._rendered = False
        self._connect()
        self._load(Path(rom_path))
        self.memory = Memory(self._lib)
        self.zero_page = self._window(C.c_uint8 * 256, 'tc_zero_page')
        self.room_buffers = self._window(C.c_uint8 * 0x800, 'tc_room_buffers')
        self.chr = self._window(C.c_uint8 * 0x2000, 'tc_chr')
        self.palette = self._window(C.c_uint8 * 32, 'tc_palette')
        self.nametables = self._window(C.c_uint8 * 0x1000, 'tc_nametables').reshape(4, 0x400)
        self._oam = self._window(C.c_uint8 * 256, 'tc_oam')
        self._extra = self._window(C.c_int * 512, 'tc_extra_sprites').reshape(128, 4)
        self._background = self._window(C.c_uint8 * (HEIGHT * WIDTH), 'tc_background').reshape(HEIGHT, WIDTH)
        self._picture = self._window(C.c_uint8 * (HEIGHT * WIDTH), 'tc_picture').reshape(HEIGHT, WIDTH)
        self.same_color = np.array([self._lib.tc_same_color(i) for i in range(64)], np.uint8)
        self.rgb = np.array([self._lib.tc_rgb(i) for i in range(64)], '>u4').view(np.uint8).reshape(64, 4)[:, 1:]

    def _window(self, kind, name):
        return np.ctypeslib.as_array(kind.in_dll(self._lib, name))

    def _connect(self):
        functions = {
            'environment': lambda command, data: command == _SET_PIXEL_FORMAT,
            'video_refresh': lambda data, width, height, pitch: None,
            'audio_sample': lambda left, right: None,
            'audio_sample_batch': lambda data, frames: frames,
            'input_poll': lambda: None,
            'input_state': lambda port, device, index, button: port == 0 and button in self._held,
        }
        self._keep_alive = {name: _CALLBACKS[name](function) for name, function in functions.items()}
        for name, callback in self._keep_alive.items():
            getattr(self._lib, 'retro_set_' + name)(callback)
        self._lib.retro_load_game.restype = C.c_bool
        self._lib.tc_state_size.restype = C.c_size_t
        self._lib.tc_same_color.restype = C.c_uint8
        self._lib.tc_rgb.restype = C.c_uint32

    def _load(self, path):
        content = path.read_bytes()
        self._content = C.create_string_buffer(content, len(content))
        info = _GameInfo(str(path).encode(), C.cast(self._content, C.c_void_p), len(content), None)
        self._lib.retro_init()
        if not self._lib.retro_load_game(C.byref(info)):
            raise RuntimeError(f'the core refuses {path}')
        self._lib.tc_ready()

    def run(self, frames=1, *buttons):
        self._held = set(buttons)
        for _ in range(frames):
            self._lib.retro_run()
        self._rendered = False

    def never_slow_down(self):
        """Give the processor all the time it needs, so that two games stay in step."""
        C.c_int.in_dll(self._lib, 'tc_no_slowdown').value = 1

    def snapshot(self):
        state = C.create_string_buffer(self._lib.tc_state_size())
        self._lib.tc_state_save(state)
        return state

    def restore(self, state):
        self._lib.tc_state_load(state)

    @property
    def tall_on(self):
        return bool(C.c_int.in_dll(self._lib, 'tc_tall_on').value)

    def _render(self):
        if not self._rendered:
            self._lib.tc_render()
            self._rendered = True

    def background(self):
        """the picture without sprites, as NES color numbers (only while the tall view is on)"""
        self._render()
        return self._background

    def picture(self):
        """the picture as shown, as NES color numbers"""
        self._render()
        return self._picture

    def sprites(self):
        """every sprite tile on view as (x, y, tile), y counted in lines of the tall picture"""
        above = (HEIGHT - 240) // 2
        regular = [(int(x), int(y) + 1 + above, int(tile))
                   for y, tile, _, x in self._oam.reshape(64, 4) if y < 0xEF]
        count = C.c_int.in_dll(self._lib, 'tc_extra_sprite_count').value
        extra = [(int(x), int(y) + above, int(tile)) for x, y, tile, _ in self._extra[:count]]
        return [sprite for sprite in regular + extra if 0 <= sprite[1] < HEIGHT]
