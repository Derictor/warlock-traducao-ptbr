"""Instalador da tradução PT-BR de Warlock: Master of the Arcane.

Uso (na pasta do repo clonado/baixado):
    python instalar.py [--game-dir CAMINHO]

O que faz:
  1. Localiza o jogo (Steam) e guarda backup de l100.pack e Game.exe em backups/
  2. Aplica as 3.743 strings traduzidas (reconstrói o l100.pack remapeando o índice)
  3. Embute o Warlock.ico novo no Game.exe (ícone da taskbar)
  4. Copia Warlock.ico para a pasta do jogo e cria atalho na Área de Trabalho
"""
import pathlib, shutil, subprocess, sys

REPO = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(REPO / "scripts"))
from build_pack import find_game_dir, apply_translation, restore_pack, DATA_DIR  # noqa: E402
from fix_icon import apply_icon, restore_icon                     # noqa: E402


def main():
    game_arg = None
    if "--game-dir" in sys.argv:
        game_arg = sys.argv[sys.argv.index("--game-dir") + 1]
    game = find_game_dir(game_arg)
    print(f"==> Jogo encontrado: {game}\n")
    if "--desinstalar" in sys.argv:
        print("==> Restaurando arquivos originais...")
        restore_pack(game)
        restore_icon(game)
        print("Pronto! Tradução removida, jogo voltou ao original.")
        if getattr(sys, "frozen", False):
            input("Pressione Enter para fechar...")
        return

    print("==> [1/3] Aplicando tradução...")
    apply_translation(game)

    print("\n==> [2/3] Corrigindo ícone do jogo...")
    apply_icon(game)

    print("\n==> [3/3] Atalho na Área de Trabalho...")
    shutil.copy2(DATA_DIR / "Warlock.ico", game / "Warlock.ico")
    try:
        import os
        home = pathlib.Path.home()
        cands = [home / "OneDrive" / "Área de Trabalho", home / "Desktop", home / "OneDrive" / "Desktop"]
        desktop = next((str(c) for c in cands if c.is_dir()), str(home / "Desktop"))
        env = dict(os.environ)
        env["WARLOCK_LNK"] = str(pathlib.Path(desktop) / "Warlock - Master of the Arcane.lnk")
        env["WARLOCK_EXE"] = str(game / "Game.exe")
        env["WARLOCK_DIR"] = str(game)
        env["WARLOCK_ICO"] = str(game / "Warlock.ico")
        ps = ("$ws=New-Object -ComObject WScript.Shell;"
              "$l=$ws.CreateShortcut($env:WARLOCK_LNK);"
              "$l.TargetPath=$env:WARLOCK_EXE;$l.WorkingDirectory=$env:WARLOCK_DIR;"
              "$l.IconLocation=\"$env:WARLOCK_ICO,0\";$l.Description='Warlock: Master of the Arcane';$l.Save()")
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True, env=env)
        print(f"atalho criado em {desktop}")
    except Exception as e:
        print(f"(aviso) não foi possível criar o atalho: {e}")

    print("\nPronto! Abra o jogo pelo Steam ou pelo atalho. Bom jogo!\n"
          "Para desfazer: rode este instalador com --desinstalar "
          "(ou: python scripts/build_pack.py restore && python scripts/fix_icon.py restore)")
    if getattr(sys, "frozen", False):
        input("Pressione Enter para fechar...")


if __name__ == "__main__":
    main()
