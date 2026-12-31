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
| Reconstruir pool com texto maior (sem remapear) | ❌ chaves após o ponto mostram `#uiCredits` |
| Reconstruir pool + remapear índice (seção 3) | ✅ `Opções do Jogo` + Credits/Quit/Multiplayer OK |
| Acentos UTF-8 | ✅ |

**Índice:** seção em `213028`, registros de 56 bytes (`16655` registros).
Offsets de string são relativos a `213028`, nos campos u32 `4,7,10,13` de cada
registro; o comprimento da string fica no u32 seguinte (`+4` bytes).
Ao reconstruir a pool, `build_pack.py` remapeia os **11299** offsets+comprimentos.

**Estratégia da tradução:** reconstruir a pool com os textos PT-BR (qualquer
comprimento, dentro do padding de ~423 KB) e remapear o índice.
Chaves, tags `<font...>` e valores-identificador (`bld_c_smithy` etc., ~771) ficam iguais.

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

## Status

Tradução concluída em 2026-12-31: **3743 strings** traduzidas em
`traducao.csv` e aplicadas no `l100.pack` instalado (menu verificado no jogo).
Mantidos como no original, de propósito: chaves `#...`, 771 valores-
identificador, 1487 valores vazios, nomes próprios (cidades, mundos, deuses,
lordes) e interjeições em línguas inventadas (latim/arethi/demoníaco).

## Backup / restauração

Originais em `backups/` (fora do git): `l100.pack.orig.bak`, `Game.exe.orig.bak`.
Restaurar = copiar de volta para a pasta do jogo.

## Convenção git

**Sempre commitar** cada avanço (tradução, ícone, scripts) neste repo.
Nunca commitar `.pack`/`.exe` do jogo (ver `.gitignore`).
