"""Embute Warlock.ico no Game.exe (grupos 101/103/104) via UpdateResource.

Uso:
    python scripts/fix_icon.py apply   [--game-dir CAMINHO]
    python scripts/fix_icon.py restore [--game-dir CAMINHO]
"""
import ctypes, pathlib, shutil, struct, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build_pack import find_game_dir, REPO, DATA_DIR

ICO = DATA_DIR / "Warlock.ico"
BACKUP_DIR = REPO / "backups"


def parse_ico(path):
    ico = path.read_bytes()
    reserved, typ, count = struct.unpack_from("<HHH", ico, 0)
    entries = []
    for i in range(count):
        w, h, colors, res, planes, bpp, size, offset = struct.unpack_from("<BBBBHHII", ico, 6 + i * 16)
        entries.append(dict(w=w, h=h, colors=colors, res=res, planes=planes, bpp=bpp,
                            data=ico[offset:offset + size]))
    return entries


def apply_icon(game_dir):
    exe = game_dir / "Game.exe"
    backup = BACKUP_DIR / "Game.exe.orig.bak"
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    if not backup.exists():
        shutil.copy2(exe, backup)
        print(f"backup criado: {backup}")
    else:
        # restaura o exe original antes de embutir (instalação idempotente/limpa)
        shutil.copy2(backup, exe)
    entries = parse_ico(ICO)
    kernel32 = ctypes.windll.kernel32
    kernel32.BeginUpdateResourceW.restype = ctypes.c_void_p
    kernel32.BeginUpdateResourceW.argtypes = [ctypes.c_wchar_p, ctypes.c_bool]
    kernel32.UpdateResourceW.restype = ctypes.c_bool
    kernel32.UpdateResourceW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ushort, ctypes.c_void_p, ctypes.c_uint]
    kernel32.EndUpdateResourceW.restype = ctypes.c_bool
    kernel32.EndUpdateResourceW.argtypes = [ctypes.c_void_p, ctypes.c_bool]

    def rid(n):
        return ctypes.c_void_p(n)

    h = kernel32.BeginUpdateResourceW(str(exe), False)
    if not h:
        raise OSError(f"BeginUpdateResource falhou err={ctypes.get_last_error()}")

    def upd(rtype, name_id, lang, data_bytes):
        buf = ctypes.create_string_buffer(data_bytes, len(data_bytes))
        if not kernel32.UpdateResourceW(h, rtype, rid(name_id), lang, buf, len(data_bytes)):
            err = ctypes.get_last_error()
            kernel32.EndUpdateResourceW(h, True)
            raise OSError(f"UpdateResource id={name_id} lang={lang} falhou err={err}")

    new_ids = [201 + i for i in range(len(entries))]
    for nid, e in zip(new_ids, entries):
        for lang in (1024, 1033):
            upd(rid(3), nid, lang, e["data"])  # RT_ICON

    def group_data(idxs):
        out = bytearray(struct.pack("<HHH", 0, 1, len(idxs)))
        for j in idxs:
            e = entries[j]
            out += struct.pack("<BBBBHHIH", e["w"], e["h"], e["colors"], e["res"],
                               e["planes"], e["bpp"], len(e["data"]), new_ids[j])
        return bytes(out)

    idx32 = next(i for i, e in enumerate(entries) if (e["w"] or 256) == 32)
    idx48 = next(i for i, e in enumerate(entries) if (e["w"] or 256) == 48)
    for lang in (1024, 1033):
        upd(rid(14), 101, lang, group_data(list(range(len(entries)))))
        upd(rid(14), 103, lang, group_data([idx32]))
        upd(rid(14), 104, lang, group_data([idx48]))
    if not kernel32.EndUpdateResourceW(h, False):
        raise OSError(f"EndUpdateResource falhou err={ctypes.get_last_error()}")
    print("ícone embutido no Game.exe com sucesso.")


def restore_icon(game_dir):
    backup = BACKUP_DIR / "Game.exe.orig.bak"
    if not backup.exists():
        raise SystemExit("Backup do Game.exe não encontrado em backups/.")
    shutil.copy2(backup, game_dir / "Game.exe")
    print("Game.exe original restaurado.")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "apply"
    game_arg = None
    if "--game-dir" in sys.argv:
        game_arg = sys.argv[sys.argv.index("--game-dir") + 1]
    game = find_game_dir(game_arg)
    print(f"jogo: {game}")
    if mode == "apply":
        apply_icon(game)
    elif mode == "restore":
        restore_icon(game)
    else:
        raise SystemExit(f"modo desconhecido: {mode}")
