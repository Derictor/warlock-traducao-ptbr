import pathlib, struct, zlib, shutil, sys, json

GAME = pathlib.Path(r"C:\Program Files (x86)\Steam\steamapps\common\Warlock - Master of the Arcane")
TEMP = pathlib.Path(r"C:\Users\gusta\AppData\Local\Temp\opencode")
POOL_START = 1145717
POOL_SIZE_FIELD = 1145708  # u32 at this offset = pool length (362607)
INDEX_BASE = 213028  # section3 records start; string offsets are relative to this
RECORD_SIZE = 56
REL_FIELD_IDX = (4, 7, 10, 13)  # u32 indices in each 56-byte record holding pool-relative offsets; length at +4 bytes
POOL_END = 1508329  # first string start 1145717 + 362607 = 1508324? computed below dynamically
ORIG = TEMP / "locdata.md"  # original decompressed locdata
SRC_PACK = TEMP / "l100.pack.orig.bak"

def split_pool(dec):
    # strings from POOL_START until empty run at end: use size field
    size, = struct.unpack_from("<I", dec, POOL_SIZE_FIELD)
    pool = dec[POOL_START:POOL_START+size]
    parts = pool.split(b"\x00")
    # last part after final null may be '' ; keep structure
    return parts, size

def join_pool(parts):
    return b"\x00".join(parts)

def patch_inplace_zeropad(dec, replacements):
    """replacements: dict old_bytes -> new_bytes (without null). New must be <= old length; pad with \x00."""
    dec = bytearray(dec)
    for old, new in replacements.items():
        pat = b"\x00" + old + b"\x00"
        idx = dec.find(pat)
        assert idx > 0, old
        total = len(old) + 1  # including trailing null slot we can reuse
        repl = new + b"\x00" * (total - len(new))
        assert len(repl) == total
        dec[idx+1:idx+1+total] = repl
        print(f"inplace {old!r} -> {new!r} at {idx+1}")
    return bytes(dec)

def patch_rebuild_pool(dec, replacements_by_key):
    """replacements_by_key: dict key_str (e.g. '#UIOPTIONS') -> new value bytes.
    Rebuilds pool sequentially with same key/value order."""
    parts, size = split_pool(dec)
    texts = [p.decode("utf-8", "surrogateescape") for p in parts]
    # pairs: even index = key (starts with #), odd = value. Verify.
    out_parts = list(parts)
    for key, newval in replacements_by_key.items():
        found = False
        for i, t in enumerate(texts):
            if t == key:
                assert i + 1 < len(parts)
                out_parts[i+1] = newval
                found = True
                break
        assert found, key
    newpool = join_pool(out_parts)
    # newpool may end with extra '' parts from trailing nulls in original split; ensure exactly one trailing \x00 for last string
    # Original pool ends with last string + \x00 . split gives trailing '' . join restores that.
    newdec = bytearray(dec[:POOL_START])
    # size field
    struct.pack_into("<I", newdec, POOL_SIZE_FIELD, len(newpool))
    newdec += newpool
    # preserve tail from original pool end onward (zeros + 'en' block), as long as it fits
    tail_start = POOL_START + size
    tail = dec[tail_start:]
    if len(newpool) > size:
        # consume zeros from tail
        avail = len(tail)
        # keep last bytes of file intact (en block at very end)
        keep_tail_len = 64  # preserve final 64 bytes verbatim
        body_tail = tail[:len(tail)-keep_tail_len]
        need = len(newpool) - size
        assert need < len(body_tail), "pool overflow"
        newdec += body_tail[need:]
        newdec += tail[len(tail)-keep_tail_len:]
    else:
        newdec += b"\x00" * (size - len(newpool))
        newdec += tail
    assert len(newdec) == len(dec), (len(newdec), len(dec))
    # --- remap index offsets (section3) old string positions -> new positions ---
    def starts_of(part_list):
        starts = []
        acc = POOL_START
        for p in part_list:
            starts.append(acc)
            acc += len(p) + 1
        return starts
    old_starts = starts_of(parts)
    new_starts = starts_of(out_parts)
    rel_map = {}
    for old_abs, new_abs, new_part in zip(old_starts, new_starts, out_parts):
        rel_map[old_abs - INDEX_BASE] = (new_abs - INDEX_BASE, len(new_part))
    nrec = (POOL_SIZE_FIELD - INDEX_BASE) // RECORD_SIZE
    remapped = 0
    for r in range(nrec):
        for idx in REL_FIELD_IDX:
            pos = INDEX_BASE + r * RECORD_SIZE + idx * 4
            v, = struct.unpack_from("<I", newdec, pos)
            if v in rel_map:
                new_rel, new_len = rel_map[v]
                struct.pack_into("<I", newdec, pos, new_rel)
                if pos + 4 < POOL_SIZE_FIELD:
                    struct.pack_into("<I", newdec, pos + 4, new_len)
                remapped += 1
    print(f"remapped index offsets: {remapped}")
    return bytes(newdec)

def build_pack(new_dec, out_pack_path):
    data = SRC_PACK.read_bytes()
    count, = struct.unpack_from("<Q", data, 0)
    entries = []
    for i in range(count):
        off = 8 + i * 156
        name = data[off:off+128].split(b"\x00")[0].decode()
        unc, comp, offset, zero = struct.unpack_from("<IIII", data, off+128)
        extra = data[off+144:off+156]
        typ, = struct.unpack_from("<I", data, off+152)
        raw = data[offset:offset+comp]
        entries.append(dict(name=name, unc=unc, comp=comp, offset=offset, zero=zero, extra=extra, typ=typ, raw=raw))
    loc = [e for e in entries if e["name"] == "locdata.md"][0]
    loc["raw"] = zlib.compress(new_dec, 9)
    loc["comp"] = len(loc["raw"])
    loc["unc"] = len(new_dec)
    out = bytearray()
    out += struct.pack("<Q", count)
    cur = 8 + count * 156
    headers = bytearray(); body = bytearray()
    for e in entries:
        name_b = e["name"].encode()
        hdr = name_b + b"\x00" * (128 - len(name_b))
        hdr += struct.pack("<IIII", e["unc"], e["comp"], cur, e["zero"])
        hdr += e["extra"]
        headers += hdr
        body += e["raw"]
        cur += e["comp"]
    out += headers + body
    pathlib.Path(out_pack_path).write_bytes(bytes(out))
    print("wrote", out_pack_path, len(out))
    # verify
    d2 = out
    for i in range(count):
        off = 8 + i * 156
        name = d2[off:off+128].split(b"\x00")[0].decode()
        unc, comp, offset, zero = struct.unpack_from("<IIII", d2, off+128)
        typ, = struct.unpack_from("<I", d2, off+152)
        if typ == 1:
            dec2 = zlib.decompress(d2[offset:offset+comp])
            assert len(dec2) == unc
    print("verify OK")

def install(pack_path):
    shutil.copy2(pack_path, GAME / "l100.pack")
    print("installed to game l100.pack")

if __name__ == "__main__":
    mode = sys.argv[1]
    orig_dec = ORIG.read_bytes()
    if mode == "testA":
        # Options (7) -> "Menu" zeropad; also test accent encoding later separately
        new_dec = patch_inplace_zeropad(orig_dec, {b"Options": b"Menu"})
        out = TEMP / "l100_testA.pack"
        build_pack(new_dec, out); install(out)
    elif mode == "testB":
        # rebuild pool: Options -> UTF-8 'Opções' (8 bytes incl multibyte) actually longer: 'Opções do Jogo'
        new_dec = patch_rebuild_pool(orig_dec, {"#UIOPTIONS": "Opções do Jogo".encode("utf-8")})
        out = TEMP / "l100_testB.pack"
        build_pack(new_dec, out); install(out)
    elif mode == "testC":
        new_dec = patch_rebuild_pool(orig_dec, {"#UIOPTIONS": "Opções do Jogo".encode("utf-8")})
        out = TEMP / "l100_testC.pack"
        build_pack(new_dec, out); install(out)
    elif mode == "applycsv":
        import csv as _csv
        csv_path = GAME / "Warlock-PTBR" / "traducao.csv"
        rows = list(_csv.DictReader(open(csv_path, encoding="utf-8")))
        repl = {}
        for r in rows:
            if r["pt"]:
                repl[r["key"]] = r["pt"].encode("utf-8", "surrogateescape")
        print(f"applycsv: {len(repl)} strings")
        new_dec = patch_rebuild_pool(orig_dec, repl)
        out = TEMP / "l100_ptbr.pack"
        build_pack(new_dec, out); install(out)
    elif mode == "restore":
        shutil.copy2(SRC_PACK, GAME / "l100.pack")
        print("restored original l100.pack", (GAME/'l100.pack').stat().st_size)
    else:
        raise SystemExit(f"unknown mode {mode}")
