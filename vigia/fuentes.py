# -*- coding: utf-8 -*-
"""Lee de cada red lo que se publicó de verdad (no lo que el sistema cree que publicó).

Todo devuelve listas de fechas (datetime con zona) y nunca levanta excepciones con la URL adentro:
en Meta el token viaja en la URL (y en el `paging.next`), así que un error mal impreso lo
dejaría en el log público de GitHub. Por eso cada error pasa por `_limpio()`.
"""
import json
import os
import re
from datetime import datetime, timedelta, timezone

import httpx

try:  # en la notebook el antivirus mete su certificado; en la nube no hace falta
    import truststore
    truststore.inject_into_ssl()
except Exception:  # noqa: BLE001
    pass

GRAPH = "https://graph.facebook.com/v26.0"
TZ_AR = timezone(timedelta(hours=-3))
_TOKEN_EN_TEXTO = re.compile(r"(access_token|input_token|token|key)=[^&\s\"']+", re.I)


class ErrorFuente(Exception):
    """Error de una red, con el texto ya limpio de tokens."""


def _limpio(texto) -> str:
    t = _TOKEN_EN_TEXTO.sub(r"\1=***", str(texto))
    t = re.sub(r"EAA[A-Za-z0-9]{20,}", "***", t)          # token de Meta suelto
    t = re.sub(r"ya29\.[A-Za-z0-9_\-.]{20,}", "***", t)     # token de Google suelto
    return t[:300]


def _get(url: str, params: dict | None = None, headers: dict | None = None, timeout: float = 40) -> httpx.Response:
    try:
        return httpx.get(url, params=params, headers=headers, timeout=timeout, follow_redirects=True)
    except Exception as e:  # noqa: BLE001
        raise ErrorFuente(f"sin conexión con {url.split('/')[2]}: {_limpio(type(e).__name__)}") from None


def _json_meta(r: httpx.Response) -> dict:
    try:
        d = r.json()
    except Exception:  # noqa: BLE001
        raise ErrorFuente(f"Meta contestó {r.status_code} sin JSON") from None
    if "error" in d:
        err = d["error"]
        raise ErrorFuente(f"Meta: {_limpio(err.get('message', ''))} (código {err.get('code')})")
    return d


def fecha(s: str) -> datetime:
    """'2026-12-10T14:05:00+0000' o '...Z' → datetime con zona."""
    s = s.replace("Z", "+00:00")
    if re.search(r"[+-]\d{4}$", s):
        s = s[:-2] + ":" + s[-2:]
    return datetime.fromisoformat(s)


def _paginar_meta(ruta: str, token: str, desde: datetime, campo: str, campos: str, tope: int = 40) -> list[dict]:
    """Recorre un edge de Meta (más nuevo primero) hasta pasar `desde`."""
    filas, url, params = [], f"{GRAPH}/{ruta}", {"fields": campos, "limit": 100, "access_token": token}
    for _ in range(tope):
        d = _json_meta(_get(url, params))
        datos = d.get("data", [])
        viejo = False
        for x in datos:
            if campo in x and fecha(x[campo]) < desde:
                viejo = True
                continue
            filas.append(x)
        sig = (d.get("paging") or {}).get("next")
        if viejo or not datos or not sig:
            break
        url, params = sig, None          # el `next` ya trae el token: no se imprime nunca
    return filas


# ─── Instagram ──────────────────────────────────────────────────────────────

def ig_posteos(ig_id: str, token: str, desde: datetime) -> list[dict]:
    """Posteos del feed (reels, carruseles, fotos): [{'cuando': dt, 'tipo': 'reel'|'carrusel'|'foto'}]."""
    filas = _paginar_meta(f"{ig_id}/media", token, desde, "timestamp", "timestamp,media_type,media_product_type")
    out = []
    for x in filas:
        if x.get("media_product_type") == "REELS" or x.get("media_type") == "VIDEO":
            tipo = "reel"
        elif x.get("media_type") == "CAROUSEL_ALBUM":
            tipo = "carrusel"
        else:
            tipo = "foto"
        out.append({"cuando": fecha(x["timestamp"]), "tipo": tipo})
    return out


def ig_historias(ig_id: str, token: str) -> list[dict]:
    """Historias vivas (las de las últimas 24 h: Instagram no da más que eso)."""
    filas = _paginar_meta(f"{ig_id}/stories", token, datetime(2000, 1, 1, tzinfo=timezone.utc), "timestamp", "timestamp")
    return [{"cuando": fecha(x["timestamp"]), "tipo": "historia"} for x in filas if "timestamp" in x]


# ─── Facebook ───────────────────────────────────────────────────────────────

def fb_posteos(page_id: str, token: str, desde: datetime) -> list[dict]:
    """Publicaciones del muro de la página (fotos, carruseles, reels, links)."""
    filas = _paginar_meta(f"{page_id}/published_posts", token, desde, "created_time", "created_time")
    return [{"cuando": fecha(x["created_time"]), "tipo": "muro"} for x in filas]


# ─── Vencimientos de Meta ───────────────────────────────────────────────────

def meta_token(token: str) -> dict:
    """{'valido': bool, 'vence': dt|None, 'datos_vencen': dt|None} sin mostrar el token."""
    d = _json_meta(_get(f"{GRAPH}/debug_token", {"input_token": token, "access_token": token})).get("data", {})

    def _ts(n):
        return datetime.fromtimestamp(n, tz=timezone.utc) if n else None
    return {"valido": bool(d.get("is_valid")), "vence": _ts(d.get("expires_at")),
            "datos_vencen": _ts(d.get("data_access_expires_at"))}


# ─── YouTube ────────────────────────────────────────────────────────────────

def yt_acceso(token_json: str) -> str:
    """Canjea el refresh token por uno de acceso. Si Google lo rechaza, el token está muerto."""
    try:
        c = json.loads(token_json)
    except Exception:  # noqa: BLE001
        raise ErrorFuente("el JSON del token de YouTube no se puede leer") from None
    try:
        r = httpx.post(c.get("token_uri") or "https://oauth2.googleapis.com/token", timeout=30, data={
            "client_id": c.get("client_id"), "client_secret": c.get("client_secret"),
            "refresh_token": c.get("refresh_token"), "grant_type": "refresh_token"})
    except Exception as e:  # noqa: BLE001
        raise ErrorFuente(f"sin conexión con Google: {type(e).__name__}") from None
    if r.status_code != 200:
        try:
            motivo = r.json().get("error", "")
        except Exception:  # noqa: BLE001
            motivo = r.status_code
        raise ErrorFuente(f"Google rechazó el token de YouTube ({_limpio(motivo)})")
    return r.json()["access_token"]


def _yt(ruta: str, acceso: str, **params) -> dict:
    r = _get(f"https://www.googleapis.com/youtube/v3/{ruta}", params, {"Authorization": f"Bearer {acceso}"})
    if r.status_code != 200:
        try:
            msg = r.json().get("error", {}).get("message", "")
        except Exception:  # noqa: BLE001
            msg = ""
        raise ErrorFuente(f"YouTube {r.status_code}: {_limpio(msg)}")
    return r.json()


def yt_videos(acceso: str, desde: datetime) -> tuple[str, list[dict]]:
    """(nombre del canal, videos subidos desde `desde`).

    Cada video: {'cuando': dt de publicación (o de subida si sigue privado), 'tipo': 'short',
    'privado': bool, 'programado': dt|None}. Un video privado con `programado` en el pasado es un
    Short que tenía que salir solo y no salió."""
    ch = _yt("channels", acceso, part="snippet,contentDetails", mine="true").get("items", [])
    if not ch:
        raise ErrorFuente("YouTube: el token no tiene canal")
    nombre = ch[0]["snippet"]["title"]
    lista = ch[0]["contentDetails"]["relatedPlaylists"]["uploads"]
    ids, token_pag = [], None
    for _ in range(30):
        p = {"part": "contentDetails", "playlistId": lista, "maxResults": 50}
        if token_pag:
            p["pageToken"] = token_pag
        d = _yt("playlistItems", acceso, **p)
        viejo = False
        for it in d.get("items", []):
            cuando = it["contentDetails"].get("videoPublishedAt")
            if cuando and fecha(cuando) < desde - timedelta(days=2):
                viejo = True
                continue
            ids.append(it["contentDetails"]["videoId"])
        token_pag = d.get("nextPageToken")
        if viejo or not token_pag:
            break
    out = []
    for i in range(0, len(ids), 50):
        d = _yt("videos", acceso, part="snippet,status", id=",".join(ids[i:i + 50]))
        for v in d.get("items", []):
            st, sn = v.get("status", {}), v.get("snippet", {})
            cuando = fecha(sn["publishedAt"])
            if cuando < desde:
                continue
            prog = st.get("publishAt")
            out.append({"cuando": cuando, "tipo": "short", "privado": st.get("privacyStatus") != "public",
                        "programado": fecha(prog) if prog else None, "titulo": sn.get("title", "")[:80]})
    return nombre, out


# ─── GitHub ─────────────────────────────────────────────────────────────────

def gh_corridas(repo: str, desde: datetime, hasta, token: str | None = None) -> list[dict]:
    """Corridas de Actions de un repo entre `desde` y el día `hasta` (inclusive): [{'cuando', 'flujo', 'resultado'}].

    Se pide día por día: la API de GitHub corta en 1.000 resultados por búsqueda y el publicador
    solo hace más de 100 corridas por día."""
    h = {"Accept": "application/vnd.github+json"}
    if token:
        h["Authorization"] = f"Bearer {token}"
    out, d = [], desde.date()
    while d <= hasta:
        for pag in range(1, 11):
            r = _get(f"https://api.github.com/repos/{repo}/actions/runs", {
                "per_page": 100, "page": pag, "created": f"{d:%Y-%m-%d}", "exclude_pull_requests": "true"}, h)
            if r.status_code != 200:
                raise ErrorFuente(f"GitHub {r.status_code} leyendo las corridas de {repo}")
            runs = r.json().get("workflow_runs", [])
            for x in runs:
                out.append({"cuando": fecha(x["created_at"]), "flujo": x.get("name") or "?",
                            "resultado": x.get("conclusion") or x.get("status")})
            if len(runs) < 100:
                break
        d += timedelta(days=1)
    return out


# ─── Cloudflare ─────────────────────────────────────────────────────────────

def cloudflare_token(token: str) -> dict:
    """{'valido': bool, 'vence': dt|None} del token de la API de Cloudflare (imágenes IA)."""
    r = _get("https://api.cloudflare.com/client/v4/user/tokens/verify", headers={"Authorization": f"Bearer {token}"})
    try:
        d = r.json()
    except Exception:  # noqa: BLE001
        raise ErrorFuente(f"Cloudflare contestó {r.status_code}") from None
    res = d.get("result") or {}
    vence = res.get("expires_on")
    return {"valido": bool(d.get("success")) and res.get("status") == "active",
            "vence": fecha(vence) if vence else None}


def entorno(nombre: str) -> str:
    return (os.environ.get(nombre) or "").strip()
