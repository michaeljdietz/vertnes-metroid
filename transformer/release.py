"""Builds the program for every computer, all from one machine:  python3 transformer/release.py

Needs `pip install ziglang`. Writes downloads/*.zip.
"""
import hashlib
import struct
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import NamedTuple

import ziglang

HERE = Path(__file__).resolve().parent
BUILD = HERE.parent / 'build' / 'release'
DOWNLOADS = HERE.parent / 'downloads'
NAME = 'vertnes-metroid'
MUSL_LICENSE = Path(ziglang.__file__).parent / 'lib' / 'libc' / 'musl' / 'COPYRIGHT'
DATE = (2026, 12, 30, 12, 0, 0)                 # fixed, so that the same source gives the same zip

MAKE_A_FOLDER = '''\
1. Unpack this zip into a folder{where}.
2. Copy your Metroid (USA) .nes file into the same folder.
'''
IN_A_TERMINAL = '3. In a terminal in that folder: ./vertnes-metroid\n'
ENDING = '''
The new game is "Metroid (Vertical).nes" in the same folder. Your file is not changed.
It only runs on the vertical NES core: https://github.com/michaeljdietz/vertnes-libretro
More: https://github.com/michaeljdietz/vertnes-metroid
'''


class Download(NamedTuple):
    system: str
    targets: tuple                              # more than one: joined into a universal Mac program
    flags: tuple
    instructions: str
    program: str = NAME
    has_musl: bool = False                      # carries the C library, so its license has to come along


ALL_DOWNLOADS = (
    Download('windows', ('x86_64-windows-gnu',), ('-s',), MAKE_A_FOLDER.format(where='') + '''\
3. Double-click vertnes-metroid.exe.
   If Windows shows "Windows protected your PC": More info, then Run anyway.
''', program=NAME + '.exe'),
    Download('mac', ('aarch64-macos.11.0', 'x86_64-macos.10.13'), (), MAKE_A_FOLDER.format(where='') + '''\
3. Double-click vertnes-metroid. The first time, macOS refuses because the program is not
   signed by Apple: open System Settings > Privacy & Security, scroll down, Open Anyway.
'''),
    Download('linux', ('x86_64-linux-musl',), ('-s', '-static'),
             MAKE_A_FOLDER.format(where='') + IN_A_TERMINAL, has_musl=True),
    # ARMv6 runs on every Raspberry Pi, 32 and 64 bit.
    Download('retropie', ('arm-linux-musleabihf',), ('-s', '-static', '-mcpu=arm1176jzf_s'),
             MAKE_A_FOLDER.format(where=' on the Raspberry Pi') + IN_A_TERMINAL + '''\
You can also do this on a Windows or Mac computer and copy only the new game file to the Pi.
''', has_musl=True),
)


def compile_for(target, flags):
    output = BUILD / target
    subprocess.check_call([sys.executable, '-m', 'ziglang', 'cc', '-target', target, '-std=c11', '-O2', '-Wall', *flags,
                           '-o', output, *sorted(HERE.glob('*.c'))])
    return output.read_bytes()


def universal_mac_program(programs):
    """Apple's "fat" file: a table of processors, then each program at a multiple of 16 KB"""
    page = 0x4000
    header, body = struct.pack('>II', 0xCAFEBABE, len(programs)), b''
    for program in programs:
        processor, variant = struct.unpack('<II', program[4:12])
        header += struct.pack('>IIIII', processor, variant, page + len(body), len(program), 14)
        body += program.ljust(-(-len(program) // page) * page, b'\0')
    return header.ljust(page, b'\0') + body


def write_zip(download, program):
    instructions = download.instructions + ENDING
    if download.system == 'windows':
        instructions = instructions.replace('\n', '\r\n')
    files = [(download.program, program, 0o755), ('README.txt', instructions.encode(), 0o644)]
    if download.has_musl:
        files.append(('LICENSE-musl.txt', MUSL_LICENSE.read_bytes(), 0o644))
    path = DOWNLOADS / f'{NAME}-{download.system}.zip'
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as archive:
        for name, content, mode in files:
            entry = zipfile.ZipInfo(name, DATE)
            entry.create_system = 3                                             # Unix, so that `mode` counts
            entry.external_attr = (0o100000 | mode) << 16
            archive.writestr(entry, content, zipfile.ZIP_DEFLATED)
    return path


def main():
    BUILD.mkdir(parents=True, exist_ok=True)
    DOWNLOADS.mkdir(exist_ok=True)
    for download in ALL_DOWNLOADS:
        programs = [compile_for(target, download.flags) for target in download.targets]
        path = write_zip(download, programs[0] if len(programs) == 1 else universal_mac_program(programs))
        content = path.read_bytes()
        print(path.name, len(content), hashlib.sha256(content).hexdigest()[:16])


if __name__ == '__main__':
    main()
