"""Per-shot image sheets through pixelforense (the sister tool for single images).

For every shot of a breakdown, the saved key frame goes through `pixelforense meta`, `cores`, `hash` and `ia`; the
results land in <out>/fichas/<shot>.json plus fichas/indice.json. `--ficha-visual` also asks for the detailed visual sheet
(`pixelforense ficha --motor api`) when the api engine is configured. pixelforense is called as a subprocess: it is
found through $PIXELFORENSE_BIN or the PATH.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

from .i18n import T
from .util import LOG, read_json, write_json


class PixelforenseMissing(RuntimeError):
    pass


def find_bin() -> str:
    """$PIXELFORENSE_BIN, else `pixelforense` on the PATH; a clear error when neither exists."""
    env = os.environ.get("PIXELFORENSE_BIN", "").strip()
    if env:
        if Path(env).is_file() and os.access(env, os.X_OK):
            return env
        found = shutil.which(env)
        if found:
            return found
        raise PixelforenseMissing(T(
            "PIXELFORENSE_BIN 指向 {p!r}，文件不存在或不可执行",
            "PIXELFORENSE_BIN points to {p!r}, which does not exist or is not executable", p=env))
    found = shutil.which("pixelforense")
    if found:
        return found
    raise PixelforenseMissing(T(
        "没有找到 pixelforense。安装：pip install git+https://github.com/lrdeoliveira/pixelforense（https://github.com/lrdeoliveira/pixelforense），或把 PIXELFORENSE_BIN 设为可执行文件路径",
        "pixelforense not found. Install it with: pip install git+https://github.com/lrdeoliveira/pixelforense (https://github.com/lrdeoliveira/pixelforense) or set PIXELFORENSE_BIN to the executable path"))


def _run_json(binary: str, *args: str, timeout: int = 180) -> dict:
    """One pixelforense call whose stdout is JSON; failures come back as {"erro": ...} so one shot never stops the batch."""
    try:
        res = subprocess.run([binary, *args], check=False, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"erro": f"{type(exc).__name__}: {exc}"}
    if res.returncode not in (0,):
        return {"erro": (res.stderr or res.stdout or f"exit {res.returncode}").strip()[:300]}
    try:
        data = json.loads(res.stdout)
    except ValueError:
        return {"erro": "saída não é JSON: " + res.stdout.strip()[:200]}
    return data if isinstance(data, dict) else {"valor": data}


def key_frame(shot: dict, out: Path, which: str = "first") -> Path | None:
    """The key frame decompose saved for a shot (assets.first_frame / last_frame; the contact sheet as a last resort)."""
    assets = shot.get("assets") or {}
    order = ("last_frame", "first_frame") if which == "last" else ("first_frame", "last_frame")
    for key in (*order, "sheet"):
        rel = assets.get(key)
        if rel and (out / rel).is_file():
            return out / rel
    return None


def api_configured() -> bool:
    return bool(os.environ.get("PIXELFORENSE_API_URL") and os.environ.get("PIXELFORENSE_MODEL"))


def _digest(meta: dict, cores: dict, hashes: dict, ia: dict) -> dict:
    img = meta.get("imagem") or {}
    palette = [p.get("hex") for p in (cores.get("paleta") or [])[:5] if isinstance(p, dict)]
    return {
        "dimensoes": [img.get("largura"), img.get("altura")],
        "paleta_hex": palette,
        "brilho": cores.get("brilho_medio"),
        "contraste": cores.get("contraste"),
        "temperatura": cores.get("temperatura_cor"),
        "phash": hashes.get("phash"),
        "ia": {"pontuacao": ia.get("pontuacao"), "nivel": ia.get("nivel")} if "pontuacao" in ia else None,
    }


def run(out: Path, *, visual: bool = False, which: str = "first", binary: str | None = None) -> dict:
    """Write fichas/<shot>.json and fichas/indice.json for the breakdown in `out`. Returns the index."""
    binary = binary or find_bin()
    b = read_json(out / "breakdown.json")
    fdir = out / "fichas"
    fdir.mkdir(exist_ok=True)
    skipped_visual = None
    if visual and not api_configured():
        skipped_visual = T(
            "跳过视觉档案：设置 PIXELFORENSE_API_URL 和 PIXELFORENSE_MODEL（服务需要时还有 PIXELFORENSE_API_KEY）才能用 api 引擎",
            "visual sheet skipped: set PIXELFORENSE_API_URL and PIXELFORENSE_MODEL (and PIXELFORENSE_API_KEY if the service needs it) to use the api engine")
        visual = False
    rows = []
    for r in b["shots"]:
        name = r.get("id") or f"shot_{r['index']:03d}"
        frame = key_frame(r, out, which)
        row = {"plano": r["index"], "id": name, "inicio": r["start"], "fim": r["end"], "tempo": f"{r['start']:.2f}-{r['end']:.2f}s",
               "rotulo": (r.get("base") or {}).get("label"), "quadro": str(frame.relative_to(out)) if frame else None}
        if frame is None:
            row["erro"] = T("在 shots/ 里没找到关键帧", "key frame not found under shots/")
            rows.append(row)
            continue
        img = str(frame)
        meta, cores, hashes, ia = (_run_json(binary, "meta", img), _run_json(binary, "cores", img),
                                   _run_json(binary, "hash", img), _run_json(binary, "ia", img))
        ficha = {**row, "meta": meta, "cores": cores, "hash": hashes, "ia": ia}
        if visual:
            vp = fdir / f"{name}.visual.json"
            got = _run_json(binary, "ficha", img, "--motor", "api", "-o", str(vp), timeout=600)
            ficha["ficha_visual"] = got if "erro" in got else str(vp.relative_to(out))
        write_json(fdir / f"{name}.json", ficha)
        row.update(_digest(meta, cores, hashes, ia))
        if visual:
            row["ficha_visual"] = ficha["ficha_visual"] if isinstance(ficha["ficha_visual"], str) else None
        errors = [k for k, v in (("meta", meta), ("cores", cores), ("hash", hashes), ("ia", ia)) if "erro" in v]
        if errors:
            row["erros"] = errors
            LOG.warning("pixelforense failed on %s: %s", name, ", ".join(errors))
        rows.append(row)
    index = {"origem": b["source"]["filename"], "quadro": which, "ferramenta": "pixelforense", "planos": rows}
    if skipped_visual:
        index["aviso"] = skipped_visual
    write_json(fdir / "indice.json", index)
    return index
