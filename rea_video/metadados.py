"""videoforense metadados: tudo o que o arquivo de vídeo guarda sobre si mesmo, como JSON.

Fonte principal: `ffprobe -show_format -show_streams -show_chapters`. Os sinais de privacidade, edição e IA são
INDÍCIOS, nunca prova: plataformas, mensageiros e exportadores também reescrevem e apagam metadados.
Módulo novo do fork (irmão do `pixelforense meta`, que faz o mesmo para imagens)."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .i18n import T

ARQUIVO = "metadados.json"
# caixa `uuid` do C2PA em MP4/MOV (ISO/IEC 19566-5): d8fec3d6-1b0e-483c-9297-5828877ec481
UUID_C2PA = bytes.fromhex("d8fec3d61b0e483c92975828877ec481")
EDITORES = (r"lavf|lavc|ffmpeg", r"handbrake", r"premiere|adobe media encoder", r"capcut|jianying|剪映", r"davinci|resolve",
            r"final ?cut", r"imovie", r"shotcut", r"kdenlive", r"vegas", r"camtasia", r"filmora", r"inshot", r"vn video",
            r"movavi", r"openshot", r"avidemux", r"mkvtoolnix|libmatroska", r"l-smash", r"gpac|mp4box", r"xvid|libx26[45]", r"avc coding")
# chaves (sem prefixo, minúsculas) que carregam o aparelho / software / localização, em ordem de preferência
CH_FABRICANTE = ("com.apple.quicktime.make", "com.android.manufacturer", "make", "manufacturer", "com.sony.make")
CH_MODELO = ("com.apple.quicktime.model", "com.android.model", "model", "com.sony.model")
CH_SOFTWARE = ("com.apple.quicktime.software", "software", "com.android.version", "encoding_tool", "writing_application")
CH_GPS = ("com.apple.quicktime.location.iso6709", "location", "location-eng", "©xyz", "xyz", "gps")
CH_DATA = ("creation_time", "com.apple.quicktime.creationdate", "date", "date-eng", "encoded_date", "tagged_date")
CH_TEXTO = {"titulo": ("title",), "comentario": ("comment",), "descricao": ("description", "synopsis", "com.apple.quicktime.description"),
            "copyright": ("copyright",), "artista": ("artist", "author", "com.apple.quicktime.author", "album_artist", "composer")}

def aviso() -> str:
    return T("隐私、剪辑和 AI 信号只是线索，不是证明：平台、即时通讯和导出工具也会改写或清除元数据。",
             "Privacy, editing and AI signals are CLUES, never proof: platforms, messengers and exporters also rewrite and strip metadata.")


# ------------------------------------------------------------------ utilitários
def _num(v: Any) -> float | None:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _int(v: Any) -> int | None:
    n = _num(v)
    return int(n) if n is not None else None


def _razao(v: Any) -> float | None:
    """'30000/1001' -> 29.97; '0/0' -> None."""
    s = str(v or "")
    if "/" in s:
        a, _, b = s.partition("/")
        na, nb = _num(a), _num(b)
        return na / nb if na is not None and nb else None
    return _num(s) or None


def _hashes(p: Path) -> tuple[str, str]:
    s, m = hashlib.sha256(), hashlib.md5()  # noqa: S324 - md5 só como impressão digital, não segurança
    with p.open("rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            s.update(bloco)
            m.update(bloco)
    return s.hexdigest(), m.hexdigest()


def _min(tags: dict | None) -> dict[str, str]:
    return {str(k).lower(): str(v) for k, v in (tags or {}).items()}


def _primeiro(chaves: tuple[str, ...], *fontes: dict[str, str]) -> str:
    for k in chaves:
        for f in fontes:
            if f.get(k):
                return f[k].strip()
    return ""


def _grau(txt: str, digitos_grau: int) -> float | None:
    """'+1101.08' em DDMM.MM / '+110105' em DDMMSS / '+11.018' em DD.DDD (pelo nº de dígitos da parte inteira)."""
    sinal = -1 if txt.startswith("-") else 1
    t = txt.lstrip("+-")
    inteiro = t.split(".")[0]
    n = len(inteiro)
    try:
        if n <= digitos_grau:
            return sinal * float(t)
        if n == digitos_grau + 2:
            return sinal * (float(t[:digitos_grau]) + float(t[digitos_grau:]) / 60)
        if n == digitos_grau + 4:
            return sinal * (float(t[:digitos_grau]) + float(t[digitos_grau:digitos_grau + 2]) / 60 + float(t[digitos_grau + 2:]) / 3600)
    except ValueError:
        return None
    return None


def parse_iso6709(txt: str) -> dict[str, Any] | None:
    """'+11.0180-063.9442+115.000/' (ISO 6709) -> latitude, longitude e altitude em decimal."""
    m = re.match(r"\s*([+-]\d+(?:\.\d+)?)([+-]\d+(?:\.\d+)?)([+-]\d+(?:\.\d+)?)?(?:CRS\S*)?/?\s*$", txt or "")
    if not m:
        return None
    lat, lon = _grau(m[1], 2), _grau(m[2], 3)
    if lat is None or lon is None or abs(lat) > 90 or abs(lon) > 180:
        return None
    r: dict[str, Any] = {"latitude": round(lat, 6), "longitude": round(lon, 6), "bruto": txt.strip()}
    if m[3] is not None:
        r["altitude_m"] = _num(m[3])
    return r


def _data(txt: str) -> datetime | None:
    t = (txt or "").strip().replace("Z", "+00:00")
    for fmt in (None, "%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M:%S"):
        try:
            d = datetime.fromisoformat(t) if fmt is None else datetime.strptime(t, fmt)
        except ValueError:
            continue
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    return None


# ------------------------------------------------------------------ ffprobe
def _ffprobe(p: Path) -> dict:
    cmd = ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", "-show_chapters", str(p)]
    try:
        return json.loads(subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=120).stdout or "{}")
    except FileNotFoundError as exc:
        raise SystemExit(T("videoforense: 找不到 ffprobe（请安装 ffmpeg）", "videoforense: ffprobe not found (install ffmpeg)")) from exc
    except (subprocess.SubprocessError, ValueError) as exc:
        raise SystemExit(T("videoforense: ffprobe 读不了 {f}", "videoforense: ffprobe could not read {f}", f=p.name)) from exc


def _bits_pix_fmt(pix: str) -> int | None:
    if not pix:
        return None
    m = re.search(r"(\d+)(?:le|be)$", pix)
    if m and int(m[1]) in (9, 10, 12, 14, 16):
        return int(m[1])
    return 8


def _rotacao(s: dict) -> int:
    tags = _min(s.get("tags"))
    if "rotate" in tags and _num(tags["rotate"]) is not None:
        return int(_num(tags["rotate"])) % 360
    for sd in s.get("side_data_list") or []:
        if "rotation" in sd and _num(sd["rotation"]) is not None:
            return int(round(-_num(sd["rotation"]))) % 360  # ffprobe mostra o ângulo da matriz (sentido contrário)
    return 0


def _hdr(s: dict) -> dict[str, Any]:
    transf = s.get("color_transfer") or ""
    prim = s.get("color_primaries") or ""
    lados = {sd.get("side_data_type", ""): sd for sd in s.get("side_data_list") or []}
    dolby = next((v for k, v in lados.items() if "dovi" in k.lower() or "dolby" in k.lower()), None)
    tipo = None
    if transf == "smpte2084":
        tipo = "HDR10 (PQ)" if prim == "bt2020" else "PQ"
    elif transf == "arib-std-b67":
        tipo = "HLG"
    if dolby:
        tipo = "Dolby Vision" + (f" + {tipo}" if tipo else "")
    r: dict[str, Any] = {"e_hdr": bool(tipo), "tipo": tipo}
    md = next((v for k, v in lados.items() if "mastering" in k.lower()), None)
    if md:
        r["mastering_display"] = {k: v for k, v in md.items() if k != "side_data_type"}
    cll = next((v for k, v in lados.items() if "content light" in k.lower()), None)
    if cll:
        r["content_light"] = {"max_content": cll.get("max_content"), "max_average": cll.get("max_average")}
    if dolby:
        r["dolby_vision"] = {k: v for k, v in dolby.items() if k != "side_data_type"}
    return r


def _video(s: dict, duracao: float | None) -> dict[str, Any]:
    r_fps, avg_fps = _razao(s.get("r_frame_rate")), _razao(s.get("avg_frame_rate"))
    vfr = bool(r_fps and avg_fps and abs(r_fps - avg_fps) / r_fps > 0.02)
    nb = _int(s.get("nb_frames"))
    dur = _num(s.get("duration")) or duracao
    n_est = nb is None and bool(dur and (avg_fps or r_fps))
    pix = s.get("pix_fmt") or ""
    bits = _int(s.get("bits_per_raw_sample")) or _bits_pix_fmt(pix)
    w, h = _int(s.get("width")), _int(s.get("height"))
    rot = _rotacao(s)
    tags = _min(s.get("tags"))
    return {
        "indice": s.get("index"), "codec": s.get("codec_name"), "codec_longo": s.get("codec_long_name"), "perfil": s.get("profile"),
        "nivel": s.get("level"), "pix_fmt": pix or None, "bits_por_canal": bits,
        "largura": w, "altura": h, "sar": s.get("sample_aspect_ratio"), "dar": s.get("display_aspect_ratio"),
        "rotacao_graus": rot, "tamanho_exibido": f"{h}x{w}" if rot in (90, 270) and w and h else (f"{w}x{h}" if w and h else None),
        "fps_real": r_fps and round(r_fps, 3), "fps_medio": avg_fps and round(avg_fps, 3),
        "fps_variavel_provavel": vfr, "duracao_s": dur and round(dur, 3),
        "taxa_bits": _int(s.get("bit_rate")),
        "quadros": nb if nb is not None else (round(dur * (avg_fps or r_fps)) if n_est else None),
        "quadros_estimado": n_est or None,
        "cor": {"espaco": s.get("color_space"), "primarias": s.get("color_primaries"), "transferencia": s.get("color_transfer"),
                "faixa": s.get("color_range"), "chroma": s.get("chroma_location")},
        "hdr": _hdr(s), "entrelacado": (s.get("field_order") not in (None, "progressive", "unknown")) or None,
        "marca_codec": s.get("codec_tag_string"),
        "tags": {k: v for k, v in tags.items()},
    }


def _audio(s: dict) -> dict[str, Any]:
    tags = _min(s.get("tags"))
    return {
        "indice": s.get("index"), "codec": s.get("codec_name"), "perfil": s.get("profile"), "taxa_amostragem_hz": _int(s.get("sample_rate")),
        "canais": s.get("channels"), "layout": s.get("channel_layout"), "taxa_bits": _int(s.get("bit_rate")),
        "bits_por_amostra": _int(s.get("bits_per_raw_sample")) or _int(s.get("bits_per_sample")) or None,
        "duracao_s": _num(s.get("duration")), "idioma": tags.get("language") if tags.get("language") not in (None, "und") else None, "tags": tags,
    }


def _outra(s: dict) -> dict[str, Any]:
    tags = _min(s.get("tags"))
    return {"indice": s.get("index"), "tipo": s.get("codec_type"), "codec": s.get("codec_name"), "marca_codec": s.get("codec_tag_string"),
            "idioma": tags.get("language") if tags.get("language") not in (None, "und") else None, "tags": tags}


def _timecode(streams: list[dict], fmt_tags: dict[str, str]) -> str | None:
    for s in streams:
        tc = _min(s.get("tags")).get("timecode")
        if tc:
            return tc
    return fmt_tags.get("timecode")


# ------------------------------------------------------------------ caixas do MP4 / C2PA
def caixas_topo(p: Path, limite: int = 200) -> list[dict[str, Any]]:
    """Varredura simples das caixas de topo de um MP4/MOV (sem ler o mdat). Vazio se não for ISO BMFF."""
    out: list[dict[str, Any]] = []
    try:
        tam = p.stat().st_size
        with p.open("rb") as f:
            pos = 0
            while pos + 8 <= tam and len(out) < limite:
                f.seek(pos)
                h = f.read(24)
                size, kind, cab = int.from_bytes(h[:4], "big"), h[4:8], 8
                if not re.fullmatch(rb"[a-zA-Z0-9 \xa9]{4}", kind):
                    break
                if size == 1 and len(h) >= 16:
                    size, cab = int.from_bytes(h[8:16], "big"), 16
                elif size == 0:
                    size = tam - pos
                if size < cab:
                    break
                item: dict[str, Any] = {"tipo": kind.decode("latin-1"), "tamanho": size}
                if kind == b"uuid" and len(h) >= cab + 16:
                    item["uuid"] = h[cab:cab + 16].hex()
                    item["c2pa"] = h[cab:cab + 16] == UUID_C2PA
                out.append(item)
                pos += size
    except OSError:
        return []
    return out if out and out[0]["tipo"] in ("ftyp", "moov", "mdat", "free", "wide", "styp") else []


def ler_c2pa(p: Path, caixas: list[dict]) -> dict[str, Any]:
    """C2PA com c2pa-python (extra `c2pa`); sem a biblioteca, diz 'não verificado'. Só indício."""
    caixa = any(c.get("c2pa") or c["tipo"] in ("c2pa", "jumb") for c in caixas)
    base: dict[str, Any] = {"caixa_c2pa_no_mp4": caixa}
    try:
        import c2pa  # type: ignore[import-not-found]
    except ImportError:
        return {**base, "status": "não verificado", "motivo": "c2pa-python ausente (pip install 'videoforense[c2pa]')"}
    try:
        with c2pa.Reader(str(p)) as leitor:
            loja = json.loads(leitor.json())
            estado = getattr(leitor, "get_validation_state", lambda: None)()
    except Exception as exc:  # noqa: BLE001 - a biblioteca lança tipos próprios
        msg = str(exc)
        if re.search(r"manifestnotfound|no manifest|jumbfnotfound|not found|no jumbf", msg, re.I):
            return {**base, "status": "ausente", "motivo": "nenhum manifesto C2PA no arquivo"}
        return {**base, "status": "não verificado", "motivo": f"erro ao ler C2PA: {msg[:160]}"}
    ativo = (loja.get("manifests") or {}).get(loja.get("active_manifest")) or {}
    acoes: list[str] = []
    fonte_digital: list[str] = []
    for a in ativo.get("assertions", []):
        if str(a.get("label", "")).startswith("c2pa.actions"):
            for ac in (a.get("data") or {}).get("actions", []):
                acoes.append(str(ac.get("action")))
                if ac.get("digitalSourceType"):
                    fonte_digital.append(str(ac["digitalSourceType"]).rsplit("/", 1)[-1])
    return {**base, "status": "presente", "estado_validacao": str(estado) if estado else None,
            "gerador_da_declaracao": ativo.get("claim_generator") or ativo.get("claim_generator_info"),
            "emissor_assinatura": (ativo.get("signature_info") or {}).get("issuer"), "acoes": acoes[:20],
            "tipo_fonte_digital": sorted(set(fonte_digital))}


# ------------------------------------------------------------------ normalização + sinais
def _normalizar(fmt_tags: dict[str, str], streams: list[dict]) -> dict[str, Any]:
    st = [_min(s.get("tags")) for s in streams]
    fontes = (fmt_tags, *st)
    r: dict[str, Any] = {
        "data_criacao": _primeiro(CH_DATA, *fontes) or None,
        "encoder": _primeiro(("encoder", "writing_library"), fmt_tags) or _primeiro(("encoder",), *st) or None,
        "fabricante": _primeiro(CH_FABRICANTE, *fontes) or None,
        "modelo": _primeiro(CH_MODELO, *fontes) or None,
        "software": _primeiro(CH_SOFTWARE, *fontes) or None,
    }
    gps = None
    for k in CH_GPS:
        for f in fontes:
            if f.get(k):
                gps = parse_iso6709(f[k])
                if gps:
                    break
        if gps:
            break
    r["gps"] = gps
    for nome, chaves in CH_TEXTO.items():
        r[nome] = _primeiro(chaves, *fontes) or None
    return r


def _sinais(m: dict[str, Any], prov: dict | None) -> dict[str, Any]:
    n = m["conteiner"]["normalizado"]
    fmt_tags = m["conteiner"]["tags"]
    vids, auds = m["video"], m["audio"]
    caixas = m.get("caixas_topo") or []
    prov = prov or {}
    hints = prov.get("hints") or {}

    priv: list[str] = []
    if n["gps"]:
        priv.append(T("记录了 GPS 位置（{lat}, {lon}）：可能暴露拍摄地点（住所、工作地、日常路线）。发布前请移除。",
                      "GPS location recorded ({lat}, {lon}): it can reveal where the video was filmed (home, work, routine). Remove it before publishing.",
                      lat=n["gps"]["latitude"], lon=n["gps"]["longitude"]))
    if n["fabricante"] or n["modelo"]:
        priv.append(T("能识别设备：{a}。", "Identifies the device: {a}.", a=" ".join(x for x in (n["fabricante"], n["modelo"]) if x)))
    nomes = [k for k in ("artista", "titulo", "comentario", "descricao", "copyright") if n.get(k)]
    if nomes:
        priv.append(T("已填写的文字字段可能含姓名或个人信息：{c}。",
                      "Text fields filled in that may hold names or personal data: {c}.", c=", ".join(nomes)))

    edit: list[str] = []
    handlers = {v["tags"].get("handler_name", "") for v in vids} | {a["tags"].get("handler_name", "") for a in auds}
    enc_all = " ".join(filter(None, [n["encoder"], n["software"], *[v["tags"].get("encoder", "") for v in vids], *sorted(handlers)]))
    for padrao in EDITORES:
        mm = re.search(padrao, enc_all, re.I)
        if mm:
            edit.append(T("记录了剪辑/导出软件：'{v}'（匹配 {p}）。", "Editing/export software recorded: '{v}' (matches {p}).",
                          v=n["encoder"] or n["software"] or enc_all.strip()[:60], p=mm[0]))
            break
    for e in hints.get("editor", []) + hints.get("renderer", []) + hints.get("screen", []) + hints.get("platform", []):
        edit.append(T("元数据里有 {e} 的签名。", "Signature of {e} in the metadata.", e=e))
    if any(h in ("VideoHandler", "SoundHandler") for h in handlers) and not (n["fabricante"] or n["modelo"]):
        edit.append(T("handler_name 是通用值（VideoHandler/SoundHandler）且没有设备信息：典型的 ffmpeg 重封装文件，很可能重新编码过。",
                      "Generic handler_name (VideoHandler/SoundHandler) and no device: typical of a file remuxed by ffmpeg, likely re-encoded."))
    if sum(c["tipo"] == "moof" for c in caixas) > 1:
        edit.append(T("MP4 分片（moof 盒）：典型的流媒体/DASH 封装，或分段写入的录制设备。",
                      "Fragmented MP4 (moof boxes): typical of streaming/DASH packaging or a recorder writing in segments."))
    if not n["data_criacao"]:
        edit.append(T("没有创建日期：重新导出或经过平台的文件常见。",
                      "No creation date: common in re-exported files or files that went through a platform."))
    else:
        d0 = _data(n["data_criacao"])
        if d0 and d0 > datetime.now(timezone.utc):
            edit.append(T("创建日期在未来（{d}）。", "Creation date in the future ({d}).", d=n["data_criacao"]))
        if d0 and d0.year <= 1970:
            edit.append(T("创建日期为零（{d}）：设备时钟或导出工具没写日期。", "Zeroed creation date ({d}): device clock or exporter without a date.", d=n["data_criacao"]))
        for nome, tg in [("vídeo", v["tags"]) for v in vids] + [("áudio", a["tags"]) for a in auds]:
            d1 = _data(tg.get("creation_time", ""))
            if d0 and d1 and abs((d1 - d0).total_seconds()) > 86400:
                edit.append(T("容器创建日期（{a}）与{n}轨（{b}）相差超过 1 天。",
                              "Container creation date ({a}) differs from the {n} track ({b}) by more than 1 day.", a=n["data_criacao"], n=nome, b=tg["creation_time"]))
                break
    if any(v["fps_variavel_provavel"] for v in vids):
        edit.append(T("疑似可变帧率（真实 fps ≠ 平均 fps）：录屏和手机视频常见。",
                      "Likely variable frame rate (real fps ≠ average fps): common in screen recordings and phone video."))

    ia: list[str] = []
    ger = hints.get("generator", [])
    if ger:
        ia.append(T("元数据里有生成工具标记：{g}。", "Generator mark in the metadata: {g}.", g=", ".join(ger)))
    if hints.get("generator_weak"):
        ia.append(T("文件内可读字符串出现生成工具名（弱）：{g}。", "Readable generator name inside the file (weak): {g}.", g=", ".join(hints["generator_weak"])))
    if prov.get("aigc"):
        a = prov["aigc"]
        ia.append(T("AIGC 标识（Label={l}，{m}）。", "AIGC label (Label={l}, {m}).", l=a.get("label"), m=a.get("meaning")))
    c2 = m["ia"]["c2pa"]
    if c2.get("status") == "presente":
        ia.append(T("存在 C2PA 内容凭证（签发方：{e}）；声明只说明谁签名，不证明内容真实。",
                    "C2PA content credentials present (issuer: {e}); the claim says who signed, not that the content is true.", e=c2.get("emissor_assinatura") or "?"))
    elif c2.get("caixa_c2pa_no_mp4") and c2.get("status") != "ausente":
        ia.append(T("MP4 里检测到 C2PA 盒，但未验证。", "C2PA box detected in the MP4, but not verified."))
    if not (n["fabricante"] or n["modelo"]) and not n["data_criacao"] and not ger:
        ia.append(T("没有设备也没有日期：缺少相机元数据不能证明是 AI 生成（平台会清除）。",
                    "No device and no date: missing camera metadata does not prove AI generation (platforms strip it)."))
    return {"aviso": aviso(), "privacidade": priv, "edicao": edit, "ia": ia, "gps_presente": bool(n["gps"])}


# ------------------------------------------------------------------ principal
def extrair(caminho: str | Path, *, exiftool: bool = False) -> dict[str, Any]:
    p = Path(caminho)
    if not p.is_file():
        raise SystemExit(T("videoforense: 找不到文件：{f}", "videoforense: file not found: {f}", f=p))
    raw = _ffprobe(p)
    fmt = raw.get("format") or {}
    streams = raw.get("streams") or []
    ftags = _min(fmt.get("tags"))
    sha, md5 = _hashes(p)
    dur = _num(fmt.get("duration"))
    vids = [_video(s, dur) for s in streams if s.get("codec_type") == "video" and not (s.get("disposition") or {}).get("attached_pic")]
    auds = [_audio(s) for s in streams if s.get("codec_type") == "audio"]
    outras = [_outra(s) for s in streams if s.get("codec_type") not in ("video", "audio") or (s.get("disposition") or {}).get("attached_pic")]
    caixas = caixas_topo(p)
    m: dict[str, Any] = {
        "arquivo": {"nome": p.name, "tamanho_bytes": p.stat().st_size, "sha256": sha, "md5": md5},
        "conteiner": {
            "formato": fmt.get("format_name"), "formato_longo": fmt.get("format_long_name"), "duracao_s": dur and round(dur, 3),
            "taxa_bits": _int(fmt.get("bit_rate")), "n_faixas": len(streams),
            "marca_principal": ftags.get("major_brand"), "versao_menor": ftags.get("minor_version"),
            "marcas_compativeis": [ftags["compatible_brands"][i:i + 4] for i in range(0, len(ftags.get("compatible_brands", "")), 4)] or None,
            "tags": ftags, "normalizado": _normalizar(ftags, streams),
        },
        "video": vids, "audio": auds, "outras_faixas": outras,
        "timecode_inicial": _timecode(streams, ftags),
        "capitulos": [{"inicio_s": _num(c.get("start_time")), "fim_s": _num(c.get("end_time")), "titulo": _min(c.get("tags")).get("title")}
                      for c in raw.get("chapters") or []],
        "caixas_topo": caixas,
    }
    prov = None
    try:  # reaproveita as assinaturas de gerador / editor / plataforma do probe (e a varredura de strings do contêiner)
        from .media import video_info
        from .probe import provenance

        prov = provenance(video_info(p))
    except Exception:  # noqa: BLE001 - sem faixa de vídeo ou erro do probe: os demais sinais continuam
        prov = None
    m["ia"] = {"c2pa": ler_c2pa(p, caixas), "assinaturas": (prov or {}).get("hints") or {}, "rotulo_aigc": (prov or {}).get("aigc")}
    m["sinais"] = _sinais(m, prov)
    if exiftool:
        m["exiftool"] = _exiftool(p)
    return m


def _exiftool(p: Path) -> dict[str, Any]:
    exe = shutil.which("exiftool")
    if not exe:
        return {"disponivel": False, "motivo": "exiftool não encontrado no PATH"}
    try:
        out = subprocess.run([exe, "-j", "-G", "-n", str(p)], capture_output=True, text=True, timeout=120, check=True)
        dados = json.loads(out.stdout)
        return {"disponivel": True, "campos": dados[0] if dados else {}}
    except (subprocess.SubprocessError, ValueError) as exc:
        return {"disponivel": True, "erro": str(exc)[:200]}


# ------------------------------------------------------------------ resumo (relatório) e saída humana
def resumo(m: dict[str, Any]) -> dict[str, Any]:
    """Os poucos campos que vão para o relatório / summary / VIDEO.md (e para o breakdown.json)."""
    n = m["conteiner"]["normalizado"]
    v = (m.get("video") or [{}])[0]
    a = (m.get("audio") or [{}])[0] if m.get("audio") else None
    cor = v.get("cor") or {}
    return {
        "aparelho": " ".join(x for x in (n.get("fabricante"), n.get("modelo")) if x) or None,
        "data_criacao": n.get("data_criacao"), "encoder": n.get("encoder") or n.get("software"),
        "gps": bool(n.get("gps")), "rotacao_graus": v.get("rotacao_graus") or 0,
        "cor": "/".join(x for x in (cor.get("primarias"), cor.get("transferencia")) if x) or None,
        "hdr": (v.get("hdr") or {}).get("tipo"), "fps_variavel": bool(v.get("fps_variavel_provavel")),
        "audio": (f"{a.get('codec')} {a.get('canais')}ch {a.get('taxa_amostragem_hz')}Hz" if a else None),
        "c2pa": (m.get("ia") or {}).get("c2pa", {}).get("status"),
        "avisos": sum(len(m["sinais"][k]) for k in ("privacidade", "edicao", "ia")),
    }


def linhas_resumo(r: dict[str, Any]) -> list[str]:
    """Linhas curtas (markdown) para a seção 'Metadados do arquivo'."""
    nao = T("否", "no")
    sim = T("是", "yes")
    L = [T("- 设备：{v}", "- Device: {v}", v=r.get("aparelho") or T("未记录", "not recorded")),
         T("- 创建日期：{v}", "- Creation date: {v}", v=r.get("data_criacao") or T("未记录", "not recorded")),
         T("- 编码器/软件：{v}", "- Encoder/software: {v}", v=r.get("encoder") or T("未记录", "not recorded")),
         T("- GPS：{v}", "- GPS: {v}", v=sim if r.get("gps") else nao),
         T("- 旋转：{v}°", "- Rotation: {v}°", v=r.get("rotacao_graus") or 0),
         T("- 色彩/HDR：{c}；HDR：{h}", "- Colour/HDR: {c}; HDR: {h}", c=r.get("cor") or "-", h=r.get("hdr") or nao),
         T("- 音频：{v}", "- Audio: {v}", v=r.get("audio") or T("没有音频", "no audio"))]
    return L


def resumo_linha(r: dict[str, Any]) -> str:
    """Uma linha só: aparelho, data, encoder, GPS, rotação, cor/HDR, áudio."""
    nao, sim = T("否", "no"), T("是", "yes")
    return "; ".join([
        T("设备 {v}", "device {v}", v=r.get("aparelho") or "-"), T("日期 {v}", "date {v}", v=r.get("data_criacao") or "-"),
        f"encoder {r.get('encoder') or '-'}", f"GPS {sim if r.get('gps') else nao}", T("旋转 {v}°", "rotation {v}°", v=r.get("rotacao_graus") or 0),
        T("色彩 {c}，HDR {h}", "colour {c}, HDR {h}", c=r.get("cor") or "-", h=r.get("hdr") or nao),
        T("音频 {v}", "audio {v}", v=r["audio"]) if r.get("audio") else T("没有音频", "no audio")])


def _fmt_bps(v: Any) -> str:
    return f"{v / 1000:.0f} kb/s" if v else "-"


def linhas_humanas(m: dict[str, Any]) -> list[str]:
    """Tabela curta para o terminal (10 a 15 linhas)."""
    c, n = m["conteiner"], m["conteiner"]["normalizado"]
    v = (m["video"] or [{}])[0]
    a = m["audio"][0] if m["audio"] else None
    s = m["sinais"]
    nao = T("否", "no")
    cor = v.get("cor") or {}
    mb = m["arquivo"]["tamanho_bytes"] / 1e6
    L = [
        (T("文件", "File"), f"{m['arquivo']['nome']} ({mb:.1f} MB) sha256 {m['arquivo']['sha256'][:16]}…"),
        (T("容器", "Container"), f"{c.get('formato')} · {c.get('duracao_s')} s · {_fmt_bps(c.get('taxa_bits'))} · {c.get('n_faixas')} " + T("轨", "track(s)")
         + (f" · {c['marca_principal']}" if c.get("marca_principal") else "")),
        (T("视频", "Video"), f"{v.get('codec')} {v.get('perfil') or ''} {v.get('largura')}x{v.get('altura')} {v.get('pix_fmt') or ''} {v.get('bits_por_canal') or ''} bit".replace("  ", " ")),
        (T("帧", "Frames"), f"{v.get('fps_real')} fps " + (T("（疑似可变）", "(likely variable)") if v.get("fps_variavel_provavel") else T("（恒定）", "(constant)"))
         + f" · {'~' if v.get('quadros_estimado') else ''}{v.get('quadros')} " + T("帧", "frames") + f" · {_fmt_bps(v.get('taxa_bits'))}"),
        *([("Timecode", m["timecode_inicial"])] if m.get("timecode_inicial") else []),
        (T("旋转 / 色彩", "Rotation / colour"), f"{v.get('rotacao_graus', 0)}° · {cor.get('espaco') or '-'}/{cor.get('primarias') or '-'}/{cor.get('transferencia') or '-'} {cor.get('faixa') or ''} · HDR: "
         + ((v.get("hdr") or {}).get("tipo") or nao)),
        (T("音频", "Audio"), (f"{a.get('codec')} {a.get('canais')} ch ({a.get('layout') or '-'}) {a.get('taxa_amostragem_hz')} Hz {_fmt_bps(a.get('taxa_bits'))}"
                               + (f" · {a['idioma']}" if a.get("idioma") else "")) if a else T("没有音轨", "no audio track")),
        (T("设备", "Device"), " ".join(x for x in (n.get("fabricante"), n.get("modelo")) if x) or T("未记录", "not recorded")),
        (T("创建日期", "Creation date"), n.get("data_criacao") or T("未记录", "not recorded")),
        ("Encoder / software", " · ".join(x for x in (n.get("encoder"), n.get("software")) if x) or T("未记录", "not recorded")),
        ("GPS", f"{n['gps']['latitude']}, {n['gps']['longitude']}" + (f" ({n['gps']['altitude_m']} m)" if n["gps"].get("altitude_m") is not None else "") if n["gps"] else nao),
        ("C2PA", (m["ia"]["c2pa"].get("status") or "-") + (f" ({m['ia']['c2pa']['motivo']})" if m["ia"]["c2pa"].get("status") == "não verificado" and m["ia"]["c2pa"].get("motivo") else "")),
        (T("容器标签", "Container tags"), str(len(c["tags"])) + T("（全部在 JSON 里）", " (all in the JSON)")),
    ]
    out = [f"{k:<18} {val}" for k, val in L]
    for nome, chave in ((T("隐私", "Privacy"), "privacidade"), (T("剪辑", "Editing"), "edicao"), ("IA", "ia")):
        for i, msg in enumerate(s[chave][:3]):
            out.append(f"{nome if i == 0 else '':<18} {msg}")
    out.append("")
    out.append(aviso())
    return out


# ------------------------------------------------------------------ ligação com o decompose / rerender
def _origem(b: dict, out: Path) -> Path | None:
    """O vídeo de origem, se ainda estiver no caminho registrado (ou ao lado, nas pastas de análise)."""
    src = b.get("source") or {}
    nome = src.get("filename") or Path(str(src.get("path", ""))).name
    for c in (Path(str(src["path"])) if src.get("path") else None, out / str(src.get("path", "")), out.parent / nome, out.parent.parent / nome):
        if c and c.is_file():
            return c
    return None


def para_pasta(b: dict, out: Path) -> dict | None:
    """Garante `metadados.json` na pasta de saída (lê o que existe; senão gera a partir do vídeo de origem, só ffprobe)
    e devolve o resumo curto, que o `finalize` guarda em breakdown['metadados'] para o relatório, o summary e o VIDEO.md."""
    arq = Path(out) / ARQUIVO
    m = None
    if arq.is_file():
        try:
            m = json.loads(arq.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            m = None
    if m is None:
        v = _origem(b, Path(out))
        if v is None:
            return None
        try:
            m = extrair(v)
        except (SystemExit, Exception):  # noqa: BLE001 - metadado é extra: nunca derruba a análise
            return None
        arq.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return resumo(m)
