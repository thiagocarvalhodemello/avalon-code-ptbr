# Avalon Code (Nintendo DS, USA) — Tradução para Português do Brasil (PT-BR)

Patch de tradução completa do texto de **Avalon Code** (Nintendo DS, versão americana `YOGE` / `AVALONCODE`) para o **Português do Brasil (pt-BR)**, incluindo suporte completo a acentuação e cedilha nas fontes originais do jogo.

> **Download do Patch:** Baixe a versão mais recente na página de **[Releases](https://github.com/thiagocarvalhodemello/avalon-code-ptbr/releases/latest)** (`Avalon_Code_USA_PT-BR.xdelta` ou `Avalon_Code_USA_PT-BR_v1.0.zip`).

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

### O que NÃO foi traduzido

- **Gráficos/sprites 2D** em `2D/*.mass` (telas-título, botões e imagens com texto embutido em pixels)
- **Vídeos pré-renderizados (cutscenes)** em `MOVIE/*.mods`
- **Áudio e dublagem** em `*.sdat`
- **Banner do sistema DS** (`BANNER/mg04.bnr` / `iconBanner` — mantido intacto para preservar compatibilidade e checksums de menu no DSi/3DS/flashcarts)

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

## Verificação da ROM Base e Checksums

O patch **`Avalon Code (USA) [PT-BR].xdelta`** deve ser aplicado **exclusivamente** sobre uma cópia limpa da ROM americana (**USA**, Game Code `YOGE`).

| Arquivo | Tamanho | CRC32 | MD5 | SHA-256 |
| --- | --- | --- | --- | --- |
| **ROM Base (USA)** (`Avalon Code.nds`) | `134.217.728` bytes | `F1A30D9C` | `31d9737d7f4dc8d56bffb289f661d972` | `c45e5df17c006268506af0371d0c811048e118220e9297967a1e283c6c65deb9` |
| **Patch** (`Avalon Code (USA) [PT-BR].xdelta`) | `433.202` bytes | `EC27C908` | `5fe996fd5cf96cea8c4427d7f2b817c5` | `cdff4299aafc0ea1d0d004bd34428668337096fca4bb0092123f655751cb5a2c` |
| **ROM Traduzida** (`Avalon Code (PT-BR).nds`) | `114.277.640` bytes | `DEF9C6FD` | `6e136e9c81e135101f93274e0d563528` | `f76e570694ffb59171e89b113c1cbb3565dd8759ee8922e50a4aeeed959baf04` |

> **Nota sobre o tamanho da ROM traduzida:** A ROM final tem `114.277.640` bytes porque o `ndspy` recompila os dados de forma compacta sem o preenchimento final (`0xFF`) de 128 MiB do cartucho comercial. O patch `.xdelta` é totalmente válido e verificado byte a byte por round-trip SHA-256.

---

## Como Aplicar o Patch

### Opção 1 — Windows (Interface Gráfica: Delta Patcher)

1. Baixe o **[Delta Patcher](https://www.romhacking.net/utilities/704/)** (ou **xdelta UI**).
2. Em **Original file**, selecione sua ROM limpa `Avalon Code.nds` (USA).
3. Em **XDelta patch**, selecione `Avalon Code (USA) [PT-BR].xdelta`.
4. Clique em **Apply patch** (se desejar manter a ROM original intacta, use a opção para salvar em um novo arquivo ou faça uma cópia antes).

### Opção 2 — Linha de Comando (`xdelta3`)

Com o `xdelta3` instalado no `PATH`, execute no diretório dos arquivos:

```bash
xdelta3 -d -s "Avalon Code.nds" "Avalon Code (USA) [PT-BR].xdelta" "Avalon Code (PT-BR).nds"
```

---

## Compatibilidade (Emuladores e Hardware)

- **Emuladores recomendados:** **melonDS**, **DeSmuME** e **DraStic** (Android).
- **Hardware real:** Compatível com **TWiLight Menu++** (DSi / 3DS) e flashcarts de Nintendo DS.
- **Saves:** Os arquivos de save (`.sav` / `.dsv`) da versão americana (`YOGE`) são estruturalmente compatíveis.

---

## Ferramentas e Reprodutibilidade

Todo o pipeline de extração, edição de fontes, validação e empacotamento está disponível na pasta `tools/`:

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
