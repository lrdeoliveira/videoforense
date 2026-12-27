# Mudanças deste fork (videoforense)

Fork de [JuneYaooo/rea-video](https://github.com/JuneYaooo/rea-video), licença Apache-2.0 (seção 4(b): arquivos modificados indicados). `LICENSE` e `NOTICE` do original foram mantidos. Ponto de partida: commit `9512756` do upstream.

## O que mudou

Português do Brasil (`pt`) virou o idioma padrão do relatório e da CLI, mantendo `zh` e `en`. A tradução é uma tabela inglês para português (`rea_video/locale/pt.json`); em `pt`, `T()`, `U()` e `LangDict` pegam o texto em inglês e devolvem a tradução da tabela (sem entrada, ficam em inglês). Para o resto do código, `pt` se comporta como `en`: `lang()` devolve `"en"`, então os prompts enviados a modelos continuam em inglês.

### Arquivos novos

- `rea_video/locale/pt.json`: tabela inglês para PT-BR (2008 textos).
- `scripts/extract_i18n.py`: extrai por AST os textos em inglês (`T`, `U`, `LangDict(en=...)`, `en=`/`*_en`, pares `(zh, en)`, `HELP`, `PREF_KEYS_EN`...); mostra o que falta, mescla traduções e poda chaves velhas.
- `scripts/check_i18n_pt.py`: valida a tabela (chaves existem no código, placeholders e crases idênticos, sem valores vazios, f-strings casam em tempo de execução).
- `CHANGES-FORK.md`: este arquivo.

### Saída em português sem ideogramas nem termos soltos em inglês (segunda leva)

- `rea_video/locale/pt_from_zh.json`: tabela zh para pt das palavras de opção que o leitor de imagem responde em chinês (tamanho de plano, ângulo, movimento, suporte, lente, velocidade, local, dia/noite, qualidade e temperatura da luz, formato do vídeo, gradação, emoção, tipos de texto). Consultada por `i18n.pt_zh()` quando o texto tem ideograma.
- `rea_video/i18n.py`: `pt_zh()`, `ptify()` (zh e vocabulário de cinema em inglês para pt), `ptify_tree()`, `ptify_display()`, `ptify_html()`, `pt_zh_text()`. `finalize` aplica `ptify_display` ao que é mostrado (summary, aspects, plano de filmagem), sem mexer nos prompts de geração nem nas respostas brutas do modelo.
- `rea_video/aspects/vocab.py`: `show()` devolve português em `pt` (antes caía em inglês); `canon()` entende palavras em pt; `pt_words()`.
- `rea_video/report.py`, `rea_video/videomd.py`: `report.md`, `report.html` e `VIDEO.md` passam pelo mesmo filtro (no `VIDEO.md` só o chinês é traduzido, para não alterar os prompts em inglês).
- `rea_video/cli.py`: `summary` mostra o rótulo humano ao lado do código (`ai_video (vídeo gerado por IA)`); novo subcomando `rerender`.
- `rea_video/vlm.py`, `rea_video/review.py`: com `--lang pt`, o modelo é instruído a escrever descrições livres em português do Brasil; esquema, chaves, enums e prompts de geração continuam em inglês.
- `rea_video/locale/pt.json`: "live action" virou "filmagem real"; termos de cinema em PT-BR (plano geral, close, plano detalhe, na altura dos olhos, plongée, contra-plongée, afastamento/aproximação de câmera, panorâmica, travelling, estabilizador).
- `scripts/check_i18n_pt.py --breakdown <pasta|breakdown.json>`: falha se houver ideograma no summary, na saída de `summary`, em `report.md`, `report.html`, `VIDEO.md` ou `video/`.
- Limite: descrições livres já gravadas num `breakdown.json` antigo (personagens, cenas) continuam no idioma em que o modelo as escreveu; só análises novas com `--lang pt` saem em português.

### Fichas de imagem por plano (pixelforense)

- `rea_video/fichas.py` e subcomando `videoforense fichas <pasta> [--ficha-visual] [--quadro first|last]`: chama o `pixelforense` (via `PIXELFORENSE_BIN` ou PATH) em `meta`, `cores`, `hash` e `ia` sobre o quadro-chave de cada plano e grava `fichas/<plano>.json` + `fichas/indice.json`. `--ficha-visual` roda `pixelforense ficha --motor api` só se `PIXELFORENSE_API_URL` e `PIXELFORENSE_MODEL` estiverem definidos.

### Metadados do arquivo de vídeo (`metadados`)

- `rea_video/metadados.py` e subcomando `videoforense metadados <vídeo> [-o arquivo.json] [--exiftool]`: `ffprobe -show_format -show_streams -show_chapters` organizado em JSON: arquivo (nome, tamanho, sha256, md5); contêiner (formato, duração, taxa de bits, marcas, todas as tags brutas e campos normalizados: data de criação, encoder, fabricante, modelo, software, GPS ISO 6709 em decimal, título/comentário/descrição/copyright/artista); faixas de vídeo (codec, perfil, nível, pix_fmt, bits por canal, SAR/DAR, rotação por tag `rotate` ou matriz, fps real x médio e VFR provável, quadros, cor, HDR PQ/HLG/Dolby Vision com mastering e CLL, tags); faixas de áudio; legendas/dados; timecode; capítulos; caixas de topo do MP4 (caixa `uuid` C2PA). Sinais de privacidade, edição e IA são indícios, nunca prova; as assinaturas de gerador/editor/plataforma reaproveitam `probe.provenance`. C2PA lido com `c2pa-python` (extra `[c2pa]` no `pyproject.toml`); sem a biblioteca, "não verificado". `--exiftool` mescla `exiftool -j -G -n` numa chave separada. Sem `-o`, imprime uma tabela curta.
- `rea_video/pipeline.py` (`finalize`): grava `metadados.json` na pasta de saída (só ffprobe) e guarda o resumo em `breakdown["metadados"]`; no `rerender` reaproveita o arquivo ou, se ele não existir, gera a partir do vídeo de origem (caminho registrado, ou ao lado da pasta de análise).
- `rea_video/report.py`, `rea_video/videomd.py`, `rea_video/cli.py` (`summary`): seção/linha "Metadados do arquivo" (aparelho, data, encoder, GPS sim/não, rotação, cor/HDR, áudio).
- `rea_video/cli_en.py`, `rea_video/locale/pt.json` (+58 textos), `docs/exemplo/metadados.json`, README.

### Arquivos modificados

- `rea_video/i18n.py`: `LANGS = ("pt", "zh", "en")`, padrão `pt`; busca na tabela; `lang()` / `ui_lang()` tratam `pt` como `en`; novos `real_lang()`, `real_ui_lang()`, `html_lang()`, `to_pt()`, `tr_ui()`, `lang_arg()`; aceita `pt`, `pt-br`, `pt_BR`.
- `rea_video/cli.py`, `rea_video/cli_en.py`: `--lang` aceita `pt` (e variantes), padrão `pt`; ajuda traduzida (inclusive os textos fixos do argparse); `prog` mostra `videoforense` quando chamado por esse nome.
- `rea_video/memory.py`: texto da preferência `lang`.
- `rea_video/report.py`: atributo `lang` do HTML (`pt-BR`).
- `rea_video/review.py`, `rea_video/generation.py`: `pt` segue o caminho do inglês (instruções e prompts para modelos); mapa de idiomas ganhou `pt`.
- `pyproject.toml`: alias `videoforense` em `[project.scripts]` e `locale/*.json` como package-data.
- `README.md`, `i18n/README_pt.md`: seção em PT-BR no topo.

### Quando só há estatística de pixel, quem viu os quadros decide

- Problema medido em 12 vídeos de banco (todos filmagem real): quando as ferramentas e o VLM divergiam, o veredito seguia as ferramentas mesmo sem evidência dura, e filmagem real saía como "render 3D", "render de código / template" ou "vídeo gerado por IA".
- `rea_video/pipeline.py`: nova `_vlm_sees_filmed()` (e `VLM_LEAD_MIN = 0.6`), usada em `finalize` logo depois de `fuse`. Se o leitor de imagem (VLM ou revisão de agente) dá ao grupo "filmado" pelo menos 60% e as ferramentas põem outro grupo na frente, e não há evidência dura (rótulo AIGC / C2PA, marca de gerador nos metadados, cadência de quadros duplicados medida atrás de uma chamada "AI video"; o sinal "interpolated" é só ritmo de nitidez e não conta), o veredito é 75% leitor + 25% ferramentas: as ferramentas ficam como segundo colocado. A marca "contestado" continua, com o texto "o veredito segue o VLM (as ferramentas só têm estatística de pixel...)". Correção do usuário (`user.label`) continua mandando. Com evidência dura, nada muda.
- Limite: se o próprio leitor de imagem erra (um vídeo de cidade à noite em que o VLM respondeu "render 3D"), a regra não corrige; a marca "contestado" só aparece quando os dois discordam sobre filmado ou não.
- `rea_video/locale/pt.json`: 1 texto novo.
- `docs/exemplo/`: vídeo de domínio público (Voice of America, ver `CREDITO.md`), storyboard, `summary.txt` e `fichas-indice.json`; o README ganhou a seção Exemplo e foi reescrito.

### O voto do leitor de imagem não se perde mais quando a resposta vem partida

- Problema medido em 15 vídeos de origem conhecida (6 filmagens, 5 de IA, 2 renders 3D, 2 em código): em 13 deles o leitor viu os quadros e votou, mas o voto era jogado fora. Ele fechava o JSON cedo e mandava os prompts num segundo objeto, e `parse_json` guardava só o último, sem `label_probs`. O veredito voltava a depender só da estatística de pixel.
- `rea_video/vlm.py` (`parse_json`): quando a resposta traz mais de um objeto, o que tem `label_probs` é juntado ao último. Resposta inteira e resposta cortada se comportam como antes.
- `rea_video/pipeline.py` (`visual_opinion`): se o plano volta sem voto, vale o voto da visão geral (`survey_look`), quando existe.
- Resultado nos mesmos 15 vídeos, com o leitor ao vivo: de 9 para 14 acertos. O erro que sobrou é um render 3D realista lido como vídeo de IA.

## Sincronizar com o upstream

`git fetch upstream && git merge upstream/main`. Textos novos em inglês que chegarem ficam em inglês no relatório em `pt` até serem traduzidos: rode `python3 scripts/extract_i18n.py --dump faltando.json`, traduza e mescle com `--merge`; `scripts/check_i18n_pt.py` confirma.
- `rea_video/speech.py`: comentário do modelo de fala em bengali reescrito (o nome do arquivo do modelo imitava o formato de uma chave de API e travava a varredura de segredos).
