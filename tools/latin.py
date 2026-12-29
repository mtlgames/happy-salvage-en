"""Hand-drawn Happy Salvage Latin font. One hex byte per row, baseline row 8."""
import struct

# Uppercase and ascenders start on row 1. Two extra rows for descenders.
ART = r"""
! 0101010101010001
" 050505
# 0a0a1f0a0a1f0a0a
$ 040f14140e05051e04
% 181912020408131303
& 0c1212140815120d
' 010101
( 010204040404040201
) 040201010101010204
* 0004150e1504
+ 000004041f0404
, 000000000000030102
- 000000000f
. 0000000000000303
/ 0101020204080810
0 0e1111111111110e
1 0206020202020207
2 0e1101010204081f
3 1e0101060101110e
4 02060a0a121f0202
5 1f10101e0101110e
6 0608101e1111110e
7 1f01020204040808
8 0e11110e1111110e
9 0e1111110f01020c
: 0000030300000303
; 000003030000030102
< 0001020408040201
= 0000001f001f
> 0008040201020408
? 0e11010204040004
@ 1e212d3535352e201f
A 0e1111111f111111
B 1e11111e1111111e
C 0e1110101010110e
D 1c1211111111121c
E 1f10101e1010101f
F 1f10101e10101010
G 0e1110101311110f
H 1111111f11111111
I 0702020202020207
J 0701010101010906
K 1112141818141211
L 101010101010101f
M 4163555549414141
N 1119191515131311
O 0e1111111111110e
P 1e1111111e101010
Q 0e1111111115110e01
R 1e1111111e141211
S 0e1110080601110e
T 1f04040404040404
U 111111111111110e
V 111111110a0a0404
W 4141414949555522
X 11110a04040a1111
Y 11110a0a04040404
Z 1f0102020408081f
[ 030202020202020203
\ 1010080804020201
] 030101010101010103
^ 040a11
_ 00000000000000001f
a 00000e010f11110f
b 101016191111190e
c 00000e111010110e
d 01010d131111130d
e 00000e111f10110e
f 0304040e04040404
g 00000d131111130d010e
h 1010161911111111
i 0100010101010101
j 01000101010101010106
k 1010111214181412
l 0202020202020201
m 0000764949494949
n 0000161911111111
o 00000e111111110e
p 00001619111119161010
q 00000d131111130d0101
r 0000050604040404
s 000007080601010e
t 04040e0404040502
u 000011111111130d
v 00001111110a0a04
w 0000414149495522
x 0000110a04040a11
y 000011111111130d010e
z 00001f010204081f
{ 030202020402020203
| 010101010101010101
} 060202020102020206
~ 000000000d12
"""

# Safe inside every quoted field, including SELECT_WINDOW and the two books.
ESCAPE = str.maketrans({'"': '\x1c', ';': '\x1d', '@': '\x1e', 'ü': '\x1b'})
BITMAP = {c: bytes.fromhex(rows) for c, rows in (line.split() for line in ART.splitlines() if line)}
BITMAP["ü"] = bytes.fromhex("0a0011111111130d")  # Müller, the only accented name
BITMAP["\x60"] = bytes([2, 1])
BITMAP[" "] = b""
WIDTH = {c: max(rows, default=0).bit_length() + 1 for c, rows in BITMAP.items()}
WIDTH[" "] = 4
WIDTH["1"] = 6
WIDTH["\x7f"] = 12  # full cell spacer for icons and sliced status fields
WIDTH["\x1f"] = 6   # half cell spacer after a narrow unit
BLANKS = [n for n in range(1, 27) if n not in (9, 10, 13)]  # code n draws nothing and advances n pixels
WIDTH.update((chr(n), n) for n in BLANKS)


def encode(text, event=False):
    for char in text:
        if char != "\n" and char not in WIDTH:
            raise ValueError(f"unsupported character {char!r}")
    return text.translate(ESCAPE).replace("\n", "@" if event else "\n").encode("ascii")


def width(line):
    return sum(WIDTH[c] for c in line)


def font(data):
    assert len(data) == 73062 and set(WIDTH) == {*map(chr, [*BLANKS, *range(31, 128)]), "ü"}
    out = bytearray(data.ljust(0x11e00, b"\0"))
    records = [bytes(22) + b"\x04\0"] * 128
    records[127] = bytes(22) + b"\x0c\0"
    records[31] = bytes(22) + b"\x06\0"
    for n in BLANKS:
        records[n] = bytes(22) + bytes((n, 0))
    for c, rows in BITMAP.items():
        bits = max(rows, default=0).bit_length()
        assert len(rows) <= 10 and bits < WIDTH[c] <= 8
        bitmap = b"\0\0" + b"".join(struct.pack(">H", row << (16-bits)) for row in rows)
        record = bitmap.ljust(22, b"\0") + bytes((WIDTH[c], 0))
        records[ord(c.translate(ESCAPE))] = record
        if c.isascii():
            records[ord(c)] = record
    out.extend(b"".join(records))
    assert len(out) <= 0x19000
    return out
