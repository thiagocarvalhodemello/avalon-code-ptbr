# Avalon Code (Nintendo DS) — Tradução para Português do Brasil (PT-BR)

Tradução completa de **Avalon Code** (Nintendo DS, `YOGE` / `AVALONCODE`) para o **Português do Brasil (pt-BR)**, por **Traduções: TheNobre** — texto, gráficos e menus redesenhados, os dois vídeos do jogo legendados e crédito na tela de título e no banner do DS, com suporte completo a acentuação e cedilha nas fontes originais do jogo.

> **Download do Patch (versão final):** Baixe o pacote da sua ROM na página de **[Releases](https://github.com/thiagocarvalhodemello/avalon-code-ptbr/releases/latest)** — `avalon_code_ptbr_final_usa.zip` (ROM USA, vozes em inglês) ou `avalon_code_ptbr_final_undub.zip` (ROM UNDUB, vozes em japonês). Cada pacote traz o patch `.xdelta`, LEIA-ME, relatório, a letra da música traduzida, scripts, documentação e prévias. Este repositório não contém o jogo.

---

## Escopo e Estatísticas da Tradução

Todo o texto armazenado nos arquivos de mensagem do jogo (`MSDA` / `SSAM`) foi extraído, traduzido e validado:

- **Arquivos de texto traduzidos:** **515 arquivos `.msd`**
  - **78 arquivos soltos** em `MESSAGE/` e `MESSAGE/MINIGAME/` (menus, sistema/save, Livro da Profecia, mapas, itens, armas, acessórios, monstros, flores, história, tutoriais, diálogos dos Espíritos, Novo Mundo e minigames)
  - **437 arquivos de cenário** empacotados em `MESSAGE/scenario_message_N.mass` (eventos principais, falas de NPCs e cenas secundárias)
- **Volume total:** **27.433 entradas** / **31.208 páginas de texto** (**11.659 strings únicas**, incluindo a tradução das 97 strings remanescentes em japonês da ROM americana)
- **Fontes editadas (`NFTR`):** ambas as fontes do jogo receberam **30 novos glifos em 1bpp** desenhados no estilo pixelado original:
  - `MG04_event.NFTR` (9×9): `517 → 547` glifos mapeados
  - `MG04_6x6.NFTR` (6×7): `99 → 129` glifos mapeados
  - **Caracteres adicionados:** `á à â ã é ê í ó ô õ ú ü ç Á À Â Ã É Ê Í Ó Ô Õ Ú Ü Ç ª º – —`

![Prévia dos glifos PT-BR](work/font_preview.png)

### Gráficos, menus e vídeos (versão final)

- **Gráficos/sprites 2D** em `2D/*.mass`: 1.677 entradas redesenhadas em PT-BR —
  tela de título (com o crédito "Traduções: TheNobre"), botões, HUD, Livro da
  Profecia, capítulos/profecias, placas de nome, mapa-múndi, escolha do
  personagem, entrada de nome, quadro de avisos, créditos e telas de ajuda.
- **Vídeo de abertura** (`MOVIE/ds_op_down.mods`): as 11 legendas queimadas foram
  traduzidas e redesenhadas no estilo original (ciano), com re-encode Mobiclip
  via encoder open-source da comunidade e as tabelas MODS do DS. O áudio de
  cada versão foi preservado.
- **Vídeo anime de abertura** (`MOVIE/mg04_mv_anime.mods`): a música "deep forest"
  ganhou legendas em PT-BR (amarelo, sem tarja), com timing medido do áudio
  embutido e letra conferida contra o japonês publicado. O texto medieval
  rolante é pseudo-língua decorativa e foi mantido.
- **Banner do sistema DS**: título "AVALON CODE / Tradução PT-BR /
  Traduções: TheNobre" nos 6 idiomas, ícone original do Livro mantido
  (no TWiLight Menu++, se aparecer o título antigo, apagar o cache em
  `sd:/_nds/TWiLightMenu/bannerCache`).
- **Versão UNDUB:** há um patch separado para a ROM UNDUB (CRC32 `96A3FFE3`),
  com vozes japonesas e o mesmo texto/gráficos/vídeos legendados em PT-BR.
- São os únicos vídeos do jogo; os da tela de cima da abertura (menino/menina)
  não têm texto e não foram alterados.

### Limitações conhecidas

- 10 rótulos esmaecidos do mapa-múndi ("Kingdom of Kaleila" ×7, "Lingholm Sea" ×3)
  mantidos para evitar fantasma na arte; alguns mini-rótulos decorativos secundários.
- **Áudio e dublagem** em `*.sdat` não foram alterados.
- Utilitário Nintendo Wi-Fi fora de escopo.

---

## Glossário Principal Adotado

| Termo Original (EN) | Tradução Adotada (PT-BR) |
| --- | --- |
| Book of Prophecy | Livro da Profecia |
| Code / Codes | Código / Códigos |
| Code Scan | Escaneamento de Código |
| Mental Map | Mapa Mental |
| Judgment Link | Vínculo do Julgamento |
| Judgment Hit / Height | Golpe do Julgamento / Altura do Julgamento |
| Mystic Jewel | Joia Mística |
| Spirit Magic | Magia Espiritual |
| Spirit Swap / Image Swap | Troca de Espírito / Troca de Imagem |
| New World | Novo Mundo |
| Kingdom of Kaleila / Rhoan | Reino de Kaleila / Vila de Rhoan |
| Waisen Empire | Império de Waisen |
| Royal Soldier / Imperial Soldier / Imperial Knight | Soldado Real / Soldado Imperial / Cavaleiro Imperial |

Nomes próprios de personagens, espíritos e locais principais (como *Rempo, Mieli, Neaki, Ur, Duran, Rex, Valdo, Heath, Anwar, Fana, Sylphy, Nanai, Dorothea, Lauca, Helen, Georg, Meenya, Gustav, Haochy, Romaioni, Francesca, Xenonbart*) foram preservados.

---

## Verificação da ROM Base e Checksums (versão final)

Há dois patches finais, um para cada base — cada um recusa a base errada:

| Arquivo | Tamanho | CRC32 |
| --- | ---: | --- |
| **ROM base USA** (vozes em inglês) | `134.217.728` bytes | `F1A30D9C` |
| **Patch final USA** (`Avalon Code (USA) [PT-BR final].xdelta`) | `8.547.817` bytes | `33CF2189` |
| **ROM traduzida final USA** | `114.284.808` bytes | `527E629D` |
| **Pacote** `avalon_code_ptbr_final_usa.zip` | `10.752.908` bytes | `ED591ECD` |
| **ROM base UNDUB** (vozes em japonês) | `114.995.256` bytes | `96A3FFE3` |
| **Patch final UNDUB** (`Avalon Code (UNDUB) [PT-BR final].xdelta`) | `8.532.659` bytes | `AF2172F2` |
| **ROM traduzida final UNDUB** | `115.102.848` bytes | `83AE6469` |
| **Pacote** `avalon_code_ptbr_final_undub.zip` | `10.732.658` bytes | `09373E45` |

> **Nota sobre o tamanho da ROM traduzida:** a ROM final é menor que os 128 MiB do cartucho comercial porque a recompilação é compacta, sem o preenchimento final (`0xFF`). Os patches `.xdelta` são válidos e verificados byte a byte por round-trip sobre cópias limpas das bases.

---

## Como Aplicar o Patch

### Opção 1 — Windows (Interface Gráfica: Delta Patcher)

1. Baixe o **[Delta Patcher](https://www.romhacking.net/utilities/704/)** (ou **xdelta UI**).
2. Em **Original file**, selecione sua ROM limpa (USA ou UNDUB).
3. Em **XDelta patch**, selecione o patch final da mesma versão (`Avalon Code (USA) [PT-BR final].xdelta` ou `Avalon Code (UNDUB) [PT-BR final].xdelta`).
4. Clique em **Apply patch** (se desejar manter a ROM original intacta, use a opção para salvar em um novo arquivo ou faça uma cópia antes).

### Opção 2 — Linha de Comando (`xdelta3`)

Com o `xdelta3` instalado no `PATH`, execute no diretório dos arquivos:

```bash
xdelta3 -d -s "Avalon Code.nds" "Avalon Code (USA) [PT-BR final].xdelta" "Avalon Code (PT-BR).nds"  # ou o patch UNDUB, conforme a sua ROM
```

---

## Compatibilidade (Emuladores e Hardware)

- **Emuladores recomendados:** **melonDS**, **DeSmuME** e **DraStic** (Android).
- **Hardware real:** Compatível com **TWiLight Menu++** (DSi / 3DS) e flashcarts de Nintendo DS.
- **Saves:** Os arquivos de save (`.sav` / `.dsv`) da versão americana (`YOGE`) são estruturalmente compatíveis.
- **Banner:** no TWiLight Menu++, o jogo aparece como "AVALON CODE / Tradução PT-BR / Traduções: TheNobre"; se o título antigo persistir, apague o cache em `sd:/_nds/TWiLightMenu/bannerCache`.

---

## Ferramentas e Reprodutibilidade

Todo o pipeline de extração, edição de fontes, validação e empacotamento do texto está disponível na pasta `tools/`; os scripts da revisão final (gráficos, vídeos legendados, banner e empacotamento) acompanham os pacotes da release:

- `tools/nftr_patcher.py` — adiciona os 30 glifos PT-BR em `MG04_event.NFTR` e `MG04_6x6.NFTR`, atualiza `PLGC`, `HDWC`, `PAMC` (ordenado para busca binária do Nitro SDK), ponteiros `FNIF` e gera pré-visualização em `work/font_preview.png`.
- `tools/extract_text.py` — valida round-trip de todos os 515 arquivos `MSDA` e do arquivo `SSAM`, extraindo os 71 lotes para `work/batches_en/` e o manifesto estrutural `work/msd_manifest.json`.
- `tools/validate_translations.py` — verifica integridade de chaves, tokens de controle (`%SCC0%`–`%SCC3%`, `●Hero●`, `●●`), colchetes `【】`, limites de 4 caracteres nos ícones de código, cobertura da fonte NFTR e largura máxima em pixels/linhas.
- `tools/build_rom.py` — injeta fontes e textos traduzidos de `work/batches_pt/`, recompila `build/Avalon Code (PT-BR).nds`, revalida os 515 arquivos `.msd` e gera/verifica o patch `.xdelta`.

Para reconstruir os lotes extraídos, a ROM e o patch a partir de uma cópia limpa de `Avalon Code.nds` e das traduções em `work/batches_pt/`:

```bash
python tools/nftr_patcher.py
python tools/extract_text.py
python tools/validate_translations.py --all
python tools/build_rom.py
```
