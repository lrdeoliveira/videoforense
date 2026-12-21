# Mudanças deste fork (videoforense)

Fork de [JuneYaooo/rea-video](https://github.com/JuneYaooo/rea-video), licença Apache-2.0 (seção 4(b): arquivos modificados indicados). `LICENSE` e `NOTICE` do original foram mantidos. Ponto de partida: commit `9512756` do upstream.

## O que mudou

Português do Brasil (`pt`) virou o idioma padrão do relatório e da CLI, mantendo `zh` e `en`. A tradução é uma tabela inglês para português (`rea_video/locale/pt.json`); em `pt`, `T()`, `U()` e `LangDict` pegam o texto em inglês e devolvem a tradução da tabela (sem entrada, ficam em inglês). Para o resto do código, `pt` se comporta como `en`: `lang()` devolve `"en"`, então os prompts enviados a modelos continuam em inglês.

### Arquivos novos

- `rea_video/locale/pt.json`: tabela inglês para PT-BR (1996 textos).
- `scripts/extract_i18n.py`: extrai por AST os textos em inglês (`T`, `U`, `LangDict(en=...)`, `en=`/`*_en`, pares `(zh, en)`, `HELP`, `PREF_KEYS_EN`...); mostra o que falta, mescla traduções e poda chaves velhas.
- `scripts/check_i18n_pt.py`: valida a tabela (chaves existem no código, placeholders e crases idênticos, sem valores vazios, f-strings casam em tempo de execução).
- `CHANGES-FORK.md`: este arquivo.

### Arquivos modificados

- `rea_video/i18n.py`: `LANGS = ("pt", "zh", "en")`, padrão `pt`; busca na tabela; `lang()` / `ui_lang()` tratam `pt` como `en`; novos `real_lang()`, `real_ui_lang()`, `html_lang()`, `to_pt()`, `tr_ui()`, `lang_arg()`; aceita `pt`, `pt-br`, `pt_BR`.
- `rea_video/cli.py`, `rea_video/cli_en.py`: `--lang` aceita `pt` (e variantes), padrão `pt`; ajuda traduzida (inclusive os textos fixos do argparse); `prog` mostra `videoforense` quando chamado por esse nome.
- `rea_video/memory.py`: texto da preferência `lang`.
- `rea_video/report.py`: atributo `lang` do HTML (`pt-BR`).
- `rea_video/review.py`, `rea_video/generation.py`: `pt` segue o caminho do inglês (instruções e prompts para modelos); mapa de idiomas ganhou `pt`.
- `pyproject.toml`: alias `videoforense` em `[project.scripts]` e `locale/*.json` como package-data.
- `README.md`, `i18n/README_pt.md`: seção em PT-BR no topo.

## Sincronizar com o upstream

`git fetch upstream && git merge upstream/main`. Textos novos em inglês que chegarem ficam em inglês no relatório em `pt` até serem traduzidos: rode `python3 scripts/extract_i18n.py --dump faltando.json`, traduza e mescle com `--merge`; `scripts/check_i18n_pt.py` confirma.
