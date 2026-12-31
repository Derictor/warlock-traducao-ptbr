# Warlock: Master of the Arcane — Tradução PT-BR

Tradução para português (PT-BR) do jogo Steam 203630, feita por edição do
arquivo de localização `l100.pack` → `locdata.md`. Repositório do projeto:
github.com/Derictor (push pendente de credenciais `gh` nesta máquina).

## Como funciona (descoberto por engenharia reversa)

- `l100.pack`: cabeçalho `u64 count`, entradas de 156 bytes
  (`nome[128]`, `unc u32`, `comp u32`, `offset u32`, `0 u32`, `extra[12]`),
  dados zlib (tipo 1) ou crus (tipo 0).
- `locdata.md` (formato `mdmp`): pool de strings em `1145717`, tamanho em
  `u32@1145708`. Strings separadas por `\0`, pares `#CHAVE\0valor\0`
  (1487 chaves `_DESC` sem valor na pool — manter assim).
- Total: **6398 chaves**. Encoding da pool: UTF-8 (acentos OK, testado:
  "Opções do Jogo" renderizou certo).

## Testes empíricos (2026-12-31)

| Teste | Resultado |
|---|---|
| Troca mesmo tamanho (`Options`→`OpcoesX`) | ✅ menu e diálogo |
| Troca menor com padding `\0` (`Options`→`Menu`) | ✅ textos seguintes intactos |
| Reconstruir pool com texto maior | ❌ chaves após o ponto mostram `#uiCredits` (índice pré-construído aponta para offsets antigos) |
| Acentos UTF-8 | ✅ |

**Estratégia da tradução:** substituir valores *no lugar* — o texto PT-BR em
UTF-8 deve ter **≤** bytes do EN, completando com `\0`. Chaves, tags
`<font...>` e valores-identificador (`bld_c_smithy` etc., ~771) ficam iguais.

## Ícone da barra de tarefas (corrigido)

O `Game.exe` antigo tinha grupos de ícone com idioma 1024 e tamanhos únicos,
por isso o ícone sumia no Windows 11. Corrigido via `UpdateResource`
(`scripts/fix_icon.py`): novos ícones PNG 16–256 (logo do `splashscreen.bmp`,
`Warlock.ico`) nos grupos 101/103/104, idiomas 1024 e 1033.

## Scripts

- `scripts/extract_strings.py` — gera `traducao.csv` (`key,en,pt`)
- `scripts/build_pack.py` — monta `l100.pack` (modos `testA`/`testB`/`restore`;
  o modo de tradução final usa troca no lugar a partir do CSV)
- `scripts/fix_icon.py` — embute `Warlock.ico` no `Game.exe`

## Backup / restauração

Originais em `backups/` (fora do git): `l100.pack.orig.bak`, `Game.exe.orig.bak`.
Restaurar = copiar de volta para a pasta do jogo.

## Convenção git

**Sempre commitar** cada avanço (tradução, ícone, scripts) neste repo.
Nunca commitar `.pack`/`.exe` do jogo (ver `.gitignore`).
