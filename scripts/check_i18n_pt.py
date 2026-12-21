#!/usr/bin/env python3
"""Confere rea_video/locale/pt.json contra o código.

Falha (código 1) se: alguma chave não existe mais no código; os placeholders `{...}` da chave e do valor
diferem; algum valor está vazio ou tem ideograma chinês; os trechos entre crases diferem; algum texto em
inglês do código está sem tradução; ou se um f-string traduzido não casa mais com o texto renderizado.
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import extract_i18n as ex  # noqa: E402
from rea_video import i18n  # noqa: E402


def fields(text: str) -> Counter:
    return Counter(t for kind, t in i18n._split_fields(text) if kind == "f")


CJK = re.compile(r"[\u3400-\u9fff]")
PT_FILES = ("report.md", "report.html", "VIDEO.md")


def check_breakdown(path: str) -> list[str]:
    """Ideogramas chineses no summary e no relatório de um breakdown em pt (arquivo breakdown.json ou a pasta dele)."""
    from rea_video import cli

    target = Path(path)
    bpath = target / "breakdown.json" if target.is_dir() else target
    folder = bpath.parent
    problems: list[str] = []

    def scan(label: str, text: str) -> None:
        for m in CJK.finditer(text):
            ctx = text[max(0, m.start() - 40):m.end() + 20].replace("\n", " ")
            problems.append(f"{label}: ideograma {m.group()!r} em ...{ctx}...")
            break  # um achado por origem basta para apontar o arquivo; rode de novo depois de corrigir

    b = json.loads(bpath.read_text(encoding="utf-8"))
    if b.get("lang") != "pt":
        problems.append(f"{bpath}: lang={b.get('lang')!r}, esperado 'pt' (rode `videoforense rerender --lang pt`)")
    scan("summary (breakdown.json)", json.dumps(b.get("summary"), ensure_ascii=False))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        cli_args = argparse.Namespace(breakdown=str(bpath))
        cli.cmd_summary(cli_args)
    scan("saída de `videoforense summary`", buf.getvalue())
    for name in PT_FILES:
        f = folder / name
        if f.is_file():
            scan(name, f.read_text(encoding="utf-8"))
    for f in sorted((folder / "video").glob("**/*.md")) if (folder / "video").is_dir() else []:
        scan(str(f.relative_to(folder)), f.read_text(encoding="utf-8"))
    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--breakdown", metavar="CAMINHO", help="também confere um breakdown.json (ou a pasta dele): sem ideogramas no summary e no relatório")
    opts = ap.parse_args()
    keys, _ = ex.collect()
    ex.collect_extra(keys)
    table = ex.load_table()
    errors: list[str] = []
    for key, val in table.items():
        if key not in keys:
            errors.append(f"chave inexistente no código: {key[:80]!r}")
        if not isinstance(val, str) or not val.strip():
            errors.append(f"valor vazio: {key[:80]!r}")
            continue
        if fields(key) != fields(val):
            errors.append(f"placeholders diferentes: {key[:80]!r} -> {sorted(fields(key))} x {sorted(fields(val))}")
        if Counter(re.findall(r"`[^`]*`", key)) != Counter(re.findall(r"`[^`]*`", val)):
            errors.append(f"trechos entre crases diferentes: {key[:80]!r}")
        if re.search(r"[\u3400-\u9fff]", val) and not re.search(r"[\u3400-\u9fff]", key):
            errors.append(f"ideograma chinês na tradução: {key[:80]!r}")
        if key != key.lstrip() and not val.startswith(key[:len(key) - len(key.lstrip())]):
            errors.append(f"espaço inicial perdido: {key[:80]!r}")
        if key != key.rstrip() and not val.endswith(key[len(key.rstrip()):]):
            errors.append(f"espaço final perdido: {key[:80]!r}")
    for key in keys:
        if key not in table:
            errors.append(f"sem tradução: {key[:80]!r}")
    # f-strings: o molde precisa casar o texto já renderizado e reaplicar as expressões
    i18n._pt_table.cache_clear(); i18n._to_pt.cache_clear()
    for key, val in table.items():
        if key in ex.FSTRING_KEYS:
            sample = "".join(t if k == "t" else "X" for k, t in i18n._split_fields(key))
            want = "".join(t if k == "t" else "X" for k, t in i18n._split_fields(val))
            got = i18n._to_pt(sample)
            if got != want and table.get(sample) is None:
                errors.append(f"f-string não casa em tempo de execução: {key[:80]!r}")
    if opts.breakdown:
        errors += check_breakdown(opts.breakdown)
    print(f"chaves no código: {len(keys)} | na tabela: {len(table)} | erros: {len(errors)}")
    for e in errors[:50]:
        print("  -", e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
