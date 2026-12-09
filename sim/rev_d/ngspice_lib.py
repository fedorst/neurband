"""Run an ngspice netlist through the libngspice that ships with Backplane's KiCad.

The machine has no ngspice program, and the shared library needs the KiCad bundle's own C
library, so run this file with the bundle's loader:
  B=~/.backplane/hub/kicad/<version>; $B/lib/ld-linux-x86-64.so.2 --library-path $B/lib \
      /usr/bin/python3 sim/rev_d/ngspice_lib.py deck.cir
The netlist writes its own results with wrdata inside a .control block.
"""
import ctypes
import sys

PRINT = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
STAT = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
EXIT = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int, ctypes.c_bool, ctypes.c_bool, ctypes.c_int, ctypes.c_void_p)
BG = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_bool, ctypes.c_int, ctypes.c_void_p)
LOG = []


def run(deck):
    lib = ctypes.CDLL("libngspice.so.0")
    keep = [PRINT(lambda s, i, p: LOG.append(s.decode(errors="replace")) or 0), STAT(lambda s, i, p: 0),
            EXIT(lambda *a: 0), BG(lambda *a: 0)]
    lib.ngSpice_Init(keep[0], keep[1], keep[2], None, None, keep[3], None)
    lib.ngSpice_Command(f"source {deck}".encode())
    return [line for line in LOG if "rror" in line or "arning" in line]


if __name__ == "__main__":
    for line in run(sys.argv[1]):
        print(line)
