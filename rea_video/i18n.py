"""Report language.

Chinese is the source language of every user-facing string; English sits next to it. Fork addition: "pt" (pt-BR)
is the default and is resolved from the English text through locale/pt.json (English -> Portuguese; a miss falls
back to the English text). Everywhere else pt behaves like en (lang() / ui_lang() report "en" for it; use
real_lang() / real_ui_lang() for the actual code). Two helpers:

  T("中文", "English")          pick the string for the current report language (optional .format kwargs)
  LangDict(zh={...}, en={...})  a code -> text mapping that resolves per language, so existing `X_ZH[code]`
                                lookups (and the `*_zh` fields they fill in breakdown.json) follow the language

The language is set once per run (`set_lang`), from `--lang` / prefs, and stored in breakdown["lang"] so
`finalize` / `summary` / `apply-review` render later in the same language. Default: pt.
"""
from __future__ import annotations

import contextlib
import contextvars
import functools
import json
import os
import re
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Iterator

LANGS = ("pt", "zh", "en")
DEFAULT_LANG = "pt"
LANG_NAMES = {"pt": "Português (Brasil)", "zh": "中文", "en": "English"}
_lang: contextvars.ContextVar[str] = contextvars.ContextVar("rea_video_lang", default=DEFAULT_LANG)
_ui_lang: contextvars.ContextVar[str] = contextvars.ContextVar("rea_video_ui_lang", default=DEFAULT_LANG)

# ---------------------------------------------------------------- Portuguese table (English -> pt-BR)
_PT_FILE = Path(__file__).with_name("locale") / "pt.json"


@functools.lru_cache(maxsize=1)
def _pt_table() -> tuple[dict, list]:
    """(exact table, [(regex, [expr names], pt template)] for f-string keys)."""
    try:
        table = json.loads(_PT_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}, []
    patterns = []
    for key, val in table.items():
        if "{" not in key:
            continue
        parts = _split_fields(key)
        if not any(kind == "f" for kind, _ in parts):
            continue
        if not any(kind == "t" and text.strip() for kind, text in parts):
            continue  # nothing but placeholders: would match any text
        names, rx = [], []
        for kind, text in parts:
            if kind == "t":
                rx.append(re.escape(text))
            else:
                names.append(text)
                rx.append("(.*?)")
        patterns.append((sum(len(t) for k, t in parts if k == "t"), re.compile("^" + "".join(rx) + "$", re.S), names, val))
    patterns.sort(key=lambda p: -p[0])  # most literal text first
    return table, [p[1:] for p in patterns]


def _split_fields(text: str) -> list[tuple[str, str]]:
    """[("t", literal) | ("f", "{expr...}")]; `{{` / `}}` are literal braces, nested braces stay inside one field."""
    out, buf, i, n = [], [], 0, len(text)
    while i < n:
        two = text[i:i + 2]
        if two in ("{{", "}}"):
            buf.append(text[i]); i += 2
        elif text[i] == "{":
            depth, j = 1, i + 1
            while j < n and depth:
                depth += (text[j] == "{") - (text[j] == "}")
                j += 1
            if buf:
                out.append(("t", "".join(buf))); buf = []
            out.append(("f", text[i:j])); i = j
        else:
            buf.append(text[i]); i += 1
    if buf:
        out.append(("t", "".join(buf)))
    return out


@functools.lru_cache(maxsize=8192)
def _to_pt(en: str) -> str:
    table, patterns = _pt_table()
    hit = table.get(en)
    if hit:
        return hit
    for rx, names, val in patterns:
        m = rx.match(en)
        if m:
            got = dict(zip(names, m.groups()))
            # the rendered text is already final: literal braces of the f-string are single here
            return "".join(text if kind == "t" else got.get(text, text) for kind, text in _split_fields(val))
    if os.environ.get("REA_VIDEO_I18N_MISS") and en.strip() and any(c.isalpha() for c in en):
        with open(os.environ["REA_VIDEO_I18N_MISS"], "a", encoding="utf-8") as fh:
            fh.write(json.dumps(en, ensure_ascii=False) + "\n")
    return en


# ---------------------------------------------------------------- zh -> pt (values an image reader answered with the Chinese option words)
_PT_ZH_FILE = Path(__file__).with_name("locale") / "pt_from_zh.json"
_CJK = re.compile(r"[\u3400-\u9fff]")
_ZH_PUNCT = {"；": "; ", "，": ", ", "、": ", ", "（": " (", "）": ")", "：": ": ", "。": ". "}


@functools.lru_cache(maxsize=1)
def _pt_zh() -> tuple[dict, "re.Pattern | None"]:
    try:
        table = json.loads(_PT_ZH_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}, None
    keys = sorted(table, key=len, reverse=True)  # longest first: "略俯拍" before "俯拍"
    return table, (re.compile("|".join(re.escape(k) for k in keys)) if keys else None)


def has_cjk(text: str) -> bool:
    return bool(_CJK.search(text or ""))


def pt_zh(text: str) -> str:
    """Chinese text (an enum word or a short phrase an image reader answered with) -> pt-BR through locale/pt_from_zh.json.
    Unknown ideograms are left as they are (scripts/check_i18n_pt.py --breakdown reports them)."""
    if not text or not _CJK.search(text):
        return text
    table, rx = _pt_zh()
    if text in table:
        return table[text]
    out = rx.sub(lambda m: table[m[0]], text) if rx else text
    for k, v in _ZH_PUNCT.items():
        out = out.replace(k, v)
    return re.sub(r" {2,}", " ", out).replace(" )", ")").replace("( ", "(").strip()


def pt_zh_text(text: str) -> str:
    """pt only: Chinese option words -> pt-BR, English left alone (for files that carry prompts for generation models)."""
    return pt_zh(text) if _lang.get() == "pt" and isinstance(text, str) else text


def ptify(text):
    """pt only: a final pass over a text that reaches the reader, translating Chinese option words (pt_from_zh.json)
    and the English cinema vocabulary an image reader may have answered with. Any other language: unchanged."""
    if _lang.get() != "pt" or not isinstance(text, str) or not text:
        return text
    if _CJK.search(text):
        text = pt_zh(text)
    from .aspects.vocab import pt_words

    return pt_words(text)


def ptify_html(doc: str) -> str:
    """ptify() on the text between tags only (never on attributes, scripts or styles)."""
    if _lang.get() != "pt":
        return doc
    return re.sub(r">([^<>]+)<", lambda m: ">" + ptify(m[1]) + "<", doc)


def ptify_tree(obj):
    """ptify() every string inside obj, in place (dicts and lists); returns obj."""
    if _lang.get() != "pt":
        return obj
    if isinstance(obj, dict):
        for k, v in obj.items():
            obj[k] = ptify(v) if isinstance(v, str) else ptify_tree(v)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            obj[i] = ptify(v) if isinstance(v, str) else ptify_tree(v)
    return obj


def ptify_display(b: dict) -> dict:
    """pt only: the parts of a breakdown that are shown to the reader (not the model answers kept for re-reading, not
    the prompts for generation models). Safe to repeat."""
    if _lang.get() != "pt":
        return b
    for key in ("summary", "aspects", "shooting_plan"):
        if b.get(key):
            ptify_tree(b[key])
    for r in b.get("shots", []):
        for v in (r.get("aspects") or {}).values():
            if isinstance(v, dict) and v.get("result"):
                ptify_tree(v["result"])
        shoot = (r.get("replication") or {}).get("shoot")
        if shoot:
            ptify_tree(shoot)
    return b


def to_pt(en: str) -> str:
    """English text -> pt-BR through locale/pt.json (the English text itself when there is no entry)."""
    return _to_pt(en)


def tr_ui(en: str) -> str:
    """English CLI text in the current CLI language (pt-BR when that is selected)."""
    return _to_pt(en) if _ui_lang.get() == "pt" else en


def lang_arg(value: str) -> str:
    """argparse `type=` for --lang: accepts pt-BR / pt_BR / en-US ... and returns the supported code."""
    norm = _norm_lang(value)
    return norm if norm in LANGS else value


def _norm_lang(lang: str | None) -> str | None:
    if not lang:
        return None
    low = lang.strip().lower().replace("_", "-")
    if low in LANGS:
        return low
    prefix = re.split(r"[-_.]", low, maxsplit=1)[0]
    return prefix if prefix in LANGS else low


def set_lang(lang: str | None) -> str:
    norm = _norm_lang(lang) or DEFAULT_LANG
    if norm not in LANGS:
        raise ValueError(f"unsupported report language {lang!r} (choose from {', '.join(LANGS)})")
    _lang.set(norm)
    return norm


def lang() -> str:
    """Language family of the report text: "zh" or "en" (pt-BR reads as "en" so every `lang() == "en"` branch,
    including the English prompts sent to models, keeps working)."""
    cur = _lang.get()
    return "en" if cur == "pt" else cur


def real_lang() -> str:
    """The actual report language code: "pt", "zh" or "en"."""
    return _lang.get()


def html_lang() -> str:
    return {"pt": "pt-BR"}.get(_lang.get(), _lang.get())


@contextlib.contextmanager
def using(lang: str | None) -> Iterator[None]:
    """Render a block in another language (a prompt for a model that wants English inside a Chinese report)."""
    tok = _lang.set(_norm_lang(lang) or _lang.get())
    try:
        yield
    finally:
        _lang.reset(tok)


def T(zh: str, en: str | None = None, **kw) -> str:
    """Text for the current language; `en` missing falls back to zh. kwargs are applied with str.format."""
    cur = _lang.get()
    s = en if (en is not None and cur in ("en", "pt")) else zh
    if s is en and cur == "pt":
        s = _to_pt(s)
    return s.format(**kw) if kw else s


def set_ui_lang(lang: str | None) -> str:
    """Language of CLI help and diagnostics. Separate from the report language, so it never changes what is written."""
    norm = _norm_lang(lang)
    chosen = norm if norm in LANGS else DEFAULT_LANG
    _ui_lang.set(chosen)
    return chosen


def ui_lang() -> str:
    """CLI language family: "zh" or "en" (pt-BR reads as "en"; see real_ui_lang)."""
    cur = _ui_lang.get()
    return "en" if cur == "pt" else cur


def real_ui_lang() -> str:
    return _ui_lang.get()


def U(zh: str, en: str, **kw) -> str:
    """CLI help / diagnostic text for the current CLI language."""
    cur = _ui_lang.get()
    s = en if cur in ("en", "pt") else zh
    if cur == "pt":
        s = _to_pt(s)
    return s.format(**kw) if kw else s


def model_name(name: str | None) -> str | None:
    if not name or _lang.get() == "zh":
        return name
    return re.sub(r"\s*（([^）]*)）", lambda m: "" if re.search(r"[\u3400-\u9fff]", m[1]) else f" ({m[1]})", name)


def sep() -> str:
    """List separator: 、 in Chinese, ", " in English."""
    return "、" if _lang.get() == "zh" else ", "


def join(items) -> str:
    return sep().join(str(x) for x in items)


def shot_ids(ids) -> str:
    """Shot numbers as a short list: runs of three or more become a range, "#5、#8–#24"."""
    ids = sorted({int(i) for i in ids or []})
    if not ids:
        return "—"
    runs, out = [[ids[0], ids[0]]], []
    for i in ids[1:]:
        if i == runs[-1][1] + 1:
            runs[-1][1] = i
        else:
            runs.append([i, i])
    for a, z in runs:
        out += [f"#{a}–#{z}"] if z - a >= 2 else [f"#{i}" for i in range(a, z + 1)]
    return join(out)


def semi() -> str:
    """Clause separator: ； in Chinese, "; " in English."""
    return "；" if _lang.get() == "zh" else "; "


class LangDict(Mapping):
    """code -> display text, resolved per language. Keys and iteration follow the zh table."""

    def __init__(self, zh: dict, en: dict | None = None):
        self._zh = dict(zh)
        self._en = dict(en or {})

    def __getitem__(self, key):
        cur = _lang.get()
        if cur in ("en", "pt") and key in self._en:
            return _to_pt(self._en[key]) if cur == "pt" else self._en[key]
        return self._zh[key]

    def __iter__(self) -> Iterator:
        return iter(self._zh)

    def __len__(self) -> int:
        return len(self._zh)

    def __contains__(self, key) -> bool:
        return key in self._zh

    def __repr__(self) -> str:
        return f"LangDict({dict(self.items())!r})"
