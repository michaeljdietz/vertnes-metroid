"""where things are; override with environment variables"""
import os
HERE=os.path.dirname(os.path.abspath(__file__)); UP=os.path.dirname(HERE); BUILD=os.path.join(UP,'build')
ORIG=os.path.abspath(os.environ.get('METROID_ROM',os.path.join(UP,'metroid.nes')))              # the original, bring your own
VERT=os.path.abspath(os.environ.get('METROID_VERT',os.path.join(BUILD,'metroidv.nes')))         # made by the transformer
CORE=os.path.abspath(os.environ.get('TEST_CORE',os.path.join(BUILD,'testcore.so')))             # vertical NES core with test windows
RTH=os.path.abspath(os.environ.get('RUNTIME_H',os.path.join(UP,'transformer','runtime_bin.h')))
OUT=os.path.abspath(os.environ.get('TEST_OUT',os.path.join(BUILD,'out'))); os.makedirs(OUT,exist_ok=True)
