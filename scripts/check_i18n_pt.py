#!/usr/bin/env python3
"""Confere rea_video/locale/pt.json contra o código.

Falha (código 1) se: alguma chave não existe mais no código; os placeholders `{...}` da chave e do valor
diferem; algum valor está vazio ou tem ideograma chinês; os trechos entre crases diferem; algum texto em
inglês do código está sem tradução; ou se um f-string traduzido não casa mais com o texto renderizado.
"""
from __future__ import annotations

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


def main() -> int:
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
    print(f"chaves no código: {len(keys)} | na tabela: {len(table)} | erros: {len(errors)}")
    for e in errors[:50]:
        print("  -", e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
