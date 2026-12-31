# Warlock: Master of the Arcane — Tradução PT-BR

Tradução para português (PT-BR) do jogo Steam 203630, feita por edição do
arquivo de localização `l100.pack` → `locdata.md`.

## Como instalar a tradução (jeito simples — sem Python)

1. Baixe o **`WarlockPTBR-Instalador.exe`** na página **Releases** deste repo.
2. Dê **dois cliques** nele e siga o que aparece na tela.
   - Se o Windows mostrar uma tela azul “O Windows protegeu seu computador”:
     clique em **Mais informações → Executar assim mesmo**.
3. Pronto! Abra o jogo pelo Steam (ou pelo atalho criado na Área de Trabalho).

Não precisa instalar mais nada. O instalador guarda backup dos arquivos
originais na pasta `backups/` (ao lado do exe) e pode ser rodado de novo sem
problema. Pré-requisito: ter o jogo **Warlock - Master of the Arcane** no Steam.

**Para desfazer:** rode o instalador com o atalho `WarlockPTBR-Instalador.exe --desinstalar`
(ou, pela versão Python abaixo: `python scripts/build_pack.py restore` +
`python scripts/fix_icon.py restore`).
Atenção: “Verificar integridade dos arquivos” no Steam também restaura os
originais — rode o instalador de novo depois.

## Para desenvolvedores (versão Python)

Pré-requisito: Python 3.10+. Na pasta do repo: `python instalar.py`
(`--game-dir CAMINHO` se o Steam estiver em outro local).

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
- `scripts/build_pack.py` — monta `l100.pack` a partir do CSV
  (`applycsv` / `restore`, aceita `--game-dir`)
- `scripts/fix_icon.py` — embute `Warlock.ico` no `Game.exe` (`apply` / `restore`)
- `instalar.py` — instalador completo para usuários finais (tradução + ícone + atalho)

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
