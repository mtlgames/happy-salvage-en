"""Rebuild each disc and its editable archive formats from the verified dumps."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import archives
import build
import check_rom


class TestIdentity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        check_rom.check()
        for disc in build.DISCS:
            build.unpack(disc)

    def identical(self, original, rebuilt, label):
        # Avoid unittest constructing a multi-megabyte diff on failure.
        if original != rebuilt:
            pos = next((i for i, (a, b) in enumerate(zip(original, rebuilt)) if a != b),
                       min(len(original), len(rebuilt)))
            self.fail(f"{label} differs at +{pos:#x}, lengths {len(original)} and {len(rebuilt)}")

    def test_disc_images(self):
        tracks = {
            "happy": [ROOT / "rom/Happy Salvage (Japan).bin"],
            "otakara": [build.OTAKARA_DATA, ROOT / "rom/Happy Salvage - Otakara Disc (Japan) (Track 2).bin"],
        }
        # Build anew without overwriting the playable (eventually translated) images.
        for disc, paths in tracks.items():
            with self.subTest(disc=disc), tempfile.TemporaryDirectory(dir=ROOT / "work") as tmp:
                cue = build.repack(disc, Path(tmp))
                image = cue.with_suffix(".bin")
                with image.open("rb") as rebuilt:
                    for path in paths:
                        with path.open("rb") as original:
                            while block := original.read(1024 * 1024):
                                offset = original.tell() - len(block)
                                self.identical(block, rebuilt.read(len(block)), f"{path.name} at {offset:#x}")
                    self.assertEqual(rebuilt.read(1), b"", "trailing sectors")
                lines = [line.strip() for line in cue.read_text().splitlines() if line.strip()]
                expected = [f'FILE "{image.name}" BINARY', "TRACK 01 MODE2/2352", "INDEX 01 00:00:00"]
                if disc == "otakara":
                    expected.extend(["TRACK 02 AUDIO", "INDEX 00 22:14:12", "INDEX 01 22:16:12"])
                self.assertEqual(lines, expected)

    def test_pvd_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "wrong.bin"
            with build.OTAKARA_DATA.open("rb") as src:
                data = bytearray(src.read(17 * 2352))
            data[16 * 2352 + 1058:16 * 2352 + 1066] = bytes(8)
            data[16 * 2352 + 104] ^= 1  # change volume size too
            path.write_bytes(data)
            with self.assertRaises(ValueError):
                build.restore_otakara_pvd(path)
            self.assertEqual(data, path.read_bytes())

    def test_happy_packs(self):
        tree = ROOT / "work/happy/tree"
        count = 0

        def rebuild(data, label):
            nonlocal count
            entries = archives.unpack_p(data)
            count += 1
            for entry in entries:
                if archives.is_pack(entry):
                    entry.data = rebuild(entry.data, f"{label}/{entry.filename!r}")
            result = archives.pack_p(entries)
            self.identical(data, result, label)
            return result

        for path in (tree / "D").rglob("*"):
            if path.suffix in (".P", ".TP0", ".TP1", ".TP2", ".TP3") and path.name != "MAP.P":
                rebuild(path.read_bytes(), path.name)

        maps = (tree / "D/P/MAP.P").read_bytes()
        exe = (tree / "SLPS_028.21").read_bytes()
        slots = archives.unpack_maps(maps, exe)
        self.assertEqual(slots.count(archives.EMPTY_MAP), 14)
        for index, slot in enumerate(slots):
            if slot != archives.EMPTY_MAP:
                slots[index] = rebuild(slot, f"MAP.P[{index}]")
        data, table = archives.pack_maps(slots)
        self.identical(maps, data, "MAP.P")
        start = archives.MAP_INDEX
        self.identical(exe[start:start + 202 * 4], table, "MAP.P index")
        self.assertEqual(count, 412)

    def test_otakara_archives(self):
        tree = ROOT / "work/otakara/tree"
        packs = images = compressed = 0
        for name in ("BGT.NFP", "CHR.NFP", "MUS.NFP", "SYS.NFP"):
            data = (tree / name).read_bytes()
            entries = archives.unpack_nfp(data)
            for entry in entries:
                if entry.filename.endswith(b".PAK"):
                    members = archives.unpack_pak(entry.data)
                    packs += 1
                    images += len(members)
                    compressed += sum(m.compressed for m in members)
                    rebuilt = archives.pack_pak(members)
                    self.identical(entry.data, rebuilt.ljust(len(entry.data), b"\0"), entry.filename)
                    entry.data = rebuilt
            self.identical(data, archives.pack_nfp(entries), name)
        self.assertEqual((packs, images, compressed), (116, 427, 88))

    def test_rle_boundaries(self):
        self.assertEqual(archives.encode_rle(b"ABBBB"), b"\xfeAB\x03B")
        self.assertEqual(archives.encode_rle(b"A" * 127), b"\x7eA\xffA")
        for raw in (b"", b"x", bytes(range(256)), b"A" * 253, b"ABB"):
            self.assertEqual(archives.decode_rle(archives.encode_rle(raw), len(raw)), raw)
        for bad in (b"\x01", b"\xfeA", b"\x02B"):
            with self.assertRaises(ValueError):
                archives.decode_rle(bad, 1)


if __name__ == "__main__":
    unittest.main()
