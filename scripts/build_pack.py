"""Monta o l100.pack traduzido a partir do backup original + traducao.csv.

Uso:
    python scripts/build_pack.py applycsv [--game-dir CAMINHO]
    python scripts/build_pack.py restore  [--game-dir CAMINHO]
"""
import pathlib, re, shutil, struct, sys, zlib

REPO = pathlib.Path(__file__).resolve().parent.parent
# Quando empacotado como .exe (PyInstaller): dados em _MEIPASS, backups/pasta gravável ao lado do exe
FROZEN = getattr(sys, "frozen", False)
DATA_DIR = pathlib.Path(getattr(sys, "_MEIPASS", REPO)) if FROZEN else REPO
if FROZEN:
    REPO = pathlib.Path(sys.executable).resolve().parent
POOL_START = 1145717
POOL_SIZE_FIELD = 1145708
INDEX_BASE = 213028
RECORD_SIZE = 56
REL_FIELD_IDX = (4, 7, 10, 13)
GAME_NAME = "Warlock - Master of the Arcane"


def find_game_dir(arg=None):
    """Localiza a pasta do jogo (argumento, Steam padrão ou libraryfolders.vdf)."""
    candidates = []
    if arg:
        candidates.append(pathlib.Path(arg))
    candidates += [
        pathlib.Path(r"C:\Program Files (x86)\Steam\steamapps\common") / GAME_NAME,
        pathlib.Path(r"C:\Program Files\Steam\steamapps\common") / GAME_NAME,
        pathlib.Path.home() / "SteamLibrary" / "steamapps" / "common" / GAME_NAME,
    ]
    # libraryfolders.vdf das instalações Steam conhecidas
    for root in candidates[:3]:
        vdf = root.parent.parent.parent / "config" / "libraryfolders.vdf"
        if vdf.exists():
            for m in re.finditer(r'"path"\s+"([^"]+)"', vdf.read_text(encoding="utf-8", errors="ignore")):
                candidates.append(pathlib.Path(m.group(1).replace("\\\\", "\\")) / "steamapps" / "common" / GAME_NAME)
    for c in candidates:
        if (c / "Game.exe").exists() and (c / "l100.pack").exists():
            return c
    raise SystemExit(f"Jogo não encontrado. Use --game-dir CAMINHO. Tentativas: {candidates}")


def split_pool(dec):
    size, = struct.unpack_from("<I", dec, POOL_SIZE_FIELD)
    return dec[POOL_START:POOL_START + size].split(b"\x00"), size


def patch_rebuild_pool(dec, replacements_by_key):
    """Reconstrói a pool com os textos novos e remapeia o índice (seção 3)."""
    parts, size = split_pool(dec)
    texts = [p.decode("utf-8", "surrogateescape") for p in parts]
    out_parts = list(parts)
    for key, newval in replacements_by_key.items():
        found = False
        for i, t in enumerate(texts):
            if t == key:
                out_parts[i + 1] = newval
                found = True
                break
        assert found, key
    newpool = b"\x00".join(out_parts)
    newdec = bytearray(dec[:POOL_START])
    struct.pack_into("<I", newdec, POOL_SIZE_FIELD, len(newpool))
    newdec += newpool
    tail = dec[POOL_START + size:]
    if len(newpool) > size:
        keep = 64
        body_tail = tail[:len(tail) - keep]
        need = len(newpool) - size
        assert need < len(body_tail), "pool traduzida não cabe no espaço livre do arquivo"
        newdec += body_tail[need:]
        newdec += tail[len(tail) - keep:]
    else:
        newdec += b"\x00" * (size - len(newpool))
        newdec += tail
    assert len(newdec) == len(dec)

    def starts_of(part_list):
        starts, acc = [], POOL_START
        for p in part_list:
            starts.append(acc)
            acc += len(p) + 1
        return starts

    rel_map = {o - INDEX_BASE: (n - INDEX_BASE, len(p))
               for o, n, p in zip(starts_of(parts), starts_of(out_parts), out_parts)}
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


def read_locdata(pack_bytes):
    count, = struct.unpack_from("<Q", pack_bytes, 0)
    for i in range(count):
        off = 8 + i * 156
        name = pack_bytes[off:off + 128].split(b"\x00")[0].decode()
        unc, comp, offset, zero = struct.unpack_from("<IIII", pack_bytes, off + 128)
        if name == "locdata.md":
            return zlib.decompress(pack_bytes[offset:offset + comp])
    raise SystemExit("locdata.md não encontrado no pack")


def build_pack_bytes(src_pack, new_dec):
    count, = struct.unpack_from("<Q", src_pack, 0)
    entries = []
    for i in range(count):
        off = 8 + i * 156
        name = src_pack[off:off + 128].split(b"\x00")[0].decode()
        unc, comp, offset, zero = struct.unpack_from("<IIII", src_pack, off + 128)
        entries.append(dict(name=name, unc=unc, comp=comp, zero=zero,
                            extra=src_pack[off + 144:off + 156],
                            raw=src_pack[offset:offset + comp]))
    loc = [e for e in entries if e["name"] == "locdata.md"][0]
    loc["raw"] = zlib.compress(new_dec, 9)
    loc["comp"] = len(loc["raw"])
    loc["unc"] = len(new_dec)
    out = bytearray(struct.pack("<Q", count))
    cur = 8 + count * 156
    headers, body = bytearray(), bytearray()
    for e in entries:
        name_b = e["name"].encode()
        headers += name_b + b"\x00" * (128 - len(name_b))
        headers += struct.pack("<IIII", e["unc"], e["comp"], cur, e["zero"]) + e["extra"]
        body += e["raw"]
        cur += e["comp"]
    return bytes(out + headers + body)


def ensure_backup_pack(game_dir):
    backup = REPO / "backups" / "l100.pack.orig.bak"
    if not backup.exists():
        backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(game_dir / "l100.pack", backup)
        print(f"backup criado: {backup}")
    return backup


def apply_translation(game_dir):
    import csv as _csv
    backup = ensure_backup_pack(game_dir)
    src_pack = backup.read_bytes()
    orig_dec = read_locdata(src_pack)
    rows = list(_csv.DictReader(open(DATA_DIR / "traducao.csv", encoding="utf-8")))
    repl = {r["key"]: r["pt"].encode("utf-8", "surrogateescape") for r in rows if r["pt"]}
    print(f"aplicando {len(repl)} strings traduzidas...")
    new_dec = patch_rebuild_pool(orig_dec, repl)
    new_pack = build_pack_bytes(src_pack, new_dec)
    # verifica decodificando de volta
    assert read_locdata(new_pack) == new_dec
    (game_dir / "l100.pack").write_bytes(new_pack)
    print(f"pack instalado: {game_dir / 'l100.pack'} ({len(new_pack)} bytes)")


def restore_pack(game_dir):
    backup = REPO / "backups" / "l100.pack.orig.bak"
    if not backup.exists():
        raise SystemExit("Backup original não encontrado em backups/.")
    shutil.copy2(backup, game_dir / "l100.pack")
    print("l100.pack original restaurado.")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "applycsv"
    game_arg = None
    if "--game-dir" in sys.argv:
        game_arg = sys.argv[sys.argv.index("--game-dir") + 1]
    game = find_game_dir(game_arg)
    print(f"jogo: {game}")
    if mode == "applycsv":
        apply_translation(game)
    elif mode == "restore":
        restore_pack(game)
    else:
        raise SystemExit(f"modo desconhecido: {mode}")
