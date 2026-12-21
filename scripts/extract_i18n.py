#!/usr/bin/env python3
"""Extrai por AST todos os textos em inglês traduzíveis do pacote rea_video.

Fontes: segundo argumento (ou `en=`) de T(...) e U(...), valores do dicionário `en=` de LangDict(...)
e variáveis-tabela em inglês listadas em EXTRA_TABLES (HELP, PREF_KEYS_EN, ...).

Chave = o texto em inglês como ele chega a T/U em tempo de execução. Para f-strings a chave guarda a
fonte da f-string (`{expressão}` no lugar de cada valor); i18n.py casa o texto já renderizado contra
esses moldes e reaplica as expressões capturadas na tradução.

Uso:
  scripts/extract_i18n.py                 resumo (total, dinâmicos, faltantes em rea_video/locale/pt.json)
  scripts/extract_i18n.py --dump FILE     grava {chave: ""} das chaves ainda sem tradução
  scripts/extract_i18n.py --merge FILE    mescla traduções (JSON {chave: tradução}) em pt.json
  scripts/extract_i18n.py --prune         remove de pt.json chaves que não existem mais no código
"""
from __future__ import annotations

import argparse
import ast
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PKG = ROOT / "rea_video"
TABLE = PKG / "locale" / "pt.json"

# variáveis (nome -> aceitar qualquer string literal dentro do valor) que guardam texto em inglês fora de T/U
EXTRA_TABLES = {"HELP", "PREF_KEYS_EN", "SETUP_HINT_EN", "AI_EDITS_EN"}


FSTRING_KEYS: set[str] = set()  # chaves que vêm de f-strings (casadas por molde em tempo de execução)


def render(node: ast.AST) -> str | None:
    """Texto estático de um nó (Constant, f-string, concatenação); None se não for estático."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        out = []
        for part in node.values:
            if isinstance(part, ast.Constant):
                out.append(str(part.value).replace("{", "{{").replace("}", "}}"))
            elif isinstance(part, ast.FormattedValue):
                expr = ast.unparse(part.value)
                conv = f"!{chr(part.conversion)}" if part.conversion != -1 else ""
                spec = ""
                if part.format_spec is not None:
                    spec = ":" + (render(part.format_spec) or "")
                out.append("{" + expr + conv + spec + "}")
            else:
                return None
        text = "".join(out)
        if any(isinstance(p, ast.FormattedValue) for p in node.values):
            FSTRING_KEYS.add(text)
        return text
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        a, b = render(node.left), render(node.right)
        return a + b if a is not None and b is not None else None
    return None


def leaves(node: ast.AST):
    """Folhas de texto de uma expressão en (segue IfExp/BoolOp/Tuple)."""
    if isinstance(node, ast.IfExp):
        yield from leaves(node.body)
        yield from leaves(node.orelse)
    elif isinstance(node, ast.BoolOp):
        for v in node.values:
            yield from leaves(v)
    elif isinstance(node, (ast.Tuple, ast.List)):
        for v in node.elts:
            yield from leaves(v)
    else:
        yield node


def collect() -> tuple[dict[str, list[str]], list[str]]:
    keys: dict[str, list[str]] = {}
    dynamic: list[str] = []

    def add(node: ast.AST, where: str, strict: bool = True) -> None:
        for leaf in leaves(node):
            text = render(leaf)
            if text is None:
                if strict and not (isinstance(leaf, ast.Constant) and not isinstance(leaf.value, str)):
                    dynamic.append(f"{where}: {ast.unparse(leaf)[:90]}")
                continue
            if text.strip():
                keys.setdefault(text, []).append(where)

    for path in sorted(PKG.rglob("*.py")):
        rel = path.relative_to(ROOT)
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            where = f"{rel}:{getattr(node, 'lineno', 0)}"
            if isinstance(node, ast.Call):
                fn = node.func.id if isinstance(node.func, ast.Name) else None
                if fn in ("T", "U"):
                    en = node.args[1] if len(node.args) > 1 else next((k.value for k in node.keywords if k.arg == "en"), None)
                    if en is not None:
                        add(en, where)
                elif fn == "LangDict":
                    en = node.args[1] if len(node.args) > 1 else next((k.value for k in node.keywords if k.arg == "en"), None)
                    if isinstance(en, ast.Dict):
                        for v in en.values:
                            add(v, where)
                    elif en is not None:
                        dynamic.append(f"{where}: LangDict en={ast.unparse(en)[:60]}")
            elif isinstance(node, (ast.Assign, ast.AnnAssign)):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                if any(isinstance(t, ast.Name) and t.id in EXTRA_TABLES for t in targets) and node.value is not None:
                    vals = node.value.values if isinstance(node.value, ast.Dict) else [node.value]
                    for v in vals:
                        if isinstance(v, (ast.Tuple, ast.List)):
                            for e in v.elts:
                                add(e, where, strict=False)
                        else:
                            add(v, where, strict=False)
    return keys, dynamic


def _has_cjk(text: str) -> bool:
    return any("\u3400" <= ch <= "\u9fff" for ch in text)


def _is_english(node: ast.AST) -> bool:
    text = render(node)
    return text is not None and text.isascii() and any(c.isalpha() for c in text)


def collect_extra(keys: dict[str, list[str]]) -> None:
    """Textos em inglês que chegam a T/U por variável: kwargs/chaves `en`/`*_en`, pares (zh, en) e listas `*_en`."""
    for path in sorted(PKG.rglob("*.py")):
        rel = path.relative_to(ROOT)
        tree = ast.parse(path.read_text(encoding="utf-8"))

        def put(node: ast.AST, line: int) -> None:
            for leaf in leaves(node):
                if isinstance(leaf, (ast.List, ast.Tuple)):
                    for e in leaf.elts:
                        put(e, line)
                elif isinstance(leaf, ast.Dict):
                    for e in leaf.values:
                        put(e, line)
                elif _is_english(leaf):
                    keys.setdefault(render(leaf), []).append(f"{rel}:{line}")

        if path.name == "cli_en.py":  # constantes de módulo usadas dentro de HELP
            for node in tree.body:
                if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                    put(node.value, node.lineno)
        for node in ast.walk(tree):
            if isinstance(node, ast.keyword) and node.arg and (node.arg == "en" or node.arg.endswith("_en")):
                put(node.value, node.value.lineno)
            elif isinstance(node, ast.Dict):
                for k, v in zip(node.keys, node.values):
                    if isinstance(k, ast.Constant) and isinstance(k.value, str) and (k.value == "en" or k.value.endswith("_en")):
                        put(v, v.lineno)
            elif isinstance(node, ast.Tuple) and len(node.elts) == 2:
                a, b = node.elts
                za = render(a)
                if za is not None and _has_cjk(za) and _is_english(b):
                    put(b, b.lineno)
            elif isinstance(node, (ast.Assign, ast.AnnAssign)):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                if any(isinstance(t, ast.Name) and (t.id.endswith("_EN") or t.id.endswith("_en")) for t in targets) and node.value is not None:
                    put(node.value, node.lineno)


def load_table() -> dict[str, str]:
    return json.loads(TABLE.read_text(encoding="utf-8")) if TABLE.exists() else {}


def save_table(table: dict[str, str]) -> None:
    TABLE.parent.mkdir(parents=True, exist_ok=True)
    TABLE.write_text(json.dumps(dict(sorted(table.items())), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dump", metavar="FILE")
    ap.add_argument("--merge", metavar="FILE")
    ap.add_argument("--prune", action="store_true")
    ap.add_argument("--dynamic", action="store_true", help="lista os usos dinâmicos que não dá para extrair")
    args = ap.parse_args()
    keys, dynamic = collect()
    collect_extra(keys)
    table = load_table()
    missing = {k: "" for k in keys if k not in table}
    if args.merge:
        new = json.loads(Path(args.merge).read_text(encoding="utf-8"))
        table.update({k: v for k, v in new.items() if v})
        save_table(table)
        print(f"mesclado: {len(new)} entradas; tabela agora com {len(table)}")
        return 0
    if args.prune:
        table = {k: v for k, v in table.items() if k in keys}
        save_table(table)
    if args.dump:
        Path(args.dump).write_text(json.dumps(missing, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"textos em inglês no código: {len(keys)} | traduzidos: {len(keys) - len(missing)} | faltando: {len(missing)} | usos dinâmicos: {len(dynamic)}")
    if args.dynamic:
        print("\n".join(dynamic))
    return 0


if __name__ == "__main__":
    sys.exit(main())
