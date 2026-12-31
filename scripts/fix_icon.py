import ctypes, pathlib, struct, shutil, sys

GAME_DIR = pathlib.Path(r"C:\Program Files (x86)\Steam\steamapps\common\Warlock - Master of the Arcane")
EXE = GAME_DIR / "Game.exe"
ICO = pathlib.Path(r"C:\Users\gusta\AppData\Local\Temp\opencode\Warlock.ico")
BACKUP = pathlib.Path(r"C:\Users\gusta\AppData\Local\Temp\opencode\Game.exe.orig.bak")

if not BACKUP.exists():
    shutil.copy2(EXE, BACKUP)
    print("backup:", BACKUP, BACKUP.stat().st_size)

# parse ico
ico = ICO.read_bytes()
reserved, typ, count = struct.unpack_from("<HHH", ico, 0)
print("ico type", typ, "count", count)
entries = []
for i in range(count):
    w, h, colors, res, planes, bpp, size, offset = struct.unpack_from("<BBBBHHII", ico, 6 + i*16)
    data = ico[offset:offset+size]
    kind = "PNG" if data[:8] == b"\x89PNG\r\n\x1a\n" else "DIB"
    print(i, "size", w or 256, "bpp", bpp, "bytes", size, kind)
    entries.append(dict(w=w, h=h, colors=colors, res=res, planes=planes, bpp=bpp, data=data))

kernel32 = ctypes.windll.kernel32
kernel32.BeginUpdateResourceW.restype = ctypes.c_void_p
kernel32.BeginUpdateResourceW.argtypes = [ctypes.c_wchar_p, ctypes.c_bool]
kernel32.UpdateResourceW.restype = ctypes.c_bool
kernel32.UpdateResourceW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ushort, ctypes.c_void_p, ctypes.c_uint]
kernel32.EndUpdateResourceW.restype = ctypes.c_bool
kernel32.EndUpdateResourceW.argtypes = [ctypes.c_void_p, ctypes.c_bool]

def make_res_id(n):
    return ctypes.c_void_p(n)

RT_ICON = make_res_id(3)
RT_GROUP_ICON = make_res_id(14)
LANGS = [1024, 1033]

h = kernel32.BeginUpdateResourceW(str(EXE), False)
if not h:
    raise OSError(f"BeginUpdateResource failed err={ctypes.get_last_error()}")
print("update handle", hex(h))

def upd(rtype, rid, lang, data_bytes):
    buf = ctypes.create_string_buffer(data_bytes, len(data_bytes))
    ok = kernel32.UpdateResourceW(h, rtype, make_res_id(rid), lang, buf, len(data_bytes))
    if not ok:
        err = ctypes.get_last_error()
        kernel32.EndUpdateResourceW(h, True)
        raise OSError(f"UpdateResource type={ctypes.value if False else rid} lang={lang} failed err={err}")
    print(f"  updated type rid={rid} lang={lang} bytes={len(data_bytes)}")

# new icon ids 201..
new_ids = []
for i, e in enumerate(entries):
    nid = 201 + i
    new_ids.append(nid)
    for lang in LANGS:
        upd(RT_ICON, nid, lang, e["data"])

def group_data(idxs):
    out = bytearray(struct.pack("<HHH", 0, 1, len(idxs)))
    for j in idxs:
        e = entries[j]
        out += struct.pack("<BBBBHHIH", e["w"], e["h"], e["colors"], e["res"], e["planes"], e["bpp"], len(e["data"]), new_ids[j])
    return bytes(out)

# find indices for 32 and 48
idx32 = next(i for i, e in enumerate(entries) if (e["w"] or 256) == 32)
idx48 = next(i for i, e in enumerate(entries) if (e["w"] or 256) == 48)
all_idx = list(range(len(entries)))
for lang in LANGS:
    upd(RT_GROUP_ICON, 101, lang, group_data(all_idx))
    upd(RT_GROUP_ICON, 103, lang, group_data([idx32]))
    upd(RT_GROUP_ICON, 104, lang, group_data([idx48]))

ok = kernel32.EndUpdateResourceW(h, False)
print("EndUpdateResource:", ok, "err", ctypes.get_last_error() if not ok else "")
if not ok:
    raise SystemExit("EndUpdateResource failed")
print("done new exe size", EXE.stat().st_size)
