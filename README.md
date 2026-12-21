# videoforense

**videoforense** desmonta um vídeo plano a plano e diz como ele foi feito. Para cada plano (trecho entre dois cortes) ele mede e descreve:

- **como a imagem foi produzida**: filmagem real, vídeo gerado por IA, render 3D, render de código/template, animação 2D, captura de tela, imagem parada em movimento (com a confiança e o "segundo colocado");
- **cortes e ritmo**, **enquadramento** (tamanho do plano, ângulo, suporte), **câmera** (movimento), **luz**, **gradação de cor**;
- **áudio** (voz, música, efeitos, batida), **legendas e sobreposições** (stickers, gráficos, títulos);
- **personagens e cenário** que aparecem;
- um **plano de refilmagem/refação** para recriar o vídeo.

A saída é `breakdown.json` (dados), `summary` (resumo no terminal), `report.md`/`report.html` (relatório com quadros) e `VIDEO.md` (formato aberto que agentes leem camada por camada).

É um fork do [rea-video](https://github.com/JuneYaooo/rea-video), de JuneYaooo (Apache-2.0; `LICENSE` e `NOTICE` do original mantidos). Todo o crédito pela ferramenta é do autor original; o README dele segue logo abaixo.

## Exemplo

Um vídeo real de domínio público, analisado com `videoforense decompose docs/exemplo/video.mp4 --vlm --lang pt`:

[Ver o vídeo (MP4, 10,8 s)](docs/exemplo/video.mp4)

![Storyboard dos 4 planos: gramado com bonecos de tackle, duas torcedoras diante de um painel, bola de futebol americano num suporte, menino entrevistado](docs/exemplo/storyboard.jpg)

Vídeo: reportagem da Voice of America, domínio público, [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Times_Square_Becomes_Football_Street_Fair.webm); recorte de 10,8 s. Detalhes em [`docs/exemplo/CREDITO.md`](docs/exemplo/CREDITO.md).

| | |
|---|---|
| Arquivo | 10,81 s, 640 x 360 (16:9), 29,97 fps, H.264 + áudio AAC mono; encoder `Lavf` (arquivo reencodado, sem data de criação nem rótulo AIGC/C2PA nos metadados) |
| Planos e ritmo | 4 planos, 16,6 cortes por minuto, plano médio de 2,7 s, 0 jump cuts |
| Veredito | **filmagem real nos 4 planos** (confiança 0,70 a 0,92 por plano, 0,74 no geral); 3 planos aparecem como "contestado" porque as ferramentas, só com estatística de pixel, diziam "vídeo gerado por IA" e o leitor de imagem viu filmagem real |
| Enquadramento | planos detalhe (44%), close (19%) e plano médio fechado (18%); câmera na altura dos olhos; o sujeito é um rosto em 62% do tempo |
| Câmera | câmera em movimento, na mão (100%) |
| Luz | frontal, luz natural fria de dia nublado (a medição automática marcou "luz dura"); fundo nítido |
| Gradação | vívida, alta saturação, contraste normal, geral frio |
| Áudio | voz de repórter e sons diretos (5 efeitos detectados); sem música; stems separados (original, voz, música) |
| Sobreposições | marca d'água do canal em todos os planos (logo) e 1 sticker/GIF animado nos primeiros 3,9 s |
| Personagens | 5 (participante de vermelho, instrutor de preto, duas torcedoras com capacetes, pessoa que chuta, menino entrevistado de gorro azul) |
| Cenários | 3 (avenida com gramado sintético, painel "TOUCHDOWN", área do "Super Toboggan") |
| Momentos especiais | 2 (00:01.5 e 00:04.5) com quadros-chave e clipes |
| Paleta por plano (pixelforense) | 1: `#191717` `#1d382d` `#1b264e` `#534f4f` `#edeae1` · 2: `#121110` `#483d3d` `#847170` `#c4bbbf` `#f9f34d` · 3: `#265748` `#2e634e` `#20463b` `#342626` `#e5f7f7` · 4: `#0f1219` `#253459` `#493a3a` `#3170b4` `#717c94` |
| Sinais de IA da imagem (pixelforense, por plano) | 10/100 nos 4 quadros, "poucos ou nenhum sinal nos metadados" (triagem, não prova) |

### Metadados do arquivo

`videoforense metadados docs/exemplo/video.mp4` (só ffprobe, sem modelo; o `decompose` grava o mesmo em `metadados.json`):

| | |
|---|---|
| Arquivo | `video.mp4`, 833.461 bytes, sha256 `1c45c9c8…ff2247` |
| Contêiner | MP4 (`isom`; compatíveis `iso2`, `avc1`, `mp41`), 10,811 s, 617 kb/s, 2 faixas |
| Vídeo | H.264 High, nível 3.0, `yuv420p` 8 bits, 640 x 360 (SAR 1:1, DAR 16:9), 29,97 fps constante, 324 quadros, 559 kb/s, cor `bt470bg` faixa `tv`, sem HDR, sem rotação |
| Áudio | AAC LC, 44,1 kHz, mono, 48 kb/s |
| Aparelho, data, GPS | não constam (sem fabricante/modelo, sem data de criação, sem localização) |
| Encoder | `Lavf63.16.100` (contêiner) e `Lavc63.24.100 libx264` (faixa de vídeo) |
| C2PA | ausente |
| Sinais de edição | encoder do ffmpeg, `handler_name` genérico (`VideoHandler`/`SoundHandler`) e sem data: arquivo remontado pelo ffmpeg, re-encode provável |
| Sinais de IA | nenhum nos metadados; a ausência de dados de câmera não prova geração por IA |

Os sinais de privacidade, edição e IA são **indícios, nunca prova**: plataformas, mensageiros e exportadores também reescrevem e apagam metadados. Trecho do JSON ([`metadados.json`](docs/exemplo/metadados.json), completo):

```json
{
  "arquivo": {"nome": "video.mp4", "tamanho_bytes": 833461, "sha256": "1c45c9c8a1f85a1a…", "md5": "b9d7ac9d683430417041d491c03c7ec5"},
  "conteiner": {"formato": "mov,mp4,m4a,3gp,3g2,mj2", "duracao_s": 10.811, "taxa_bits": 616761, "marca_principal": "isom",
                "normalizado": {"data_criacao": null, "encoder": "Lavf63.16.100", "fabricante": null, "modelo": null, "gps": null}},
  "video": [{"codec": "h264", "perfil": "High", "pix_fmt": "yuv420p", "largura": 640, "altura": 360, "rotacao_graus": 0,
             "fps_real": 29.97, "fps_variavel_provavel": false, "quadros": 324,
             "cor": {"espaco": "bt470bg", "faixa": "tv"}, "hdr": {"e_hdr": false, "tipo": null}}],
  "audio": [{"codec": "aac", "perfil": "LC", "taxa_amostragem_hz": 44100, "canais": 1, "layout": "mono"}],
  "ia": {"c2pa": {"status": "ausente"}},
  "sinais": {"privacidade": [], "edicao": ["Software de edição/exportação registrado: 'Lavf63.16.100' (casa com Lavf).", "…"], "gps_presente": false}
}
```

Limite visível no exemplo: a leitura de luz por estatística errou o plano 1 ("ambiente noturno"; o plano é diurno) e o suporte de câmera dos planos 1 a 3 ("tripé") não bate com uma reportagem na mão. A conferência pelos quadros existe para isso.

Trecho do `summary`:

```text
# 1 0.00- 1.97 live_action (filmagem real) 0.70 (segundo colocado ai_video (vídeo gerado por IA) 0.17) | sobreposições:animated_sticker
   ← contestado: As ferramentas dizem vídeo gerado por IA, o VLM diz filmagem real; o veredito segue o VLM
     (as ferramentas só têm estatística de pixel, sem evidência dura): confira os quadros...
# 2 1.97- 3.97 live_action (filmagem real) 0.92 | sobreposições:animated_sticker,static_graphic
Edição: 16.6 cortes por minuto, plano médio de 2.7s em filmagem real; 4 montagem(ns) de câmera / locação(ões)
Personagem E Menino entrevistado | Criança de cerca de 8-10 anos, gorro de lã azul-turquesa com o logo 'XLVIII', faixas pintadas sob os olhos...
```

Arquivos completos em [`docs/exemplo/`](docs/exemplo): [`summary.txt`](docs/exemplo/summary.txt), [`metadados.json`](docs/exemplo/metadados.json) e [`fichas-indice.json`](docs/exemplo/fichas-indice.json) (o `report.md` completo tem 49 KB e fica de fora).

## Instalar

Precisa de Python 3.10+ e ffmpeg (macOS: `brew install ffmpeg`).

```bash
git clone https://github.com/lrdeoliveira/videoforense && cd videoforense
python3 -m venv .venv && .venv/bin/pip install -e ".[ocr]"   # ".[ocr,asr]" adiciona reconhecimento de fala local
.venv/bin/videoforense --help
```

## Uso rápido

```bash
videoforense decompose meu-video.mp4 -o saida/meu-video --lang pt     # só medições (rápido, sem modelo)
videoforense decompose meu-video.mp4 -o saida/meu-video --vlm         # com leitura dos quadros (recomendado)
videoforense summary saida/meu-video/breakdown.json                   # resumo no terminal
videoforense rerender saida/meu-video --lang pt                       # refaz veredito e relatórios sem decodificar nem chamar modelo
videoforense metadados meu-video.mp4 [-o meta.json] [--exiftool]      # metadados do arquivo: aparelho, data, GPS, cor/HDR, C2PA, sinais de edição/IA
videoforense fichas saida/meu-video                                   # uma ficha de imagem por plano (pixelforense)
videoforense review saida/meu-video                                   # agente olha os quadros...
videoforense apply-review saida/meu-video --by <nome>                 # ...e a resposta entra no veredito
```

O relatório fica em `saida/meu-video/report.md` e `report.html`.

**Como ligar a leitura de quadros (`--vlm`).** Sem ela, só valem as medições de pixel, que erram em filmagem real de noite, macro e telas. Três caminhos:

- um agente de linha de comando instalado na sua máquina lê os quadros pelo seu próprio login, sem chave de API: `REA_VLM_READER=<nome do CLI>` (valores aceitos em `rea_video/vlm.py`; detalhes em `rea_video/claude_reader.py`);
- um endpoint de modelo com visão, compatível com a API de chat: `REA_VLM_BASE_URL`, `REA_VLM_API_KEY` e `REA_VLM_MODEL`;
- o agente que está rodando a ferramenta olha os quadros com `review` e devolve com `apply-review`.

## O que muda em relação ao rea-video

- **Português do Brasil por padrão**: relatório, `summary` e ajuda da CLI saem em PT-BR; `zh` e `en` seguem com `--lang`. Opções que o leitor responde em chinês ou inglês (tamanho de plano, ângulo, movimento, hora do dia, emoção) também saem em português. A tradução fica isolada em `rea_video/locale/pt.json` e `pt_from_zh.json`, sem renomear pacote nem módulos.
- **Quando só há estatística de pixel, quem viu os quadros decide.** Se o leitor de imagem vê filmagem real com confiança de pelo menos 60% e as ferramentas só têm estatística de pixel (sem rótulo AIGC/C2PA, sem gerador nos metadados, sem cadência de quadros medida), o veredito segue o leitor e as ferramentas viram "segundo colocado"; o plano continua marcado como "contestado" para revisão. Com evidência dura, o comportamento original continua. Antes, filmagem real saía como "render 3D" ou "render de código".
- **`videoforense fichas <pasta>`**: uma ficha por plano feita pelo [pixelforense](https://github.com/lrdeoliveira/pixelforense) (paleta hex, brilho, contraste, temperatura, pHash, sinais de IA da imagem). `--ficha-visual` e `--quadro last` são opcionais. O binário vem de `PIXELFORENSE_BIN` ou do PATH.
- **`videoforense metadados <vídeo>`**: tudo o que o arquivo guarda sobre si (ffprobe): contêiner e marcas, tags brutas e normalizadas (data, encoder, aparelho, software, GPS em decimal), uma ficha por faixa de vídeo (perfil, cor, HDR/Dolby Vision, rotação, fps real x médio, quadros), de áudio, legendas, timecode e capítulos, hashes, caixa/credencial C2PA (com `pip install ".[c2pa]"`; sem a biblioteca sai "não verificado") e sinais de privacidade, edição e IA. `--exiftool` mescla `exiftool -j -G -n` se o binário existir. O `decompose` e o `rerender` gravam `metadados.json` na pasta e o relatório ganha a seção "Metadados do arquivo". Irmão do `meta` do pixelforense.
- **`videoforense rerender <pasta>`**: refaz análises antigas com as regras atuais, sem modelo.
- **Comando `videoforense`** como alias de `rea-video` (os dois funcionam).

Lista completa e instruções de sincronização com o upstream em [`CHANGES-FORK.md`](CHANGES-FORK.md). Para manter a tradução em dia: `python3 scripts/extract_i18n.py` e `python3 scripts/check_i18n_pt.py`.

**Ferramenta irmã:** [pixelforense](https://github.com/lrdeoliveira/pixelforense) faz a engenharia reversa de **uma imagem** (metadados, paleta, hashes, sinais de IA); o videoforense usa o pixelforense nos quadros-chave dos planos.

**Crédito e licença:** ferramenta original de JuneYaooo ([rea-video](https://github.com/JuneYaooo/rea-video)), Apache-2.0; as mudanças deste fork estão sob a mesma licença (`LICENSE`, `NOTICE` e [`CHANGES-FORK.md`](CHANGES-FORK.md)).

---

<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/brand/logo-light.svg">
  <img src="docs/brand/logo-dark.svg" width="400" alt="rea-video">
</picture>

Reverse-engineer any video.

Shot by shot: was it filmed, AI-generated or coded, and how to remake it.

Every breakdown is written in **[VIDEO.md](https://videomd.github.io/videomd/)**, an open format that agents read layer by layer.

[Website](https://www.reavideo.ai) | [中文](i18n/README_zh.md) | English | [Русский](i18n/README_ru.md) | [日本語](i18n/README_ja.md) | [한국어](i18n/README_ko.md) | [Español](i18n/README_es.md) | [Português](i18n/README_pt.md) | [Français](i18n/README_fr.md) | [Deutsch](i18n/README_de.md) | [Tiếng Việt](i18n/README_vi.md) | [বাংলা](i18n/README_bn.md) | [Türkçe](i18n/README_tr.md)

**⚠️ Notice: rea-video is an open-source project. I have not launched and will not launch any cryptocurrency token. Any token using this project’s name is not affiliated with me, and I do not endorse it or accept fees from it. Please be cautious of scams.**

[![Stars](https://img.shields.io/github/stars/JuneYaooo/rea-video?style=flat)](https://github.com/JuneYaooo/rea-video/stargazers)
![Python](https://img.shields.io/badge/python-%E2%89%A53.10-blue)
![Agent](https://img.shields.io/badge/runs%20in-Claude%20Code%20%7C%20Codex-8A2BE2)
[![Output: VIDEO.md](https://img.shields.io/badge/output-VIDEO.md-3d4fd6)](https://videomd.github.io/videomd/)

<a href="https://trendshift.io/repositories/334878" target="_blank"><img src="https://trendshift.io/api/badge/trendshift/repositories/334878/daily" alt="JuneYaooo/rea-video | Trendshift" width="250" height="55"></a>

[![Visit our website](https://img.shields.io/badge/Visit%20our%20website-6644D8?style=for-the-badge)](https://www.reavideo.ai) [![Join our Discord](https://img.shields.io/badge/Join%20our%20Discord-5865F2?style=for-the-badge&logo=discord&logoColor=white)](https://discord.gg/dZj8D3GqWT) [![WeChat group](https://img.shields.io/badge/WeChat%20group-07C160?style=for-the-badge&logo=wechat&logoColor=white)](i18n/README_zh.md#社区) [![Follow on X](https://img.shields.io/badge/Follow%20%40yao__june12106-000000?style=for-the-badge&logo=x&logoColor=white)](https://x.com/yao_june12106)

⭐ *Help more people find rea-video. Star this repo!*

<img src="docs/cases/demo.gif" width="440" alt="Left: TikTok original shot on a phone; right: someone's AI remake with a different product">

Left: a TikTok ad shot on a phone. Right: an AI remake with another product. rea-video's verdict: the left is all live footage, one set and two camera positions; the right is all AI, 8 shots across 3 generations.

</div>

## Quick start

rea-video is built for AI agents. In Claude Code, Codex or any agent that can run commands, say:

```text
Install https://github.com/JuneYaooo/rea-video, then break down this video: /path/to/video.mp4
```

The agent installs the CLI, learns the workflow and runs the whole thing. You need ffmpeg and Python 3.10+.

You can also install rea-video as an agent plugin, which adds its skill to your agent:

```bash
# Codex
codex plugin marketplace add JuneYaooo/rea-video
codex plugin add rea-video@rea-video

# Claude Code
claude plugin marketplace add JuneYaooo/rea-video
claude plugin install rea-video@rea-video

# Antigravity
npx skills add JuneYaooo/rea-video -g -a antigravity -y
```

`.agents/plugins/marketplace.json` is the agent-agnostic marketplace entry. The agent still installs the CLI the first time it runs a breakdown.

Breakdowns are fully upgraded. Each one gives you two outputs:

- **Report** (`report.html` / PDF), for you: more reader-friendly, with a clearer structure, easier to learn from and to understand how the video was made and how to remake it.
- **[VIDEO.md](https://videomd.github.io/videomd/)**, for your AI: layered, so the AI reads only what a question needs and uses fewer tokens.

You can also hook up a video-capable model (Gemini or Doubao both work) by giving the agent its endpoint and key. That makes the live/AI/3D calls more accurate and adds a reverse-engineered prompt for every shot. It works fine without one; if your agent can see images, it checks the uncertain shots itself.

Not sure which model to pick? [ReaVideo Bench](https://reavideobench.org) has GPT, Gemini and Claude break down the same 17 videos and scores them by video type and by skill. It's a first pilot: the reference answers were written by AI and haven't been reviewed by a human.

> Reports are written in whichever language you ask in (Chinese or English). The example reports below are in English.

## Updates

- **2026-11-21**: Clearer report layout. Remake plans default to the official MiniMax H3 and follow the model you name.
- **2026-11-19**: Magic videos: finds the reveal of each trick, frame by frame with a slow-motion clip. Highlights (twists, climaxes, goofs) when you ask for them.
- **2026-11-17**: Better timing of cuts and moves.
- **2026-11-15**: Remake plans are made for the model you choose. The report is split into a breakdown part and a remake part.
- **2026-11-11**: VIDEO.md breakdown package, rewritten report, sound effects separated on their own track.

## What it can break down

| Video type | Examples | What you get |
|---|---|---|
| Live footage | Talking-head, tabletop, handheld product demo, vlog, store visit | Setups and camera positions, framing, camera moves, lighting (12 setups with gear lists), color grade |
| AI video | Text/image-to-video, AI short drama, AI music video | Evidence, a reverse-engineered prompt per shot, how to batch into generations and which model to use |
| Avatar | A portrait driven by audio, lip-sync | Which shots are avatar shots, what portrait and audio you need |
| 3D / animation | Blender / C4D explainers, product animation, 2D animation, stop-motion | Whether to generate with a video model or render from 3D code |
| Code / template | Kinetic type, UI demos, charts, slide-style cards | Text, layout and motion timing, ready to rebuild as a Remotion project |
| Screen recording | Software tutorials, web demos | Which parts are real material you'll need to record yourself |
| Mixed / edits | AI characters + code UI + real screen capture; live footage with AI edits | Each shot judged separately, then reassembled on the original timeline |

Besides how the visuals were made, every breakdown also covers:

- Captions and styled text: start and end of each line (exports to SRT / ASS), plus color, outline and how the text comes in
- Stickers, emoji, picture-in-picture: where they sit and how long they stay
- Editing: where the cuts are, how fast, whether they hit the beat
- Audio: human or AI voice, AI or library music and its BPM, where each sound effect lands
- Material you'll need to supply yourself: screen recordings, screenshots, product photos

For magic videos it also finds the reveal of each trick: when and how the object changes, laid out frame by frame and zoomed in, plus a slow-motion clip. Ask for highlights and it pulls out twists, climaxes and goofs too.

## Examples

The sample videos in `docs/cases/videos/` are re-compressed to keep the repo small, which strips the TikTok / Douyin platform tags. So if you run them yourself, you'll get different results from the reports below, especially without a vision model. To reproduce them, use the original downloads from the platform.

<table>
<tr>
<td width="50%" valign="top">
<a href="docs/cases.md#2-混合片ai-人物对话--代码界面--真实录屏"><img src="docs/cases/dual_role/thumb.jpg"></a><br>
<b>Mixed-media clip</b> · 19 s · 10 shots<br>
AI characters talking + code-built UI + 8 s of real screen recording. The 5 dialogue shots are broken up by UI segments but share one set, so a single generation covers all of them.<br>
<a href="docs/cases/videos/dual_role.mp4">Video</a> · <a href="docs/cases/dual_role/report_en.md">Report</a>
</td>
<td width="50%" valign="top">
<a href="docs/cases.md#3-3d-科普片咸鸭蛋为什么会流油"><img src="docs/cases/salted_egg/thumb.jpg"></a><br>
<b>3D explainer</b> · 67 s · 21 shots<br>
All 3D, AI narration. You can do it in 10 video generations, or have an LLM write Blender / Three.js code.<br>
<a href="docs/cases/videos/salted_egg.mp4">Video</a> · <a href="docs/cases/salted_egg/report_en.md">Report</a>
</td>
</tr>
<tr>
<td width="50%" valign="top">
<a href="docs/cases.md#4-代码-ui-动效产品宣传片"><img src="docs/cases/v10/thumb.jpg"></a><br>
<b>Product promo</b> · 70 s · 12 shots<br>
83% code-driven motion graphics, 12% screen recording. No video model needed; one Remotion project does it.<br>
<a href="docs/cases/videos/v10_oiioii_gen_coding_first.mp4">Video</a> · <a href="docs/cases/v10/report_en.md">Report</a>
</td>
<td width="50%" valign="top">
<a href="docs/cases.md#5-ai-音乐-mv歌是-ai-写的还是曲库的"><img src="docs/cases/qing_mv/thumb.jpg"></a><br>
<b>AI music video</b> · 165 s · 86 shots<br>
Correctly flags the song as AI-generated (it was made with Suno). The vision model called some shots "live-action drama"; the agent spotted fake Chinese characters on a scroll and ruled them AI.<br>
<a href="docs/cases/videos/qing_mv.mp4">Video</a> · <a href="docs/cases/qing_mv/report_en.md">Report</a>
</td>
</tr>
<tr>
<td width="50%" valign="top">
<a href="docs/cases.md#6-实拍带货沉浸式开箱"><img src="docs/cases/unboxing/thumb.jpg"></a><br>
<b>Live-action unboxing</b> · 72 s · 29 shots<br>
All real footage: an overhead phone rig, one rug, one camera position, no voice-over, room sound plus library BGM. After platform transcoding, the offline tools called 35% of it AI; after agent review it came out 97% live-action.<br>
<a href="docs/cases/videos/unboxing.mp4">Video</a> · <a href="docs/cases/unboxing/report_en.md">Report</a>
</td>
</tr>
</table>

## Remakes

After rea-video breaks a video down, the remake recipe in [capsule-cinema](https://github.com/JuneYaooo/capsule-cinema) generates a new version that keeps the original's camera, motion, pacing and transitions and swaps only the elements you pick.
These were made with a self-hosted MiniMax H3, using the original shot as the motion reference and keyframes with the swapped elements (gpt-image-2) for the look.
Remake plans use the official MiniMax H3 specs by default. Name another model, or set the one you usually use, and the plan follows that model instead.
Below are three remakes OiiOii showed in its WeChat articles. We made two versions of each: one with the same swap as OiiOii, and one that also swaps the subject, setting and props.
Each GIF plays four versions in sync: the original, OiiOii's remake, our remake and the element-swap version.

<table>
<tr><td>
<b>Overhead outfit change</b> · 12 s<br>
Same swap: woman → man, three outfits → matching menswear. Element swap: a girl in three historical Hanfu outfits in a Chinese study; the remote becomes a round fan.<br>
<img src="docs/cases/remake/outfit.gif"><br>
<a href="docs/cases/remake/outfit_compare.mp4">HD comparison video (with audio)</a> · <a href="docs/cases/remake/outfit_sheet.jpg">same-moment stills</a>
</td></tr>
<tr><td>
<b>Paper-craft / watercolor animation</b> · 30 s<br>
Same swap: new clay girl as the lead. Element swap: a fox; forest → coral reef, clouds → starry sky, sunset → aurora.<br>
<img src="docs/cases/remake/paper.gif"><br>
<a href="docs/cases/remake/paper_compare.mp4">HD comparison video (with audio)</a> · <a href="docs/cases/remake/paper_sheet.jpg">same-moment stills</a>
</td></tr>
<tr><td>
<b>Handheld product video</b> · 21 s · 11 shots<br>
Same swap: an original new product, English sticker → Chinese caption. Element swap: pink product, kitchen → camping table, new ingredients.<br>
<img src="docs/cases/remake/juicer.gif"><br>
<a href="docs/cases/remake/juicer_compare.mp4">HD comparison video (with audio)</a> · <a href="docs/cases/remake/juicer_sheet.jpg">same-moment stills</a>
</td></tr>
</table>

The HD comparison videos use the original audio. The originals and OiiOii versions come from the articles and are shown for comparison only.

You can also do the remake in [ChatCut](https://chatcut.io/r/github-e4rd), a hosted AI video editor: there is no model to set up, and the generated shots land on a timeline you can keep editing. <sub>Sponsor</sub>

## Sponsors

rea-video is free and open source. Sponsors help keep it maintained.

<table><tr>
<td align="center" width="200"><a href="https://chatcut.io/r/github-e4rd"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/brand/chatcut-logo-light.svg">
  <img src="docs/brand/chatcut-logo-dark.svg" height="32" alt="ChatCut">
</picture></a></td>
<td><b><a href="https://chatcut.io/r/github-e4rd">ChatCut</a></b> is an AI video editor for Claude Code and Codex that generates the shots, cuts them on a timeline and exports the finished video.<br>
<a href="https://chatcut.io/r/github-e4rd">Try ChatCut for free</a></td>
</tr><tr>
<td align="center" width="200"><a href="https://www.doubao.com/download/desktop?ug_apk_token=2NKHb"><img src="docs/brand/doubao-logo.png" height="80" alt="Doubao"></a></td>
<td><b><a href="https://www.doubao.com/download/desktop?ug_apk_token=2NKHb">Doubao</a></b> is ByteDance's AI assistant. Its desktop app has a work mode that installs skills and runs tasks on your computer, with Seedance video and Seedream image generation built in, so you can go from a breakdown to script, storyboard and shots without setting up a model. Doubao is currently available to users in China only.<br>
New users get 30 days of membership free, plus 8,800 credits from daily check-ins.<br>
<a href="https://www.doubao.com/download/desktop?ug_apk_token=2NKHb">Download Doubao for desktop</a></td>
</tr></table>

<sub>Sponsored · <a href="https://reavideo.ai/en/contact/">Become a sponsor</a></sub>

## Accuracy

Accuracy of the how-it-was-made call, weighted by shot duration:

| | Tuning set (15) | Holdout (16) | Re-encoded WeChat videos (10) |
|---|---|---|---|
| Tools only (offline, free) | 98.3% | 99.6% / 98.9% | 88.6% |
| + vision model (Gemini) | — | 99.6% / 99.8% | 99.6% |
| + agent visual review | — | 99.6% / 99.8% | 100% |

The Holdout column shows two numbers: holdout (9 videos) and holdout2 (7 videos).

On original files, the tools alone are usually enough. Videos downloaded from platforms have been recompressed, which wipes out the noise evidence, so you need a visual check to get back above 99%.

Real-asset detection is 97–99%; on nine hand-labelled clips, shot boundaries reach 95% recall and 94% precision. Numbers and how to reproduce them: [eval/RESULTS.md](eval/RESULTS.md).

## How it works

![rea-video pipeline](docs/flow/rea-flow_en.svg)

1. Split: cut the video into shots and split the audio into voice, music and effects.
2. Gather evidence: measure (frame cadence, sensor noise, whether the whole image moves as one flat plane, AIGC tags in the metadata), look (hands, text, physics) and listen (BPM, key, singing vs speech).
3. Decide: hard evidence like AIGC tags and frame cadence beats "looks like". Conflicts get flagged for the agent to check visually.
4. Plan the remake: batch shots according to what the target video model can actually do, such as max clip length, multi-shot support and how many reference images it takes.

## Star History

[![Star History Chart](https://api.star-history.com/svg?repos=JuneYaooo/rea-video&type=Date)](https://star-history.com/#JuneYaooo/rea-video&Date)

## FAQ

<details>
<summary>How is this different from one-click remake tools like Hypit?</summary>

[Hypit](https://github.com/hypit-ai/hypit) takes a reference video and makes a new one: the agent reads frame grids to understand the original, generates footage with the models it supports (Seedance, PixVerse, MiniMax, Wan and others), and renders captions and motion graphics in HTML.

It doesn't ask how the original was made. A live-action source goes through the same pipeline; it won't tell you how many cameras were used or how it was lit. What AI video it can match depends on the models it supports: no Kling or Veo, no dedicated avatar or 3D path, and no AI music (you bring your own). It's strongest on talking-head, podcast and interview videos that follow a script, and weaker on music-driven edits, product motion graphics and cinematic shorts.

rea-video doesn't render a video. It works out shot by shot whether something was filmed, AI-generated or built in code, then gives a shooting plan, prompts or a code approach for each. For a quick lookalike, Hypit is faster. To understand how the original was made and remake it cheaply, use rea-video. They work fine together.

</details>

<details>
<summary>Do I need a video-capable model? What does it cost?</summary>

No. Tools-only mode is offline and free, and already accurate on original files. For recompressed platform downloads, add a video-capable model (Gemini or Doubao both work) or use an agent that can see images; you pay whatever that service charges. Automatic video generation (capsule-cinema) does a free dry run first and only calls paid models after you confirm.

</details>

<details>
<summary>Can it remake the whole video automatically?</summary>

Partly. With [capsule-cinema](https://github.com/JuneYaooo/capsule-cinema) installed, AI shots are generated and placed back on the original timeline automatically. You film the live shots from the shooting plan, and the agent writes the code shots as a Remotion project. See [docs/replicate.md](docs/replicate.md).

</details>

<details>
<summary>Can it break down a multi-episode short drama?</summary>

rea-video works on one video at a time. For multi-episode short dramas with a running story, see [rea-toon](https://github.com/JuneYaooo/rea-toon).

</details>

<details>
<summary>What is VIDEO.md, and why does rea-video write one?</summary>

Every skill has a `SKILL.md`; every video gets a `VIDEO.md`. It is an open format for video breakdowns, made so that models read only what a question needs. A full breakdown runs to hundreds of thousands of tokens; VIDEO.md lays it out in levels: a card of a few hundred tokens, an overview and map, a timeline with one line per shot, then one file per shot. Every file states its size, and what is seen on screen is kept apart from what the tools infer.

rea-video writes one into every output folder (`out/ref/VIDEO.md`), and its agent skill reads it instead of the raw data. Other agents and tools can read it without knowing rea-video: `pip install videomd`, then `videomd check out/ref`. The spec and guides are at [videomd.github.io/videomd](https://videomd.github.io/videomd/).

</details>

<details>
<summary>Can I just repost someone else's video?</summary>

No. rea-video is for learning a video's structure, pacing and techniques, then remaking it with material you have the rights to. Don't reuse other people's footage, music, characters or likeness. Follow platform rules and local AI-content labeling requirements when you publish.

</details>

## Docs

- [Workflow](docs/en/workflow.md): from install to remake plan
- [What it detects](docs/en/what-it-detects.md): visuals, camera, lighting, color and audio
- [CLI](docs/en/cli.md): commands and options
- [ReaVideo Bench](https://github.com/ReaVideoLab/rea-video-bench): compare AI models on breaking down videos, or test your own

For English reports and CLI messages, run `rea-video prefs lang en`.

## Community

Questions, breakdowns and remake ideas: [GitHub Discussions](https://github.com/JuneYaooo/rea-video/discussions). Chat with us on [Discord](https://discord.gg/dZj8D3GqWT). Chinese speakers can also find us on [linux.do](https://linux.do/).

Want a video broken down? Open a [request issue](https://github.com/JuneYaooo/rea-video/issues/new?template=request_breakdown.yml) with the link and we'll publish the result as a case.

## Credits

Inspired by [REA (Reverse Engineer Anything)](https://github.com/morluto/rea): work back from what you see to how it was made, back every claim with evidence, and verify by measuring.

Sound separation uses [UVR MDX-Net](https://github.com/TRvlvr/model_repo) for voice and music, and [BandIt v2](https://github.com/kwatcharasupat/bandit-v2) (Watcharasupat, Wu and Orife; weights CC BY-SA 4.0) for sound effects. Both models are downloaded on first use and are not part of this repo.
