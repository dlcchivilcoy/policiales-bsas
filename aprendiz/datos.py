# -*- coding: utf-8 -*-
"""La BASE DE DATOS del aprendiz: un renglón por reel publicado, con sus rasgos y sus números reales.

De dónde salen los reels:
- `estado/nacionales.json`: los reels de prueba nacionales (corridas de las 16 y las 20) y los extra de la
  noche (solo YouTube/Facebook). Esa memoria se poda, así que la primera vez se recorre TODA su historia de
  git (`desde_git`) para no perder lo viejo; después alcanza con la versión de hoy.
- `estado/publicados.json`: los policiales de la zona (las 23), con la localidad del hecho.

Los números (a edad fija, para comparar parejo):
- Instagram: vistas, alcance, compartidos, guardados, me gusta, comentarios y tiempo medio de visualización,
  leídos una vez cuando el reel cumple EDAD_FINAL_H (72 h). Los viejos (la primera carga) se leen como estén.
- YouTube: vistas, me gusta y comentarios, a la misma edad desde que el Short salió al público.
- Seguidores de la cuenta por día (para estimar cuántos trajo cada reel en el informe).

Todo lo que habla con Meta pasa por vigia.fuentes (que limpia los tokens de los errores).
"""
from __future__ import annotations

import json
import os
import subprocess
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from aprendiz import rasgos as R

RAIZ = Path(__file__).resolve().parent.parent
ARCHIVO = RAIZ / "estado" / "aprendizaje.json"
EDAD_FINAL_H = 72
DIAS_GUARDA = 400
METRICAS_IG = ("views", "reach", "shares", "saved", "likes", "comments", "ig_reels_avg_watch_time")


def cargar(ruta: Path | None = None) -> dict:
    try:
        return json.loads((ruta or ARCHIVO).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"reels": {}, "seguidores": {}}


def guardar(base: dict, ruta: Path | None = None) -> None:
    ruta = ruta or ARCHIVO
    limite = (datetime.now(R.TZ_AR) - timedelta(days=DIAS_GUARDA)).isoformat()
    base["reels"] = {k: v for k, v in base.get("reels", {}).items() if (v.get("cuando") or "") >= limite}
    base["actualizado"] = datetime.now(R.TZ_AR).isoformat(timespec="seconds")
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(base, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")


# ─── De las memorias de publicación a renglones ──────────────────────────────

def _ok(d) -> bool:
    return isinstance(d, dict) and d.get("estado") in ("ok", "sin_confirmar") and bool(d.get("id"))


def _hora_short(registro: dict, cuando_ig: str | None) -> str | None:
    """Cuándo salió al público el Short: «sale» es HH:MM del mismo día (programado) o «ya»."""
    yt = registro.get("youtube") or {}
    base = R.hora_ar(yt.get("cuando") or cuando_ig or registro.get("cuando"))
    if not base:
        return None
    sale = (yt.get("sale") or "").strip()
    if len(sale) == 5 and sale[2] == ":":
        h, m = int(sale[:2]), int(sale[3:])
        t = base.replace(hour=h, minute=m, second=0, microsecond=0)
        if t < base - timedelta(hours=1):          # programado pasada la medianoche
            t += timedelta(days=1)
        return t.isoformat(timespec="seconds")
    return base.isoformat(timespec="seconds")


def de_nacional(url: str, p: dict) -> dict | None:
    """Un reel de prueba nacional (o un extra de la noche) → renglón. None si no salió en ninguna red."""
    if not p.get("prueba"):
        return None
    ig = p.get("ig_prueba") or {}
    yt = p.get("youtube") or ig.get("youtube") or {}
    if not _ok(ig) and not _ok(yt):
        return None
    cuando = ig.get("cuando") if _ok(ig) else (yt.get("cuando") or p.get("cuando"))
    texto = " ".join(str(p.get(k) or "") for k in ("titulo_original", "titular", "bajada", "volanta"))
    fila = {
        "url": url, "titular": (p.get("titular") or "")[:140], "cuando": R.hora_ar(cuando).isoformat(timespec="seconds"),
        "franja": p.get("prueba_franja") or p.get("prueba") or "",
        **R.rasgos(circuito="nacional", medio=p.get("medio_origen") or R.medio_de(url), cuando=cuando,
                   texto_lugar=[p.get("volanta") or "", p.get("titular") or "", p.get("bajada") or ""],
                   texto_tema=texto, prueba_ig=True),
        "redes": {},
    }
    if _ok(ig):
        fila["redes"]["ig"] = {"id": ig["id"], "cuando": fila["cuando"]}
        fila["credito"] = ig.get("credito") or ""
    if _ok(yt):
        fila["redes"]["yt"] = {"id": yt["id"], "cuando": _hora_short(p, ig.get("cuando"))}
    fb = ig.get("facebook") or p.get("facebook") or {}
    if _ok(fb):
        fila["redes"]["fb"] = {"id": fb["id"]}
    return fila


def de_zona(url: str, p: dict) -> dict | None:
    """Un policial de la zona (publicados.json) → renglón."""
    if not isinstance(p, dict):
        return None
    ig = p.get("instagram") if _ok(p.get("instagram")) else (p.get("ig_prueba") if _ok(p.get("ig_prueba")) else {})
    yt = p.get("youtube") if _ok(p.get("youtube")) else {}
    if not ig and not yt:
        return None
    cuando = (ig or yt).get("cuando")
    if not R.hora_ar(cuando):
        return None
    lugar = p.get("lugar_hecho") if isinstance(p.get("lugar_hecho"), str) else ""
    fila = {
        "url": url, "titular": (p.get("titular") or "")[:140], "cuando": R.hora_ar(cuando).isoformat(timespec="seconds"),
        "franja": "zona",
        **R.rasgos(circuito="zona", medio=R.medio_de(url), cuando=cuando,
                   texto_lugar=[p.get("localidad_hecho") or "", lugar, p.get("localidad") or "", p.get("titular") or ""],
                   texto_tema=f"{p.get('titular') or ''} {p.get('titulo_medio') or ''} {p.get('bajada') or ''}",
                   prueba_ig=bool(ig.get("prueba")) or ig is p.get("ig_prueba")),
        "km": p.get("distancia_km"),
        "redes": {},
    }
    if ig:
        fila["redes"]["ig"] = {"id": ig["id"], "cuando": fila["cuando"]}
    if yt:
        fila["redes"]["yt"] = {"id": yt["id"], "cuando": R.hora_ar(yt.get("cuando")).isoformat(timespec="seconds")
                               if R.hora_ar(yt.get("cuando")) else fila["cuando"]}
    if _ok(p.get("facebook")):
        fila["redes"]["fb"] = {"id": p["facebook"]["id"]}
    return fila


def _clave(fila: dict) -> str:
    r = fila["redes"]
    return f"ig:{r['ig']['id']}" if "ig" in r else f"yt:{r['yt']['id']}"


def sumar(base: dict, filas) -> int:
    """Agrega renglones nuevos; a los que ya están les actualiza los rasgos pero NUNCA les borra los números."""
    nuevos = 0
    for f in filas:
        if not f:
            continue
        k = _clave(f)
        viejo = base["reels"].get(k)
        if viejo:
            for red, d in f["redes"].items():
                viejo.setdefault("redes", {}).setdefault(red, {}).update({x: y for x, y in d.items() if y})
            for x, y in f.items():
                if x != "redes" and y not in (None, "", []):
                    viejo[x] = y
        else:
            base["reels"][k] = f
            nuevos += 1
    return nuevos


def desde_memorias(base: dict, raiz: Path = RAIZ) -> int:
    n = 0
    try:
        nac = json.loads((raiz / "estado" / "nacionales.json").read_text(encoding="utf-8"))
        n += sumar(base, (de_nacional(u, p) for u, p in (nac.get("piezas") or {}).items()))
    except (OSError, ValueError):
        pass
    try:
        pub = json.loads((raiz / "estado" / "publicados.json").read_text(encoding="utf-8"))
        n += sumar(base, (de_zona(u, p) for u, p in pub.items()))
    except (OSError, ValueError):
        pass
    return n


def desde_git(base: dict, raiz: Path = RAIZ, archivo: str = "estado/nacionales.json") -> int:
    """La primera carga: todas las versiones viejas de la memoria de nacionales (se poda a los pocos días)."""
    try:
        commits = subprocess.run(["git", "log", "--format=%H", "--", archivo], cwd=raiz, capture_output=True,
                                 text=True, timeout=120).stdout.split()
    except Exception:  # noqa: BLE001
        return 0
    n, vistos = 0, set()
    for h in commits:
        try:
            crudo = subprocess.run(["git", "show", f"{h}:{archivo}"], cwd=raiz, capture_output=True, timeout=60).stdout
            mem = json.loads(crudo.decode("utf-8"))
        except Exception:  # noqa: BLE001
            continue
        for u, p in (mem.get("piezas") or {}).items():
            if u in vistos or not p.get("prueba"):
                continue
            fila = de_nacional(u, p)
            if fila:
                vistos.add(u)
                n += sumar(base, [fila])
    return n


# ─── Los números ──────────────────────────────────────────────────────────────

def _edad_h(cuando: str, ahora: datetime) -> float:
    t = R.hora_ar(cuando)
    return (ahora - t).total_seconds() / 3600 if t else -1


def medir_instagram(base: dict, token: str, ahora: datetime, tope: int = 700, pausa: float = 0.15,
                    recientes_primero: bool = False) -> dict:
    """Lee los números de Instagram de los reels que ya cumplieron EDAD_FINAL_H y todavía no se midieron.
    recientes_primero: en una primera carga con más reels que el tope, mide primero los nuevos (son los que se cruzan
    con los seguidores de los últimos 30 días y los que muestra el informe)."""
    from vigia import fuentes as F
    import httpx
    hechos, fallas = 0, 0
    for k, f in sorted(base["reels"].items(), key=lambda kv: kv[1].get("cuando", ""), reverse=recientes_primero):
        ig = f.get("redes", {}).get("ig")
        if not ig or (ig.get("m") and ig["m"].get("final")):
            continue
        edad = _edad_h(ig.get("cuando") or f["cuando"], ahora)
        if edad < EDAD_FINAL_H:
            continue
        if hechos >= tope:
            break
        # 11/12/2026: desde el 18/11 los policiales de la zona salen en Instagram como CARRUSEL. A un carrusel no se le
        # puede pedir el tiempo de visualización (es de reels) y Meta rechaza el pedido entero: se vuelve a pedir sin
        # esa métrica y queda anotado el formato (el modelo no compara carruseles con reels como si fueran lo mismo).
        formato, d = "reel", None
        for metricas in (METRICAS_IG, tuple(x for x in METRICAS_IG if not x.startswith("ig_reels"))):
            try:
                d = httpx.get(f"{F.GRAPH}/{ig['id']}/insights", timeout=30,
                              params={"metric": ",".join(metricas), "access_token": token}).json()
            except Exception:  # noqa: BLE001
                d = None
                break
            if "error" in d and "ig_reels" in str(d["error"].get("message", "")):
                formato = "carrusel"
                continue
            break
        if d is None:
            fallas += 1
            continue
        if "error" in d:
            fallas += 1
            # un posteo borrado o sin permisos no se vuelve a pedir
            ig["m"] = {"final": True, "error": F._limpio(d["error"].get("message", ""))[:120]}
            continue
        m = {x["name"]: (x.get("values") or [{}])[0].get("value") for x in d.get("data", [])}
        ig["m"] = {"views": m.get("views"), "reach": m.get("reach"), "shares": m.get("shares"),
                   "saved": m.get("saved"), "likes": m.get("likes"), "comments": m.get("comments"),
                   "watch_ms": m.get("ig_reels_avg_watch_time"), "edad_h": round(edad, 1), "formato": formato,
                   "medido": ahora.isoformat(timespec="seconds"), "final": True}
        hechos += 1
        time.sleep(pausa)
    return {"medidos": hechos, "fallas": fallas}


def medir_youtube(base: dict, token_json: str, ahora: datetime) -> dict:
    from vigia import fuentes as F
    pend = []
    for f in base["reels"].values():
        yt = f.get("redes", {}).get("yt")
        if yt and not (yt.get("m") or {}).get("final") and _edad_h(yt.get("cuando") or f["cuando"], ahora) >= EDAD_FINAL_H:
            pend.append(yt)
    if not pend:
        return {"medidos": 0}
    acceso = F.yt_acceso(token_json)
    hechos = 0
    for i in range(0, len(pend), 50):
        lote = pend[i:i + 50]
        d = F._yt("videos", acceso, part="statistics,status", id=",".join(y["id"] for y in lote))
        por_id = {v["id"]: v for v in d.get("items", [])}
        for y in lote:
            v = por_id.get(y["id"])
            if not v:
                y["m"] = {"final": True, "error": "no está (borrado o privado)"}
                continue
            s = v.get("statistics", {})
            y["m"] = {"views": int(s.get("viewCount", 0)), "likes": int(s.get("likeCount", 0)),
                      "comments": int(s.get("commentCount", 0)),
                      "edad_h": round(_edad_h(y.get("cuando"), ahora), 1), "medido": ahora.isoformat(timespec="seconds"),
                      "final": True, "publico": v.get("status", {}).get("privacyStatus") == "public"}
            hechos += 1
    return {"medidos": hechos}


def medir_seguidores(base: dict, ig_id: str, token: str) -> int:
    """Seguidores nuevos por día de la cuenta (Instagram da los últimos 30 días)."""
    from vigia import fuentes as F
    import httpx
    hasta = int(time.time())
    try:
        d = httpx.get(f"{F.GRAPH}/{ig_id}/insights", timeout=30, params={
            "metric": "follower_count", "period": "day", "since": hasta - 29 * 86400, "until": hasta,
            "access_token": token}).json()
    except Exception:  # noqa: BLE001
        return 0
    n = 0
    for serie in d.get("data", []):
        for v in serie.get("values", []):
            dia = R.hora_ar(v.get("end_time", "")).date() - timedelta(days=1)
            base.setdefault("seguidores", {})[dia.isoformat()] = v.get("value")
            n += 1
    return n


def env(nombre: str) -> str:
    return (os.environ.get(nombre) or "").strip()
