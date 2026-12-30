"""Assembles runtime.s and writes runtime_bin.h. Only needed after changing runtime.s; needs cc65."""
import struct
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOW_SIZE, HIGH_SIZE = 1008, 1536        # room in cartridge RAM, two pieces
BANK_SIZE, SCENES_SIZE = 1536, 2048     # room in the runtime's bank, two pieces
HIGH_OFFSET = 0x400                                     # $7800, where the second piece goes, seen from $7400
# in the order of the .word list at the end of runtime.s
EXPORTS = (
    'NmiHook', 'WorldHook', 'ShotHook', 'HudHook', 'PartHook', 'VisHook', 'EnHook', 'RoomHook', 'SlotHook', 'NmiMain',
    'TallOn', 'SQN', 'SQX', 'SQY', 'SQYH', 'SQT', 'SQA', 'EnCellX', 'DmaHook', 'VARSEND',
)


def assemble(folder):
    """the pieces that runtime.cfg makes"""
    subprocess.check_call(['ca65', HERE / 'runtime.s', '-o', 'runtime.o'], cwd=folder)
    subprocess.check_call(['ld65', '-C', HERE / 'runtime.cfg', 'runtime.o'], cwd=folder)
    return [(folder / f'runtime.{piece}').read_bytes() for piece in ('low', 'high', 'b7', 'scenes', 'info')]


def c_array(name, data):
    lines = (data[i:i + 24] for i in range(0, len(data), 24))
    body = '\n'.join('  ' + ','.join(f'0x{byte:02X}' for byte in line) + ',' for line in lines)
    return f'static const unsigned char {name}[{len(data)}] = {{\n{body}\n}};\n'


def main():
    with tempfile.TemporaryDirectory() as folder:
        low, high, bank, scenes, info = assemble(Path(folder))
    addresses = struct.unpack(f'<{len(EXPORTS)}H', info)
    with open(HERE / 'runtime_bin.h', 'w', encoding='ascii') as header:
        header.write('/* made by mkruntime.py from runtime.s - do not edit */\n')
        header.writelines(f'#define RT_{name} 0x{address:04X}u\n' for name, address in zip(EXPORTS, addresses, strict=True))
        header.write(c_array('rt_ram', low.ljust(HIGH_OFFSET, b'\0') + high))
        header.write(c_array('rt_b7', bank))
        header.write(c_array('rt_scenes', scenes))
    print(f'RAM code {len(low)} of {LOW_SIZE} + {len(high)} of {HIGH_SIZE}, bank 7 code {len(bank)} of {BANK_SIZE} '
          f'+ {len(scenes)} of {SCENES_SIZE}, variables end at ${addresses[-1]:04X}')


if __name__ == '__main__':
    main()
