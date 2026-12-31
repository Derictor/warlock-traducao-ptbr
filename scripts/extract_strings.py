"""Extract KEY;EN;PT pairs from l100.pack -> locdata.md (pool at 1145717, size field at 1145708)."""
import pathlib, struct, zlib, csv, sys

GAME = pathlib.Path(r"C:\Program Files (x86)\Steam\steamapps\common\Warlock - Master of the Arcane")
OUT = pathlib.Path(__file__).resolve().parent.parent / "traducao.csv"
POOL_START = 1145717
POOL_SIZE_FIELD = 1145708

data = (GAME / "l100.pack").read_bytes()
count, = struct.unpack_from("<Q", data, 0)
dec = None
for i in range(count):
    off = 8 + i * 156
    name = data[off:off+128].split(b"\x00")[0].decode()
    unc, comp, offset, zero = struct.unpack_from("<IIII", data, off+128)
    typ, = struct.unpack_from("<I", data, off+152)
    if name == "locdata.md":
        dec = zlib.decompress(data[offset:offset+comp])
        assert typ == 1 and len(dec) == unc
assert dec, "locdata.md not found"

size, = struct.unpack_from("<I", dec, POOL_SIZE_FIELD)
parts = [p.decode("utf-8", "surrogateescape") for p in dec[POOL_START:POOL_START+size].split(b"\x00")]

pairs = []
i = 0
while i < len(parts):
    p = parts[i]
    if p.startswith("#"):
        if i + 1 < len(parts) and parts[i+1] != "" and not parts[i+1].startswith("#"):
            pairs.append((p, parts[i+1]))
            i += 2
        else:
            pairs.append((p, ""))
            i += 1
    else:
        i += 1

print(f"pairs: {len(pairs)}")
with open(OUT, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, quoting=csv.QUOTE_MINIMAL)
    w.writerow(["key", "en", "pt"])
    for k, v in pairs:
        w.writerow([k, v, ""])

print("wrote", OUT)
