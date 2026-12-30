"""Replace macroblocks in PS1 STR (version 2) movies without moving the bits of the others.

A release patch may carry only what the translation made, so each run of new macroblocks is padded until it differs
from the run it replaces by a whole number of 16-bit words. Everything after it then matches the original file."""
import struct

import numpy as np

SECTOR, PAYLOAD = 2336, 2016  # 8 subheader + 32 STR header + 2016 data, as dumpsxiso extracts the .STR files
EOB, ESCAPE = "10", "000001"
PAD = "110"  # run 0, level +1: 3 bits, and 3 * 11 = 1 (mod 16)

# MPEG-1 table B.14 without the sign bit: "code run level".
CODES = """
11 0 1|011 1 1|0100 0 2|0101 2 1|00101 0 3|00111 3 1|00110 4 1|000110 1 2|000111 5 1|000101 6 1|000100 7 1
0000110 0 4|0000100 2 2|0000111 8 1|0000101 9 1|00100110 0 5|00100001 0 6|00100101 1 3|00100100 3 2|00100111 10 1
00100011 11 1|00100010 12 1|00100000 13 1|0000001010 0 7|0000001100 1 4|0000001011 2 3|0000001111 4 2|0000001001 5 2
0000001110 14 1|0000001101 15 1|0000001000 16 1|000000011101 0 8|000000011000 0 9|000000010011 0 10|000000010000 0 11
000000011011 1 5|000000010100 2 4|000000011100 3 3|000000010010 4 3|000000011110 6 2|000000010101 7 2|000000010001 8 2
000000011111 17 1|000000011010 18 1|000000011001 19 1|000000010111 20 1|000000010110 21 1|0000000011010 0 12
0000000011001 0 13|0000000011000 0 14|0000000010111 0 15|0000000010110 1 6|0000000010101 1 7|0000000010100 2 5
0000000010011 3 4|0000000010010 5 3|0000000010001 9 2|0000000010000 10 2|0000000011111 22 1|0000000011110 23 1
0000000011101 24 1|0000000011100 25 1|0000000011011 26 1
00000000011111 0 16|00000000011110 0 17|00000000011101 0 18|00000000011100 0 19|00000000011011 0 20
00000000011010 0 21|00000000011001 0 22|00000000011000 0 23|00000000010111 0 24|00000000010110 0 25
00000000010101 0 26|00000000010100 0 27|00000000010011 0 28|00000000010010 0 29|00000000010001 0 30
00000000010000 0 31|000000000011000 0 32|000000000010111 0 33|000000000010110 0 34|000000000010101 0 35
000000000010100 0 36|000000000010011 0 37|000000000010010 0 38|000000000010001 0 39|000000000010000 0 40
000000000011111 1 8|000000000011110 1 9|000000000011101 1 10|000000000011100 1 11|000000000011011 1 12
000000000011010 1 13|000000000011001 1 14|0000000000010011 1 15|0000000000010010 1 16|0000000000010001 1 17
0000000000010000 1 18|0000000000010100 6 3|0000000000011010 11 2|0000000000011001 12 2|0000000000011000 13 2
0000000000010111 14 2|0000000000010110 15 2|0000000000010101 16 2|0000000000011111 27 1|0000000000011110 28 1
0000000000011101 29 1|0000000000011100 30 1|0000000000011011 31 1
"""
TABLE = {(int(run), int(level)): code for code, run, level in
         (item.split() for item in CODES.replace("\n", "|").split("|") if item)}


def _lengths():
    """Next 16 bits -> length of the code with its sign bit, 2 for end of block, 0 for none."""
    out = bytearray(1 << 16)
    for code, size in [(c, len(c) + 1) for c in TABLE.values()] + [(EOB, 2), (ESCAPE, 22)]:
        lo = int(code, 2) << 16 - len(code)
        out[lo:lo + (1 << 16 - len(code))] = bytes([size]) * (1 << 16 - len(code))
    return bytes(out)


LENGTH = _lengths()
ZIGZAG = np.array(sorted(range(64), key=lambda i: (i // 8 + i % 8, i // 8 if (i // 8 + i % 8) % 2 else i % 8)))
QUANT = np.array([int(v) for v in """
2 16 19 22 26 27 29 34  16 16 22 24 27 29 34 37  19 22 26 27 29 34 34 38  22 22 26 27 29 34 37 40
22 26 27 29 32 35 40 48  26 27 29 32 35 40 48 58  26 27 29 34 38 46 56 69  27 29 35 38 46 56 69 83""".split()])
BASIS = np.array([[(np.sqrt(.125) if u == 0 else .5) * np.cos((2 * x + 1) * u * np.pi / 16) for x in range(8)]
                  for u in range(8)])


def bits_of(frame):
    words = np.frombuffer(frame, "<u2", len(frame) // 2, 0).astype(">u2")
    return "".join(map("01".__getitem__, np.unpackbits(np.frombuffer(words.tobytes(), np.uint8)).tolist()))


def bytes_of(bits):
    bits += "0" * (-len(bits) % 16)
    data = np.packbits(np.frombuffer(bits.encode(), np.uint8) - 48).tobytes()
    return np.frombuffer(data, ">u2").astype("<u2").tobytes()


def parse(bits, macroblocks):
    """(bit position where each macroblock starts plus the end of the last one, AC codes + 2 per block)."""
    pos, starts, codes = 0, [], 0
    padded = bits + "0" * 32
    for _ in range(macroblocks):
        starts.append(pos)
        for _ in range(6):
            pos += 10
            codes += 2
            while True:
                size = LENGTH[int(padded[pos:pos + 16], 2)]
                if not size:
                    raise ValueError(f"bad code at bit {pos}")
                pos += size
                if padded[pos - size:pos - size + 2] == EOB and size == 2:
                    break
                codes += 1
        if pos > len(bits):
            raise ValueError("frame ends inside a macroblock")
    return starts + [pos], codes


def blocks_of(rgb):
    """The six 8x8 blocks Cr, Cb, Y1..Y4 of one 16x16 macroblock."""
    r, g, b = (rgb[..., i].astype(float) for i in range(3))
    y = .299 * r + .587 * g + .114 * b
    half = lambda p: p.reshape(8, 2, 8, 2).mean((1, 3))
    return [half((r - y) * .713), half((b - y) * .564),
            *(y[j:j + 8, i:i + 8] - 128 for j in (0, 8) for i in (0, 8))]


def encode_block(pixels, qscale, floor):
    """(DC, [(run, level)]); a higher `floor` spends fewer bits: AC levels round towards zero, then the small ones
    are dropped, high frequencies first."""
    freq = (BASIS @ pixels @ BASIS.T).reshape(64)
    exact = (freq * 8 / (QUANT * qscale))[ZIGZAG]
    levels = np.clip(np.sign(exact) * np.floor(np.abs(exact) + max(.5 - floor * .08, .1)), -511, 511).astype(int)
    levels[np.abs(levels) <= max(floor - 5, 0) * np.arange(64) / 24] = 0
    acs, run = [], 0
    for level in levels[1:].tolist():
        if level:
            acs.append((run, level))
            run = 0
        else:
            run += 1
    return int(np.clip(np.round(freq[0] / 2), -512, 511)), acs


def ac_bits(run, level):
    code = TABLE.get((run, abs(level)))
    if code:
        return code + ("1" if level < 0 else "0")
    return ESCAPE + format(run, "06b") + format(level & 1023, "010b")


def encode_run(macroblocks, qscale, floor, old_length):
    """Bits for consecutive new macroblocks, padded to old_length modulo 16. Returns (bits, AC codes)."""
    # Colour detail (the first two blocks) goes long before brightness, which carries the letters.
    blocks = [encode_block(p, qscale, floor * 2 if i < 2 else floor)
              for rgb in macroblocks for i, p in enumerate(blocks_of(rgb))]
    bodies = [["".join(ac_bits(*ac) for ac in acs), sum(run + 1 for run, _ in acs), len(acs)] for _, acs in blocks]
    size = sum(10 + len(body) + 2 for body, _, _ in bodies)
    pads = (old_length - size) * 11 % 16
    order = [i for i in range(len(bodies)) if i % 6 > 1] + [i for i in range(len(bodies)) if i % 6 < 2]
    while pads:
        room = [i for i in order if bodies[i][1] < 63]
        if not room:
            raise ValueError("no room to align a macroblock run")
        for i in room[:pads]:
            bodies[i][0] += PAD
            bodies[i][1] += 1
            bodies[i][2] += 1
        pads -= len(room[:pads])
    bits = "".join(format(dc & 1023, "010b") + body[0] + EOB for (dc, _), body in zip(blocks, bodies))
    return bits, sum(body[2] + 2 for body in bodies)


def replace(frame, picture, changed, capacity, floors):
    """New frame bytes. `picture` is the whole RGB frame, `changed` the indexes of the macroblocks to re-encode
    (column-major, as stored), `floors` the bit savings to try on them in order (encode_block). Raises when it cannot
    fit in `capacity` bytes."""
    codes_word, magic, qscale, version = struct.unpack_from("<4H", frame)
    if magic != 0x3800 or version != 2:
        raise ValueError("not an STR version 2 frame")
    height, width = picture.shape[:2]
    rows, columns = (height + 15) // 16, (width + 15) // 16
    bits = bits_of(frame[8:])
    starts, old_codes = parse(bits, rows * columns)
    full = np.pad(picture, ((0, rows * 16 - height), (0, columns * 16 - width), (0, 0)), "edge")
    runs = []
    for i in sorted(changed):
        if runs and runs[-1][1] == i:
            runs[-1][1] = i + 1
        else:
            runs.append([i, i + 1])
    # First only the changed blocks. A frame with no room for them is re-encoded whole and more coarsely, which the
    # patch then carries entirely but keeps the lettering sharp.
    whole = [[0, rows * columns]]
    tries = [(runs, qscale, floor) for floor in floors]
    tries += [(whole, q, 0) for q in range(qscale + 1, qscale + 9)]
    tries += [(whole, qscale + 8, floor) for floor in (2, 5, 9, 16, 30, 70, 180, 600)]
    for runs, quant, floor in tries:
        out, last, codes = [], 0, old_codes
        try:
            for first, end in runs:
                cut = lambda i: full[i % rows * 16:i % rows * 16 + 16, i // rows * 16:i // rows * 16 + 16]
                old = bits[starts[first]:starts[end]]
                new, added = encode_run([cut(i) for i in range(first, end)], quant, floor, len(old))
                codes += added - parse(old, end - first)[1]
                out += [bits[last:starts[first]], new]
                last = starts[end]
        except ValueError:  # blocks too full to take the alignment codes: a coarser try has fewer
            continue
        # The original tail: end marker and zero padding, cut or grown to a whole number of 32-bit words.
        tail = bits[last:starts[-1] + 10]
        data = bytes_of("".join(out) + tail)
        data += bytes(-len(data) % 4)
        if len(data) + 8 <= capacity:
            word = (codes + 63) // 64 * 32
            return struct.pack("<4H", word, magic, quant, version) + data
    raise ValueError(f"frame does not fit: {len(data) + 8} > {capacity}")


class Str:
    """The video frames of one STR file (2336-byte sectors); audio sectors are left alone."""

    def __init__(self, data):
        self.data = bytearray(data)
        self.frames = {}
        for at in range(0, len(data), SECTOR):
            if data[at + 8:at + 12] == b"\x60\x01\x01\x80":
                chunk, = struct.unpack_from("<H", data, at + 12)
                number, = struct.unpack_from("<I", data, at + 16)
                self.frames.setdefault(number, {})[chunk] = at

    def frame(self, number):
        at = self.frames[number]
        size, = struct.unpack_from("<I", self.data, at[0] + 20)
        return bytes(b"".join(self.data[at[i] + 40:at[i] + 40 + PAYLOAD] for i in sorted(at))[:size])[:size]

    def capacity(self, number):
        return len(self.frames[number]) * PAYLOAD

    def put(self, number, frame):
        at = self.frames[number]
        body = frame.ljust(self.capacity(number), b"\0")
        for i in sorted(at):
            struct.pack_into("<I", self.data, at[i] + 20, len(frame))
            self.data[at[i] + 28:at[i] + 36] = frame[:8]
            self.data[at[i] + 40:at[i] + 40 + PAYLOAD] = body[i * PAYLOAD:(i + 1) * PAYLOAD]
