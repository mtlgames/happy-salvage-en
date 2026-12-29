"""Print short PS-X EXE instruction ranges or direct call sites (requires capstone)."""
from pathlib import Path
import struct
import sys

from capstone import Cs, CS_ARCH_MIPS, CS_MODE_MIPS32


def main():
    root = "markers" if "--markers" in sys.argv else "tree"
    code = Path(f"work/happy/{root}/SLPS_028.21").read_bytes()
    base = 0xf800
    cs = Cs(CS_ARCH_MIPS, CS_MODE_MIPS32)
    cs.skipdata = True
    for spec in sys.argv[1:]:
        if spec == "--markers":
            continue
        if ":" not in spec:
            target = int(spec, 16)
            print(spec, *(f"{i+base:x}" for i in range(0, len(code), 4)
                          if struct.unpack_from("<I", code, i)[0] == 0xc000000 | (target >> 2)))
            continue
        start, end = (int(n, 16) for n in spec.split(":"))
        for pc, _, op, args in cs.disasm_lite(code[start-base:end-base], start):
            print(f"{pc:05x} {op} {args}")


if __name__ == "__main__":
    main()
