# -*- coding: utf-8 -*-
"""Publica una tanda de reels: Instagram (PRUEBA), Facebook (normal) y YouTube (Short).

    venv\\Scripts\\python.exe -m reels.publicador                 # SIMULA la ultima tanda
    venv\\Scripts\\python.exe -m reels.publicador --publicar      # publica de verdad
    venv\\Scripts\\python.exe -m reels.publicador --lote salida_reels\\2026-09-26_1900
    venv\\Scripts\\python.exe -m reels.publicador --redes instagram,youtube

Decidido por el editor el 2026-09-26:
- Instagram (desde el 10/10/2026): reel NORMAL al feed, hasta 5 por pasada, los más
  virales. Antes (26/09 a 10/10): TODO salía como reel de prueba con graduacion automatica (el que anda
  con los no seguidores pasa solo al feed). El pedido lo arma
  `reels/instagram.py: contenedor_reel()` y este modulo no le agrega nada por su
  cuenta: la regla vive en un solo lugar.
- Facebook: reel normal, le llega directo a los seguidores. La API de Facebook no
  tiene reels de prueba (verificado en la referencia de `video_reels`).
- YouTube: Short publico en el canal RADIO DEL CENTRO (@radiodelcentro), con un
  tope diario de seguridad (ver YT_SHORTS_POR_DIA).
- TikTok: DESACTIVADO hasta que TikTok apruebe el Direct Post. Ni publicacion ni
  BORRADORES: no hay codigo que le hable, y la red se rechaza aunque se la pida.
- 30 minutos entre posteo y posteo (`MINUTOS_ENTRE_POSTEOS` de flujo.py; eran 5 hasta el
  13/10/2026). Al publicar de verdad la espera NO se puede saltear. Una pasada publica solo
  las piezas que entran antes de la siguiente (`lugares_en_la_pasada`), las mejores primero.
- Sin revision humana: sale lo que el flujo marco `apto_para_publicar`.

SIN `--publicar` no se toca ninguna red: muestra que saldria, a que hora y con que
texto, y chequea todo lo que se puede chequear sin publicar. Es el default a
proposito: publicar tiene que ser un gesto explicito, nunca un olvido.

Lo que ya costo caro en el bot del diario y aca viene resuelto de entrada:
- Instagram a veces contesta 500 "transitorio" AUNQUE el reel haya salido (14 reels
  dados por fallidos que estaban publicados). Reintentar a ciegas lo duplica. Antes
  de reintentar se mira el estado del contenedor: si dice PUBLISHED, salio.
- Un contenedor en ERROR queda quemado: hay que crear uno nuevo, no reintentar el mismo.
- Facebook contesta 200 al "finish" y despues el procesamiento puede fallar en
  silencio. Se espera a que el video diga que salio.
"""
import argparse
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from reels import cercania as CER
from reels import colab_agro as CA
from reels import cupo as CUPO
from reels import distribuidor as DIST
from reels import entidades
from reels import escala as ESC
from reels import geografia as GEO
from reels import frescura as FR
from reels import fuente as FUENTE
from reels import instagram as IG
from reels import intercalado as INT
from reels import ledger as LD
from reels import limpieza as L
from reels import relevamiento as RV
from reels import turnos as TURNOS
from reels import ubicaciones as UB
from reels import web as WEB
from reels.flujo import MINUTOS_ENTRE_POSTEOS, SALIDA_REELS
from scraper.localidades import NOMBRES as _LOCALIDADES_NOMBRES
from scraper.localidades import nombre as _pueblo

import entorno

RAIZ = Path(__file__).resolve().parent.parent
# Memoria de lo publicado, por nota y por red. Vive en estado/ porque el workflow
# commitea esa carpeta de vuelta al repo: es lo que evita publicar dos veces.
LEDGER = RAIZ / "estado" / "publicados.json"
DIAS_LEDGER = 5

# La version importa: `trial_params` (reels de prueba) es nuevo, y una version vieja
# podria IGNORARLO sin dar error y sacar el reel normal, directo a los seguidores.
# Verificado el 26/09 que v26.0 responde con los tokens del diario.
VERSION_GRAPH = "v26.0"
GRAPH = f"https://graph.facebook.com/{VERSION_GRAPH}"

REDES = ("instagram", "facebook", "youtube")
NOMBRE_RED = {"instagram": "Instagram", "facebook": "Facebook", "youtube": "YouTube",
              "web": "Web", "fb_youtube": "FB enlace", "ig_prueba": "IG prueba"}
# El ORDEN dentro de cada pieza (27/09): YouTube primero, porque la nota de la web lleva
# el Short adentro (la web solo muestra videos de YouTube); después la NOTA de la web,
# porque Facebook lleva su link; después Facebook (el reel, o el enlace del Short si la
# pieza no va como reel, 03/10) e Instagram.
ORDEN = ("youtube", "web", "facebook", "fb_youtube", "instagram", "ig_prueba")

# INSTAGRAM (pedido del editor, 10/10/2026): reels NORMALES —al feed, ya no «de prueba»—,
# hasta 5 por pasada, los de MÁS POTENCIAL VIRAL de la pasada (igual que Facebook: viral de la
# IA + cercanía a Chivilcoy + video). Se saltean los hechos que ya están en el Instagram de la
# cuenta (a mano, del bot o nuestros). El techo es el de la API: 100 posteos cada 24 h por
# cuenta, compartido con el bot (IG_RESERVA_BOT lo cuida).
# Antes: del 27/09 al 10/10, reels de PRUEBA, 1 o 2 por pasada según el horario (9 por día),
# los más nuevos; los de prueba tenían un tope propio de ~10 por día.
# La variable del repo IG_POR_PASADA (o la vieja IG_PRUEBA_POR_PASADA) pisa el 5.
IG_POR_PASADA_DEFAULT = 6       # 01/11/2026: los 6 de la corrida de la noche (antes 5)
HORAS_INSTAGRAM_RECIENTE = 72
# Un reel con el VIDEO del medio retiene mucho más que una foto quieta: suma 4 puntos al
# elegir para Facebook e Instagram (pedido del editor, 27/09). 4 = lo que vale una hora de
# frescura: entre notas de la misma hora, gana la que tiene video.
BONO_VIDEO = 4

# FACEBOOK (verificado en la doc de la Reels Publishing API el 27/09/2026): «Reels API is
# limited to 30 API-published posts within a 24-hour moving period», POR PÁGINA. La página
# es la MISMA del bot del diario, que publica hasta 15 reels por día (máximo medido en 24 h
# móviles, 18-26/09: 17). Así que policiales va con 2 por pasada (6 pasadas = 12 por día;
# 12 + 17 = 29), los de MÁS POTENCIAL DE VIRALIZACIÓN (03/10), y además frena si la página
# ya tiene FB_TOPE_REELS - FB_MARGEN_BOT reels en las últimas 24 h, para no dejar al bot sin
# lugar. (El 03/10 se probó subir a 5 y se volvió a 2: el 01/10 la página ya llegaba a 31-32
# con 2, así que 5 adelantaba los reels a la mañana sin sumar al día.) El resto de los Shorts
# va a Facebook como publicación con el enlace (ver FB_YOUTUBE), que no cuenta para ese tope.
FB_TOPE_REELS = 30
# 01/11/2026: una sola corrida por día con 6 reels → los 6 también en Facebook (6 + ~17 del bot < 30; el
# freno de FB_TOPE_REELS - FB_MARGEN_BOT sigue). Antes 2.
FB_POR_PASADA_DEFAULT = 6
FB_MARGEN_BOT = 4

# TikTok APAGADO por decision del editor (26/09/2026), hasta que TikTok apruebe la
# auditoria de Direct Post. Ni publicar ni mandar a BORRADORES. No es un ajuste
# tecnico: prenderlo es decision del editor, y ademas hoy no hay codigo que suba a
# TikTok. Si alguien pide la red igual, el publicador se niega (ver _rechazar_tiktok).
TIKTOK_ACTIVO = False

MAX_CAPTION_IG = 2200
DURACION_REEL = (3, 90)        # segundos que acepta un reel de Facebook (Instagram admite mas)

GITHUB_API = "https://api.github.com"
GITHUB_UPLOADS = "https://uploads.github.com"
TAG_RELEASE = "reels-policiales"          # el mismo que barre limpieza.limpiar_release()
REPO = "dlcchivilcoy/policiales-bsas"     # PUBLICO: por eso Instagram puede bajar el .mp4

ESPERA_PROCESO = 300                      # s que se espera a que IG/FB procesen el video
ESPERAS_CONTENEDOR = (20, 60, 120)        # contenedor de IG en ERROR o sin poder bajar el archivo: hasta 4
ESPERAS_PUBLICAR = (10, 30, 60)           # media_publish con error transitorio
_HTTP_TRANSITORIO = (429, 500, 502, 503, 504)

# YouTube. El token es YT_TOKEN_JSON = canal RADIO DEL CENTRO (verificado el 26/09 con
# channels.list; YT_SHORTS_TOKEN_JSON es el del canal del DIARIO, no se usa aca).
YT_API = "https://www.googleapis.com/youtube/v3"
YT_UPLOAD = "https://www.googleapis.com/upload/youtube/v3/videos"
YT_CATEGORIA = "25"                       # Noticias y politica
# CUPO DE YOUTUBE (verificado en la documentacion oficial el 26/09/2026):
# desde el 1/06/2026 las subidas (videos.insert) tienen su PROPIO cupo: 100 subidas por
# dia POR PROYECTO de Google, aparte de las 10.000 unidades del resto de la API. (Antes
# cada subida costaba ~1.600 de esas 10.000 = 6 por dia; ese numero quedo VIEJO y
# todavia aparece en comentarios del bot del diario.)
# El proyecto es el MISMO del bot, que tambien sube sus Shorts a Radio del Centro (~10
# por dia habil). Policiales NO tiene racion propia (decidido por el editor el 27/09/2026:
# sin tope por pueblo ni por dia). El numero de abajo no es una racion: es para no
# dejar al BOT sin subidas si policiales tiene un dia enorme. Le deja 20 de las 100.
# Se cambia con YT_SHORTS_POR_DIA (variable del repo).
YT_SHORTS_POR_DIA_DEFAULT = 80

# CUPO DE INSTAGRAM (leido de la API el 27/09/2026, `content_publishing_limit`): 100
# posteos por API cada 24 h moviles, POR CUENTA. La cuenta es la misma del bot del diario
# (@diarioyradio), que publica ahi sus carruseles, reels e historias, y todo cuenta. Mismo
# criterio que YouTube: policiales no tiene tope propio, pero deja de publicar en
# Instagram cuando quedan IG_RESERVA_BOT lugares libres, para que al bot no le rebote nada.
# Se lee el cupo REAL antes de cada pieza (no una cuenta propia), asi se ve lo del bot.
IG_RESERVA_BOT_DEFAULT = 25

# Enganches para las pruebas (tools/test_publicador.py): la red, el reloj y la espera.
_http = None
_dormir = time.sleep
_ahora = datetime.now
# La hora ARGENTINA, aparte de _ahora (que en la nube es UTC): decide cuántos reels de
# prueba lleva la pasada (IG_PRUEBA_POR_HORARIO). Argentina es UTC-3 todo el año.
_hora_ar = lambda: datetime.now(timezone(timedelta(hours=-3)))  # noqa: E731
_barrer_release = L.limpiar_release
_token_gh = ""
_ocultar = []              # tokens obtenidos en la corrida (gh, acceso de YouTube)
_yt_acceso = ""            # token de acceso de YouTube, ya verificado contra el canal
_yt_acceso_t = 0.0         # cuándo se obtuvo (time.monotonic): vence a la hora
YT_ACCESO_MINUTOS = 45
_yt_sin_cupo = False       # YouTube dijo "cupo agotado": no se insiste en esta pasada
_ig_sin_prueba = False     # Instagram no acepta más reels de PRUEBA: no se insiste en esta pasada

# TOPE DE REELS DE PRUEBA (descubierto publicando, 27/09/2026; NO está en la
# documentación de Meta, que solo habla de los 100 posteos por día): después de ~10 reels
# de prueba en el día, media_publish contesta 400 «Has alcanzado el número máximo de
# reels de prueba que se pueden publicar mediante la API de publicación de contenido».
# El contenedor se crea bien; lo que rebota es la publicación. No es una falla del
# sistema: es un cupo, igual que el de YouTube. El mensaje llega en el idioma de la
# cuenta, por eso se buscan las dos versiones.
_TOPE_PRUEBA = re.compile(r"(reels? de prueba|trial reels?).*(m[aá]xim|maximum|limit|l[ií]mite)|"
                          r"(m[aá]xim|maximum|limit|l[ií]mite).*(reels? de prueba|trial reels?)",
                          re.IGNORECASE)


def _es_tope_de_prueba(detalle) -> bool:
    return bool(_TOPE_PRUEBA.search(str(detalle or "")))


class FalloRed(Exception):
    """La red dijo que no: no salio."""


class SinConfirmar(Exception):
    """Pudo haber salido y no hay forma de saberlo. NO se reintenta nunca: publicar
    dos veces el mismo hecho es peor que perder un posteo."""


class _Cortado(Exception):
    """No hubo respuesta (corte o timeout): no se sabe si el pedido llego."""


# =============================================================================
# Red
# =============================================================================

def _cliente() -> httpx.Client:
    global _http
    if _http is None:
        _http = httpx.Client(timeout=120, follow_redirects=True)
    return _http


def _tapar(texto: str) -> str:
    """Saca cualquier token de un mensaje antes de imprimirlo o guardarlo.

    El repo es PUBLICO y los logs de Actions tambien. GitHub enmascara los secrets que
    reconoce, pero un token que llega por `gh auth token` no es un secret suyo.
    """
    texto = str(texto)
    valores = [os.environ.get(k, "") for k in (
        "FACEBOOK_PAGE_ACCESS_TOKEN", "INSTAGRAM_ACCESS_TOKEN", "GITHUB_TOKEN", "GH_TOKEN",
        "WIX_API_KEY")]
    try:
        yt = json.loads(os.environ.get("YT_TOKEN_JSON") or "{}")
        valores += [str(yt.get(k) or "") for k in ("token", "refresh_token", "client_secret")]
    except (ValueError, AttributeError):
        pass
    for v in valores + [_token_gh] + _ocultar:
        if v and len(v) > 8:
            texto = texto.replace(v, "***")
    return texto


def _pedir(metodo: str, url: str, token: str = "", **kw) -> httpx.Response:
    """Un pedido HTTP. El token va en el ENCABEZADO, nunca en la URL: una URL termina
    en los mensajes de error, y de ahi en un log publico."""
    h = dict(kw.pop("headers", None) or {})
    for campo in ("data", "params", "json"):        # última red: ningún texto sale con las tildes en código
        if isinstance(kw.get(campo), dict):
            kw[campo] = entidades.todo(kw[campo])
    if token:
        h.setdefault("Authorization", f"Bearer {token}")
    try:
        return _cliente().request(metodo, url, headers=h, **kw)
    except httpx.HTTPError as e:
        raise _Cortado(_tapar(f"{type(e).__name__}: {e}")) from None


def _error(r: httpx.Response, paso: str) -> str:
    try:
        err = (r.json() or {}).get("error") or {}
        detalle = err.get("error_user_msg") or err.get("message") or r.text[:300]
        # El código y el subcódigo de Meta: sin ellos no se sabe si conviene reintentar (23/11/2026).
        codigos = "/".join(str(err[k]) for k in ("code", "error_subcode") if err.get(k) is not None)
        if codigos:
            detalle = f"{detalle} [{codigos}]"
    except ValueError:
        detalle = r.text[:300]
    return _tapar(f"{paso}: HTTP {r.status_code} — {detalle}")


def _transitorio(r: httpx.Response) -> bool:
    """¿Es un bache de Meta que vale la pena reintentar?"""
    if r.status_code in _HTTP_TRANSITORIO:
        return True
    try:
        err = (r.json() or {}).get("error") or {}
    except ValueError:
        return False
    # 9007 / 2207027 = «El contenido multimedia no está listo para publicarse. Espera un momento.»: el
    # contenedor dice FINISHED pero media_publish todavía no lo toma. Pasaba casi todos los días con las
    # historias de agro (la corrida entera quedaba en rojo, 24-25/10/2026): se espera y se reintenta.
    # 9004 / 2207052 = «No se pudo recuperar el contenido multimedia de este URI»: Instagram fue a buscar la
    # foto al Release de GitHub y GitHub no se la dio a tiempo (8/11/2026: dos corridas de agro en rojo, con
    # la misma foto que Facebook bajó bien segundos después). Crear el contenedor de nuevo es inocuo.
    # 2207003 = «La descarga del archivo multimedia tarda demasiado»: Instagram no terminó de bajar el video del
    # Release de GitHub (23/11/2026: dos policiales de la corrida de las 22:30 sin Instagram y la corrida en rojo;
    # Facebook y YouTube, con el mismo archivo, salieron bien). Es lo mismo que el 9004: se crea otro contenedor.
    texto = f"{err.get('error_user_msg') or ''} {err.get('message') or ''}".lower()
    return (bool(err.get("is_transient")) or err.get("code") in (1, 2, 4, 17, 32, 341, 9004, 9007)
            or err.get("error_subcode") in (2207003, 2207027, 2207052)
            or any(m in texto for m in ("tarda demasiado", "too long", "timed out", "timeout")))


# =============================================================================
# El .mp4 en una URL publica (Instagram no recibe el archivo: lo va a buscar)
# =============================================================================

def _token_github() -> str:
    global _token_gh
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or _token_gh
    if tok:
        return tok
    # En una maquina local: la cuenta con la que se hace push (colaboradora del repo).
    try:
        out = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True,
                             timeout=20)
        _token_gh = out.stdout.strip() if out.returncode == 0 else ""
    except Exception:
        _token_gh = ""
    if _token_gh:
        _ocultar.append(_token_gh)
    return _token_gh


# Segundos entre miradas a la URL recién subida. 8/11/2026: GitHub contestó 504 durante más de un minuto
# y el carrusel de agro de las 7 se perdió entero; ahora se le dan hasta ~4 minutos.
ESPERAS_URL_PUBLICA = (3, 8, 15, 30, 60, 120)


def subir_a_release(mp4: Path, nombre: str) -> str:
    """Sube el .mp4 como asset del Release `reels-policiales` y devuelve su URL publica.

    Mismo patron que `utils/video_host.py` del bot. Los assets los barre
    `limpieza.limpiar_release()` a las 24 h: para entonces Instagram ya tiene su copia.
    """
    tok = _token_github()
    if not tok:
        raise FalloRed("no hay GITHUB_TOKEN (ni sesion de `gh`) para subir el video")
    repo = os.environ.get("GITHUB_REPOSITORY") or REPO
    h = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    datos = mp4.read_bytes()
    ultimo = ""
    for intento in range(3):
        if intento:
            _dormir(5 * intento)
        try:
            r = _pedir("GET", f"{GITHUB_API}/repos/{repo}/releases/tags/{TAG_RELEASE}",
                       tok, headers=h)
            if r.status_code == 404:
                r = _pedir("POST", f"{GITHUB_API}/repos/{repo}/releases", tok, headers=h,
                           json={"tag_name": TAG_RELEASE, "prerelease": True,
                                 "name": "Reels de policiales (temporal)",
                                 "body": "Videos que Instagram va a buscar al publicar. "
                                         "Se borran solos a las 24 h."})
            if r.status_code >= 400:
                ultimo = f"release: HTTP {r.status_code} {r.text[:200]}"
                if r.status_code in _HTTP_TRANSITORIO:
                    continue
                break
            rel = r.json()
            for a in rel.get("assets", []):       # GitHub no admite dos con el mismo nombre
                if a.get("name") == nombre:
                    _pedir("DELETE", f"{GITHUB_API}/repos/{repo}/releases/assets/{a['id']}",
                           tok, headers=h)
            up = _pedir("POST", f"{GITHUB_UPLOADS}/repos/{repo}/releases/{rel['id']}/assets",
                        tok, headers={**h, "Content-Type": "image/jpeg" if mp4.suffix.lower()
                                      in (".jpg", ".jpeg") else "video/mp4"},
                        params={"name": nombre}, content=datos)
            if up.status_code < 400:
                url = up.json()["browser_download_url"]
                # Instagram la baja SIN credenciales. Si nosotros tampoco podemos, el
                # contenedor va a terminar en ERROR y conviene saberlo aca, no despues.
                # Recién subido, GitHub a veces tarda unos segundos en servirlo (19/10/2026: el
                # carrusel de agro de las 17 se perdió por un 404 momentáneo): se vuelve a mirar
                # antes de darlo por perdido.
                prueba = _pedir("HEAD", url)
                for espera in ESPERAS_URL_PUBLICA:
                    if prueba.status_code < 400:
                        break
                    _dormir(espera)
                    prueba = _pedir("HEAD", url)
                if prueba.status_code >= 400:
                    raise FalloRed(f"el video subio pero su URL no es publica "
                                   f"(HTTP {prueba.status_code}): ¿el repo dejo de ser publico?")
                return url
            ultimo = f"subida: HTTP {up.status_code} {up.text[:200]}"
            if up.status_code not in _HTTP_TRANSITORIO:
                break
        except _Cortado as e:
            ultimo = str(e)
    raise FalloRed(_tapar(f"no se pudo subir el video a GitHub — {ultimo}"))


# =============================================================================
# Instagram: reel de PRUEBA
# =============================================================================

def _estado_contenedor(cid: str, tok: str) -> tuple:
    """(status_code, status). `status` es donde Instagram explica QUE paso."""
    try:
        r = _pedir("GET", f"{GRAPH}/{cid}", tok, params={"fields": "status_code,status"})
    except _Cortado:
        return "", ""
    if r.status_code >= 400:
        return "", ""
    d = r.json() or {}
    return d.get("status_code") or "", d.get("status") or ""


def _contenedor_listo(uid: str, tok: str, params: dict) -> str:
    """Crea el contenedor y espera a que Instagram procese el video. Si termina en
    ERROR, crea uno NUEVO: el que fallo no se puede reusar."""
    ultimo = ""
    if params.get("caption"):
        params = dict(params, caption=caption_sin_links(params["caption"]))    # Instagram: nunca un link
    for i in range(len(ESPERAS_CONTENEDOR) + 1):
        if i:
            _dormir(ESPERAS_CONTENEDOR[i - 1])
        try:
            r = _pedir("POST", f"{GRAPH}/{uid}/media", tok, data=params)
        except _Cortado as e:
            # Un contenedor huerfano nunca se publica solo: repetir es inocuo.
            ultimo = str(e)
            continue
        if r.status_code >= 400:
            ultimo = _error(r, "crear el contenedor")
            if _transitorio(r):
                continue
            raise FalloRed(ultimo)
        cid = r.json()["id"]

        limite = _ahora() + timedelta(seconds=ESPERA_PROCESO)
        estado = detalle = ""
        while True:
            estado, det = _estado_contenedor(cid, tok)
            detalle = det or detalle
            if estado == "FINISHED":
                return cid
            if estado in ("ERROR", "EXPIRED"):
                break
            if _ahora() >= limite:
                raise FalloRed(f"Instagram no termino de procesar el video en "
                               f"{ESPERA_PROCESO // 60} min" + (f" — {detalle}" if detalle else ""))
            _dormir(5)
        ultimo = f"el contenedor quedo en {estado}" + (f" — {detalle}" if detalle else "")
    raise FalloRed(f"Instagram: {ultimo}")


# INSTAGRAM SIN LINKS (regla del editor, 18/10/2026: «sacá el link a la nota en los reels o carruseles de
# IG… para todas las categorías»): en Instagram los links no se pueden tocar; va el sitio y nada más. Es la
# ÚLTIMA barrera: todo lo que sale a Instagram desde este repo (policiales, nacionales, agro, archivo) pasa
# por _contenedor_listo, que limpia el texto acá, venga de donde venga.
_LINK = re.compile(r"(?:https?://|www\.)\S+", re.I)
_LINK_INVITA = re.compile(r"(nota completa|seguí leyendo|segui leyendo|leé|lee la nota|leela|más info|mas info|"
                          r"más noticias|mas noticias|en nuestra web|link)", re.I)


def _es_link_prohibido(url: str) -> bool:
    """El sitio pelado (www.diariolacampaña.com.ar) se permite; cualquier otra dirección, no."""
    limpio = url.rstrip(".,;:)»\"'").lower()
    limpio = re.sub(r"^https?://", "", limpio).rstrip("/")
    return limpio not in {WEB.SITIO.lower(), WEB.SITIO.lower().removeprefix("www."),
                          "www.diariolacampana.com.ar", "diariolacampana.com.ar"}


def caption_sin_links(texto: str) -> str:
    """El texto de Instagram sin links: el renglón que invita a la nota pasa a ser «📲 Más noticias en
    <sitio>»; otro renglón corto con un link (el canal de YouTube…) se saca; en un párrafo largo se saca
    solo la dirección."""
    if not texto or not any(_es_link_prohibido(u) for u in _LINK.findall(texto)):
        return texto
    sitio = f"📲 Más noticias en {WEB.SITIO}"
    salida, puso_sitio = [], False
    for renglon in texto.split("\n"):
        links = [u for u in _LINK.findall(renglon) if _es_link_prohibido(u)]
        if not links:
            salida.append(renglon)
            continue
        if len(renglon) > 160:                        # un párrafo con una dirección adentro
            for u in links:
                renglon = renglon.replace(u, "")
            salida.append(" ".join(renglon.split()))
            continue
        if _LINK_INVITA.search(renglon) and not puso_sitio:
            salida.append(sitio)
            puso_sitio = True
    texto = "\n".join(salida)
    if WEB.SITIO.lower() not in texto.lower():
        partes = texto.rstrip().split("\n\n")
        j = len(partes) - 1 if partes and partes[-1].lstrip().startswith("#") else len(partes)
        partes.insert(j, sitio)
        texto = "\n\n".join(partes)
    return re.sub(r"\n{3,}", "\n\n", texto).strip()


def _clave_caption(texto: str) -> str:
    return " ".join((caption_sin_links(texto) or "").split())[:80].lower()


def _buscar_media(uid: str, tok: str, caption: str) -> str:
    """El id del reel recien publicado, buscado por el arranque del texto. Puede no
    aparecer: no esta documentado que un reel de prueba figure en /media."""
    try:
        r = _pedir("GET", f"{GRAPH}/{uid}/media", tok,
                   params={"fields": "id,caption", "limit": 10})
        if r.status_code >= 400:
            return ""
        buscado = _clave_caption(caption)
        for m in (r.json() or {}).get("data") or []:
            if _clave_caption(m.get("caption") or "") == buscado:
                return m.get("id") or ""
    except (_Cortado, ValueError):
        pass
    return ""


def _publicar_contenedor(uid: str, tok: str, cid: str, caption: str) -> str:
    """media_publish. Antes de CADA reintento se mira si el anterior salio igual."""
    ultimo = ""
    for i in range(len(ESPERAS_PUBLICAR) + 1):
        if i:
            _dormir(ESPERAS_PUBLICAR[i - 1])
            if _estado_contenedor(cid, tok)[0] == "PUBLISHED":
                return _buscar_media(uid, tok, caption)     # el error era mentira
        try:
            r = _pedir("POST", f"{GRAPH}/{uid}/media_publish", tok,
                       data={"creation_id": cid})
        except _Cortado as e:
            ultimo = str(e)
            continue
        if r.status_code < 400:
            return (r.json() or {}).get("id") or ""
        ultimo = _error(r, "publicar")
        if not _transitorio(r):
            break

    # Ultima mirada antes de dar un veredicto: pudo haber salido en el intento que "fallo".
    _dormir(10)
    estado, _ = _estado_contenedor(cid, tok)
    if estado == "PUBLISHED":
        return _buscar_media(uid, tok, caption)
    if estado:
        raise FalloRed(f"Instagram: {ultimo}")     # el contenedor dice que NO salio
    raise SinConfirmar(f"Instagram: {ultimo} — y no se pudo leer si salio igual")


def portada_del_reel(pieza: dict, mp4: Path) -> str:
    """La miniatura que armó reel_bot.portada (al lado del .mp4, «<nombre>_portada.jpg»), si está."""
    archivo = ((pieza.get("video") or {}).get("portada") or "")
    for p in ([Path(archivo)] if archivo else []) + [Path(mp4).with_name(Path(mp4).stem + "_portada.jpg")]:
        if p.is_file():
            return str(p)
    return ""


def contenedor_con_portada(uid: str, tok: str, params: dict, portada: str, nombre: str) -> tuple:
    """(contenedor, "propia"/"de Instagram"): el reel con su PORTADA de miniatura (`cover_url`, pedido del
    editor del 18/10/2026: «una buena miniatura para el feed, con la imagen y texto con buen SEO»). Una
    portada que no se puede subir o que Instagram rechaza no cuesta el reel: sale con la que elige él."""
    if portada and Path(portada).is_file():
        try:
            params = dict(params, cover_url=subir_a_release(Path(portada), nombre))
            return _contenedor_listo(uid, tok, params), "propia"
        except (FalloRed, OSError, RuntimeError) as e:
            print(f"  (Instagram: la portada no se pudo usar: {e}; va la que elige Instagram)")
            params = {k: v for k, v in params.items() if k != "cover_url"}
    return _contenedor_listo(uid, tok, params), "de Instagram"


# =============================================================================
# Carrusel «deslizá y leé» (24/10/2026): portada con la foto + láminas, en vez del reel
# =============================================================================

def slides_de(pieza: dict, carpeta: Path) -> list:
    """Las placas del carrusel de la pieza ([] si va como reel). Como el .mp4, si la ruta es de otra
    máquina se buscan al lado del lote."""
    if pieza.get("formato") != "carrusel":
        return []
    salida = []
    for s_ in pieza.get("slides") or []:
        ruta = Path(s_)
        if not ruta.exists():
            ruta = Path(carpeta) / re.split(r"[\\/]", s_)[-1]
        if not ruta.exists():
            return []                                 # falta una placa: va el reel
        salida.append(ruta)
    return salida if len(salida) >= 3 else []


def texto_carrusel(pieza: dict, red: str, url_web: str = "") -> str:
    """El texto del posteo con la invitación a deslizar, antes de la fuente, del link o de los hashtags."""
    partes = texto_del_posteo(pieza, red, url_web, como_foto=True).split("\n\n")
    j = next((k for k, x in enumerate(partes) if x.startswith(("📰", "📲", "#"))), len(partes))
    partes.insert(j, "👉 Deslizá y leé toda la información.")
    texto = "\n\n".join(partes)
    return texto[:MAX_CAPTION_IG - 1].rstrip() + "…" if red == "instagram" and len(texto) > MAX_CAPTION_IG else texto


def publicar_carrusel_instagram(pieza: dict, slides: list, nombre: str) -> dict:
    uid = os.environ.get("INSTAGRAM_USER_ID", "")
    tok = os.environ.get("INSTAGRAM_ACCESS_TOKEN", "")
    caption = texto_carrusel(pieza, "instagram")
    hijos = []
    for i, jpg in enumerate(slides):
        url = subir_a_release(Path(jpg), f"{Path(nombre).stem}_c{i + 1:02d}.jpg")
        hijos.append(_contenedor_listo(uid, tok, {"image_url": url, "is_carousel_item": "true"}))
    params = {"media_type": "CAROUSEL", "children": ",".join(hijos), "caption": caption}
    ubic = UB.location_id(pieza.get("localidad_hecho") or pieza.get("localidad") or "")
    if ubic:
        params["location_id"] = ubic
    # Lo del campo, también en @diarioyradioagro como colaboración (reels/colab_agro.py, 27/10/2026).
    colab = CA.colaborador_para(caption, uid)
    crear = lambda p: _contenedor_listo(uid, tok, p)                       # noqa: E731
    try:
        padre, colab = CA.contenedor(crear, params, colab)
    except FalloRed as e:
        if not ubic or "location" not in str(e).lower():
            raise
        params.pop("location_id", None)              # una ubicación rechazada no cuesta el posteo
        ubic = ""
        padre, colab = CA.contenedor(crear, params, colab)
    media_id = _publicar_contenedor(uid, tok, padre, caption)
    return {"id": media_id or None, "formato": "carrusel", "diapositivas": len(slides), "ubicacion": ubic or None,
            "colab": CA.aceptar(media_id) if colab and media_id else None}


def publicar_album_facebook(pieza: dict, slides: list, url_web: str = "") -> dict:
    """Lo que en Instagram es el carrusel: las fotos se suben sin publicar y un solo posteo las junta."""
    pid = os.environ.get("FACEBOOK_PAGE_ID", "")
    tok = os.environ.get("FACEBOOK_PAGE_ACCESS_TOKEN", "")
    ids = []
    for jpg in slides:
        r = _pedir("POST", f"{GRAPH}/{pid}/photos", tok, data={"published": "false"},
                   files={"source": (Path(jpg).name, Path(jpg).read_bytes(), "image/jpeg")})
        if r.status_code >= 400:
            raise FalloRed(_error(r, "Facebook (foto del álbum)"))
        ids.append(str((r.json() or {}).get("id") or ""))
    data = {"message": texto_carrusel(pieza, "facebook", url_web)}
    for i, fid in enumerate(ids):
        data[f"attached_media[{i}]"] = json.dumps({"media_fbid": fid})
    try:
        r = _pedir("POST", f"{GRAPH}/{pid}/feed", tok, data=data)
    except _Cortado as e:
        raise SinConfirmar(f"Facebook (álbum): {e}")       # pudo haber salido: no se reintenta
    if r.status_code >= 400:
        raise FalloRed(_error(r, "Facebook (álbum)"))
    return {"id": str((r.json() or {}).get("id") or ""), "formato": "carrusel", "fotos": len(ids)}


# REEL DE PRUEBA EN INSTAGRAM (pedido del editor, 10/11/2026: «subilos también como reels de prueba en mi
# instagram; tiene 11 de tope, así que 5 y 5»). El reel que se arma para el Short de YouTube sale TAMBIÉN como
# reel de PRUEBA (trial_params): lo ven primero los que NO siguen la cuenta y, si le va bien, Instagram lo pasa
# solo al feed (SS_PERFORMANCE). Instagram acepta ~10-11 reels de prueba por día por la API: 5 policiales
# (IG_PRUEBA_POLICIALES) y 5 virales de la corrida de las 4 (NAC_IG_PRUEBA_VIRALES, nacionales/pasada.py).
# No sale si en Instagram la pieza ya va como reel NORMAL (el mismo video dos veces en la cuenta, no): con
# los policiales en carrusel, sale siempre. Sin colab con agro. 0 lo apaga.
# FILA ÚNICA (pedido del editor, 12/11/2026: «solo reels con video, si es con foto descartalo; de los 11 que
# permite por día, 1 cada media hora desde las 17, prioridad a los virales»): la pasada ya NO publica el reel
# de prueba. Si el hecho trae VIDEO del medio (`tenia_video`), sube el video y la portada al Release y lo deja
# «pendiente»; lo publica la corrida de la fila (nacionales/pasada.py → corrida_ig_prueba), de a uno cada
# 30 minutos entre las 17 y las 22, después de las virales. Con foto, no hay reel de prueba.
IG_PRUEBA_POLICIALES_DEFAULT = 11     # cuántos deja en la fila por noche, como mucho
HORAS_IG_PRUEBA = 12          # la tanda de la noche (19:00-22:00); la de ayer ya no cuenta


# 10/12/2026 (el editor: «pasar todos policiales a reel de prueba»): en Instagram los policiales de la zona salen
# como REEL DE PRUEBA (el mismo reel del Short, con su portada y la ubicación) en vez del carrusel. Facebook sigue
# igual (foto con link). Como ya van de prueba, la fila de prueba de aparte (ig_prueba) no se usa. Instagram acepta
# unos 11 reels de prueba por día: estos 6 van primero y los nacionales de prueba bajan a 5 (nacionales/prueba.py).
# POL_IG_PRUEBA=0 vuelve al carrusel.
# 10/12/2026, a la noche (el editor: «pasame los policiales de la zona devuelta a feed en mismo horario que antes»):
# APAGADO, vuelven al carrusel del feed a las 23. POL_IG_PRUEBA=1 los pasa a reel de prueba.
def pol_ig_prueba() -> bool:
    return (os.environ.get("POL_IG_PRUEBA") or "0").strip() == "1"


def ig_prueba_policiales() -> int:
    try:
        return max(0, int((os.environ.get("IG_PRUEBA_POLICIALES") or "").strip() or IG_PRUEBA_POLICIALES_DEFAULT))
    except ValueError:
        return IG_PRUEBA_POLICIALES_DEFAULT


def _ig_prueba_recientes(ledger: dict) -> int:
    """Reels de prueba de policiales de las últimas HORAS_IG_PRUEBA (los sin confirmar también cuentan)."""
    desde = (_ahora() - timedelta(hours=HORAS_IG_PRUEBA)).replace(tzinfo=None)
    n = 0
    for e in ledger.values():
        r = e.get("ig_prueba") or {}
        cuando = _hora(r.get("cuando"))
        if r.get("estado") in ("ok", "sin_confirmar", "pendiente") and cuando and cuando.replace(tzinfo=None) >= desde:
            n += 1
    return n


def dejar_reel_prueba_instagram(pieza: dict, mp4: Path, nombre: str) -> dict:
    """El reel de prueba a la FILA (12/11/2026): el video y la portada al Release (duran 24 h) y lo que la
    corrida de la fila necesita para publicarlo. No toca Instagram."""
    salida = {"video_url": subir_a_release(mp4, nombre), "caption": texto_del_posteo(pieza, "instagram"),
              "ubicacion": UB.location_id(pieza.get("localidad_hecho") or pieza.get("localidad") or "") or ""}
    portada = portada_del_reel(pieza, mp4)
    if portada:
        try:
            salida["portada_url"] = subir_a_release(Path(portada), f"{Path(nombre).stem}_portada.jpg")
        except (FalloRed, OSError, RuntimeError) as e:     # sin portada, la elige Instagram
            salida["aviso"] = f"la portada no se pudo subir: {_tapar(e)[:160]}"
    return salida


def publicar_reel_prueba_instagram(pieza: dict, mp4: Path, nombre: str) -> dict:
    """El reel (el del Short) como reel de PRUEBA en Instagram, con su portada y la ubicación del hecho."""
    uid = os.environ.get("INSTAGRAM_USER_ID", "")
    tok = os.environ.get("INSTAGRAM_ACCESS_TOKEN", "")
    url = subir_a_release(mp4, nombre)
    caption = texto_del_posteo(pieza, "instagram")
    ubic = UB.location_id(pieza.get("localidad_hecho") or pieza.get("localidad") or "")
    params = IG.contenedor_reel(url, caption, prueba=True, ubicacion=ubic)
    portada = portada_del_reel(pieza, mp4)
    nombre_portada = f"{Path(nombre).stem}_portada.jpg"
    try:
        cid, con_portada = contenedor_con_portada(uid, tok, params, portada, nombre_portada)
    except FalloRed as e:
        if not ubic or "location" not in str(e).lower():
            raise
        params.pop("location_id", None)              # una ubicación rechazada no cuesta el reel
        ubic = ""
        cid, con_portada = contenedor_con_portada(uid, tok, params, portada, nombre_portada)
    media_id = _publicar_contenedor(uid, tok, cid, caption)
    return {"id": media_id or None, "prueba": json.loads(params["trial_params"]),
            "ubicacion": ubic or None, "portada": con_portada}


def publicar_instagram(pieza: dict, mp4: Path, nombre: str) -> dict:
    slides = slides_de(pieza, Path(mp4).parent)
    if slides:
        return publicar_carrusel_instagram(pieza, slides, nombre)
    uid = os.environ.get("INSTAGRAM_USER_ID", "")
    tok = os.environ.get("INSTAGRAM_ACCESS_TOKEN", "")
    url = subir_a_release(mp4, nombre)
    caption = texto_del_posteo(pieza, "instagram")
    # La etiqueta de ubicación de la localidad del hecho (12/10/2026, reels/ubicaciones.py).
    ubic = UB.location_id(pieza.get("localidad_hecho") or pieza.get("localidad") or "")
    params = IG.contenedor_reel(url, caption, ubicacion=ubic)      # ← la regla del reel de prueba
    portada = portada_del_reel(pieza, mp4)
    nombre_portada = f"{Path(nombre).stem}_portada.jpg"
    # Lo del campo, también en @diarioyradioagro como colaboración (reels/colab_agro.py, 27/10/2026). Con
    # la cuenta de agro publicando acá (agro/publicar.py) el uid no es el del diario y no hay colab.
    colab = CA.colaborador_para(caption, uid)
    crear = lambda p: contenedor_con_portada(uid, tok, p, portada, nombre_portada)   # noqa: E731
    try:
        (cid, con_portada), colab = CA.contenedor(crear, params, colab)
    except FalloRed as e:
        if not ubic or "location" not in str(e).lower():
            raise
        # Una ubicación que Instagram no acepta no puede costar el reel: sale sin ella.
        params.pop("location_id", None)
        ubic = ""
        (cid, con_portada), colab = CA.contenedor(crear, params, colab)
    media_id = _publicar_contenedor(uid, tok, cid, caption)
    return {"id": media_id or None, "prueba": json.loads(params.get("trial_params") or "null"),
            "ubicacion": ubic or None, "portada": con_portada,
            "colab": CA.aceptar(media_id) if colab and media_id else None}


# =============================================================================
# Facebook: reel NORMAL
# =============================================================================

def _estado_video_fb(vid: str, tok: str) -> dict:
    try:
        r = _pedir("GET", f"{GRAPH}/{vid}", tok, params={"fields": "status"})
    except _Cortado:
        return {}
    if r.status_code >= 400:
        return {}
    return (r.json() or {}).get("status") or {}


def _para_facebook(pieza: dict, mp4: Path, carpeta: Path) -> Path:
    """El reel en 9:16 para Facebook. Desde el 03/10 lo horizontal sale 4:5 (estilo de los
    reels de WhatsApp del bot) y que los reels de Facebook por API tomen un 4:5 no está
    probado: va una copia con bandas grafito (reel_bot.a_9x16_si_hace_falta). Nunca frena la
    subida: si algo falla, va el original. FB_9X16=0 sube siempre el original."""
    alto = (pieza.get("video") or {}).get("alto") or 0
    if not alto or alto >= 1900 or (os.environ.get("FB_9X16") or "1").strip() == "0":
        return mp4
    try:
        from reels import reel_bot as R
        return R.a_9x16_si_hace_falta(mp4, carpeta / mp4.name, alto) or mp4
    except Exception as e:                          # noqa: BLE001 — nunca frena la subida
        print(f"  (Facebook: no se pudo pasar a 9:16: {type(e).__name__}: {e}; va el original)")
        return mp4


# EL SHORT EN FACEBOOK COMO ENLACE (pedido del editor, 03/10): cada Short que sale en YouTube
# y NO va a Facebook como reel se publica en la página como LINK, con el título en una
# oración y el enlace a la nota de la web en otra. Facebook arma la tarjeta con la miniatura
# del video (verificado en el bot, yt_a_facebook.py). Los que van como reel no se repiten
# como enlace en la misma página. No es un reel: no cuenta para el tope de 30 reels por día
# de la Reels API. FB_YOUTUBE=0 lo apaga.
def fb_youtube_activo() -> bool:
    return (os.environ.get("FB_YOUTUBE") or "1").strip() != "0"


def texto_link_youtube(pieza: dict, url_web: str = "") -> str:
    titular = " ".join(((pieza.get("guion") or {}).get("titular") or "").split()).rstrip(" .")
    if url_web:
        enlace = f"📲 Leé la nota completa: {url_web}"
    else:                                   # la nota de la web no salió: la línea de siempre
        pueblo = _pueblo(pieza.get("localidad_hecho") or pieza.get("localidad") or "")
        enlace = f"📲 Más noticias de {pueblo or 'la región'} en {WEB.SITIO}"
    return f"{titular}.\n\n{enlace}"


def publicar_link_youtube(pieza: dict, url_youtube: str, url_web: str = "") -> dict:
    """/{page}/feed con `link` = el Short y `message` = título + enlace a la nota."""
    pid = os.environ.get("FACEBOOK_PAGE_ID", "")
    tok = os.environ.get("FACEBOOK_PAGE_ACCESS_TOKEN", "")
    try:
        r = _pedir("POST", f"{GRAPH}/{pid}/feed", tok,
                   data={"link": url_youtube, "message": texto_link_youtube(pieza, url_web)})
    except _Cortado as e:
        # Un posteo NO se reintenta a ciegas: pudo haber salido.
        raise SinConfirmar(f"Facebook (enlace del Short): {e}")
    if r.status_code >= 400:
        raise FalloRed(_error(r, "Facebook (enlace del Short)"))
    return {"id": str((r.json() or {}).get("id") or ""), "link": url_youtube}


# EL POLICIAL EN FACEBOOK COMO LINK A LA NOTA (pedido del editor, 06/11/2026: «los carruseles de policiales en
# facebook reemplazarlos por link con nota web, pero en ig dejalo como esta»). Instagram sigue con el carrusel.
# Facebook arma la tarjeta leyendo la nota, y en agosto de 2026 los links del bot salieron todos con la misma
# foto. Por eso antes de publicar se le pide que la lea y se compara su foto con la de la nota: si no coincide,
# o la nota salió sin foto, ese posteo sale como carrusel con el link en el texto. POL_FB_LINK=0 vuelve al carrusel.
ESPERAS_TARJETA = (20, 60)              # una nota recién publicada puede tardar en dejarse leer
UA_FACEBOOK = "facebookexternalhit/1.1 (+http://www.facebook.com/externalhit_uatext.php)"


def fb_con_link() -> bool:
    """18/11/2026: apagado de fábrica (el informe de métricas: 34 posteos con link, 0 compartidas y 0 comentarios;
    la foto rinde el doble). POL_FB_LINK=1 lo vuelve a prender."""
    return (os.environ.get("POL_FB_LINK") or "0").strip() == "1"


# EL POLICIAL EN FACEBOOK COMO FOTO (pedido del editor, 18/11/2026: «sacale link a los policiales y pone foto»).
# La portada del carrusel (foto real + título) como posteo de foto, con el texto de siempre (el link a la nota
# queda escrito en el texto, sin tarjeta). POL_FB_FOTO=0 vuelve al álbum.
def fb_con_foto() -> bool:
    return (os.environ.get("POL_FB_FOTO") or "1").strip() != "0"


# 16/12/2026 (el editor: «los reels de policiales que se suben a facebook, o el formato de enlace de video, que
# salgan como foto con descripción de texto, y la foto con portada de texto como los reels de prueba de ig»): lo que
# no tiene placas de carrusel va con la PORTADA de su reel (reels/portada.py), recortada a 4:5, como la muestra el
# feed de Instagram. Los policiales de la zona usan la tapa de su carrusel, como hasta ahora.
PORTADA_45 = (0, 355, 1080, 1705)      # un poco más abajo que Instagram: un título de cuatro renglones llega a 1.625


def foto_para_facebook(pieza: dict, mp4: Path) -> tuple:
    """(nombre, bytes del .jpg) de la foto con el título del posteo, o () si la pieza no tiene ninguna."""
    slides = slides_de(pieza, Path(mp4).parent)
    if slides:
        return Path(slides[0]).name, Path(slides[0]).read_bytes()
    portada = portada_del_reel(pieza, mp4)
    if not portada:
        return ()
    try:
        from PIL import Image
        with Image.open(portada) as im:
            im = im.convert("RGB")
            if im.size == (1080, 1920):
                im = im.crop(PORTADA_45)
            salida = io.BytesIO()
            im.save(salida, "JPEG", quality=93)
    except OSError as e:
        print(f"  (Facebook: la portada no se pudo leer: {e})")
        return ()
    return Path(portada).name, salida.getvalue()


def va_como_foto(pieza: dict, mp4: Path) -> bool:
    return bool(fb_con_foto() and foto_para_facebook(pieza, mp4))


def publicar_foto_facebook(pieza: dict, mp4: Path, url_web: str = "") -> dict:
    """/{page}/photos con la portada, publicada, y el texto del posteo."""
    foto = foto_para_facebook(pieza, mp4)
    if not foto:
        raise FalloRed("Facebook (foto): la pieza no tiene portada")
    try:
        r = _pedir("POST", f"{GRAPH}/{os.environ.get('FACEBOOK_PAGE_ID', '')}/photos",
                   os.environ.get("FACEBOOK_PAGE_ACCESS_TOKEN", ""),
                   data={"message": texto_del_posteo(pieza, "facebook", url_web, como_foto=True),
                         "published": "true"},
                   files={"source": (foto[0], foto[1], "image/jpeg")})
    except _Cortado as e:
        raise SinConfirmar(f"Facebook (foto): {e}")       # pudo haber salido: no se reintenta
    if r.status_code >= 400:
        raise FalloRed(_error(r, "Facebook (foto)"))
    d = r.json() or {}
    return {"id": str(d.get("post_id") or d.get("id") or ""), "formato": "foto"}


def va_como_link(pieza: dict, mp4: Path, url_web: str) -> bool:
    """Lo que iba como carrusel y tiene su nota. Un reel sigue siendo reel y, sin nota, no hay a dónde enlazar."""
    return bool(fb_con_link() and url_web and slides_de(pieza, Path(mp4).parent))


def link_para_facebook(url_web: str) -> str:
    """El link con el dominio en punycode: consultado con la Ñ, Facebook no encontraba la nota (06/11/2026)."""
    partes = urlsplit(url_web)
    return urlunsplit(partes._replace(netloc=partes.netloc.encode("idna").decode("ascii")))


def texto_link_nota(pieza: dict) -> str:
    """El primer párrafo del posteo: la foto, el título y el link ya están en la tarjeta."""
    parrafos = [p.strip() for p in texto_del_posteo(pieza, "facebook").split("\n\n")]
    primero = next((p for p in parrafos if p and not p.startswith(("📲", "👉", "#"))), "")
    return primero or " ".join(((pieza.get("guion") or {}).get("titular") or "").split())


def _nombre_de_foto(url: str) -> str:
    return (url or "").split("?")[0].rsplit("/", 1)[-1]


def _problema_de_tarjeta(link: str) -> str:
    """"" si Facebook lee la nota con su foto; si no, el motivo."""
    try:
        pagina = _pedir("GET", link, headers={"User-Agent": UA_FACEBOOK}, follow_redirects=True)
        if pagina.status_code != 200:
            return f"la nota contesta HTTP {pagina.status_code}"
        foto = re.search(r'property="og:image"\s+content="([^"]+)"', pagina.text)
        if not foto:
            return "la nota salió sin foto"
        r = _pedir("POST", f"{GRAPH}/", os.environ.get("FACEBOOK_PAGE_ACCESS_TOKEN", ""),
                   data={"id": link, "scrape": "true"})
    except _Cortado as e:
        return f"no se pudo leer la nota: {e}"
    if r.status_code >= 400:
        return _error(r, "Facebook no pudo leer la nota")
    try:
        vista = ((r.json() or {}).get("image") or [{}])[0].get("url") or ""
    except (ValueError, AttributeError):
        vista = ""
    if _nombre_de_foto(vista) != _nombre_de_foto(foto.group(1)):
        return "Facebook no ve la foto de la nota"
    return ""


def problema_de_tarjeta(link: str) -> str:
    motivo = _problema_de_tarjeta(link)
    for espera in ESPERAS_TARJETA:
        if not motivo:
            break
        _dormir(espera)
        motivo = _problema_de_tarjeta(link)
    return motivo


def publicar_nota_facebook(pieza: dict, mp4: Path, url_web: str) -> dict:
    """/{page}/feed con `link` = la nota. Si no se puede, el carrusel de siempre: el hecho no se pierde."""
    link = link_para_facebook(url_web)
    motivo = problema_de_tarjeta(link)
    if not motivo:
        try:
            r = _pedir("POST", f"{GRAPH}/{os.environ.get('FACEBOOK_PAGE_ID', '')}/feed",
                       os.environ.get("FACEBOOK_PAGE_ACCESS_TOKEN", ""),
                       data={"link": link, "message": texto_link_nota(pieza)})
        except _Cortado as e:
            raise SinConfirmar(f"Facebook (link de la nota): {e}")     # pudo haber salido: no se reintenta
        if r.status_code < 400:
            return {"id": str((r.json() or {}).get("id") or ""), "formato": "link", "link": link}
        motivo = _error(r, "Facebook (link de la nota)")
    res = publicar_album_facebook(pieza, slides_de(pieza, Path(mp4).parent), url_web)
    res["sin_link"] = motivo
    return res


# Los reels de Facebook por la API duran de 3 a 90 s. Desde el 18/10/2026 el video del medio va entero
# (reels/reel_bot.py, SEG_REEL_VIDEO): uno más largo sale como VIDEO de la página, con el mismo texto.
FB_REEL_MAX_SEG = 90


def publicar_facebook(pieza: dict, mp4: Path, url_web: str = "") -> dict:
    slides = slides_de(pieza, Path(mp4).parent)
    if slides:
        return publicar_album_facebook(pieza, slides, url_web)
    if float((pieza.get("video") or {}).get("duracion") or 0) > FB_REEL_MAX_SEG:
        return publicar_video_facebook(pieza, mp4, url_web)
    with tempfile.TemporaryDirectory(prefix="fb_") as t:
        return _publicar_facebook(pieza, _para_facebook(pieza, mp4, Path(t)), url_web)


def publicar_video_facebook(pieza: dict, mp4: Path, url_web: str = "") -> dict:
    """/{page}/videos con `file_url` (Facebook lo va a buscar al Release). Un posteo no se reintenta a
    ciegas: si la respuesta se pierde, queda «sin confirmar»."""
    pid = os.environ.get("FACEBOOK_PAGE_ID", "")
    tok = os.environ.get("FACEBOOK_PAGE_ACCESS_TOKEN", "")
    url = subir_a_release(mp4, f"fb_{Path(mp4).name}")
    try:
        r = _pedir("POST", f"{GRAPH}/{pid}/videos", tok, data={
            "file_url": url, "description": texto_del_posteo(pieza, "facebook", url_web)}, timeout=300)
    except _Cortado as e:
        raise SinConfirmar(f"Facebook (video largo): {e}")
    if r.status_code >= 400:
        raise FalloRed(_error(r, "Facebook (video largo)"))
    return {"id": str((r.json() or {}).get("id") or ""), "formato": "video"}


def _publicar_facebook(pieza: dict, mp4: Path, url_web: str = "") -> dict:
    """/{page}/video_reels en tres pasos: inicio → subir el archivo → publicar."""
    pid = os.environ.get("FACEBOOK_PAGE_ID", "")
    tok = os.environ.get("FACEBOOK_PAGE_ACCESS_TOKEN", "")
    base = f"{GRAPH}/{pid}/video_reels"

    try:
        r = _pedir("POST", base, tok, data={"upload_phase": "start"})
    except _Cortado as e:
        raise FalloRed(f"Facebook (inicio): {e}")
    if r.status_code >= 400:
        raise FalloRed(_error(r, "Facebook (inicio)"))
    d = r.json() or {}
    vid = str(d["video_id"])
    destino = d.get("upload_url") or f"https://rupload.facebook.com/video-upload/{VERSION_GRAPH}/{vid}"

    # Subir el archivo se puede reintentar: todavia no hay nada publicado.
    datos = mp4.read_bytes()
    ultimo = ""
    for intento in range(3):
        if intento:
            _dormir(5 * intento)
        try:
            up = _pedir("POST", destino, headers={
                "Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(len(datos))},
                content=datos)
        except _Cortado as e:
            ultimo = str(e)
            continue
        if up.status_code < 400:
            break
        ultimo = _error(up, "Facebook (subida)")
        if up.status_code not in _HTTP_TRANSITORIO:
            raise FalloRed(ultimo)
    else:
        raise FalloRed(ultimo)

    # Publicar NO se reintenta a ciegas: si la respuesta se pierde, el estado del
    # video es el que dice si salio.
    confirmado = False
    try:
        fin = _pedir("POST", base, tok, data={
            "upload_phase": "finish", "video_id": vid, "video_state": "PUBLISHED",
            "description": texto_del_posteo(pieza, "facebook", url_web)})
        if fin.status_code < 400:
            confirmado = True
        elif not _transitorio(fin):
            raise FalloRed(_error(fin, "Facebook (publicar)"))
    except _Cortado:
        pass

    # Facebook contesta 200 al instante y DESPUES procesa: ahi puede fallar sin avisar.
    limite = _ahora() + timedelta(seconds=ESPERA_PROCESO)
    while _ahora() < limite:
        _dormir(10)
        st = _estado_video_fb(vid, tok)
        video = str(st.get("video_status") or "").lower()
        fase = st.get("publishing_phase") or {}
        publicacion = str(fase.get("status") or "").lower()
        salio = publicacion == "complete" or str(fase.get("publish_status") or "").lower() == "published"
        if salio or (confirmado and video in ("ready", "published")):
            return {"id": vid}
        if video in ("error", "expired") or publicacion in ("error", "failed"):
            raise FalloRed(f"Facebook: el reel fallo al procesarse ({st})")
    raise SinConfirmar(f"Facebook no confirmo el reel en {ESPERA_PROCESO // 60} min: "
                       f"puede aparecer igual (video {vid})")


# =============================================================================
# YouTube: Short en Radio del Centro
# =============================================================================

class SinCupoYouTube(FalloRed):
    """YouTube dijo que se agoto el cupo del dia: no se insiste hasta mañana."""


def _yt_error(r: httpx.Response, paso: str) -> str:
    try:
        err = (r.json() or {}).get("error") or {}
        razones = [e.get("reason") for e in err.get("errors") or [] if e.get("reason")]
        detalle = err.get("message") or r.text[:300]
    except (ValueError, AttributeError):
        razones, detalle = [], r.text[:300]
    msg = _tapar(f"{paso}: HTTP {r.status_code} — {detalle}")
    if {"quotaExceeded", "uploadLimitExceeded", "dailyLimitExceeded"} & set(razones):
        raise SinCupoYouTube(msg + " (cupo del dia agotado)")
    return msg


def _yt_sesion() -> str:
    """Token de acceso fresco, y la verificacion de que es del canal que corresponde.

    Se verifica el canal ANTES de subir nada porque una subida por API va al canal con
    el que se autorizo el token, sin preguntar. Si YT_TOKEN_JSON algun dia se cruza con
    el del diario (ya paso que los dos tokens convivan en el mismo .env), los policiales
    terminarian en el canal equivocado. Cuesta 1 unidad de cupo por pasada.
    """
    global _yt_acceso, _yt_acceso_t
    # El token de acceso de Google vence a la HORA. La pasada de respaldo del 27/09 duró
    # 60 min publicando y el Short 13 rebotó con 401: se renueva a los 45 minutos.
    if _yt_acceso and time.monotonic() - _yt_acceso_t < YT_ACCESO_MINUTOS * 60:
        return _yt_acceso
    try:
        info = json.loads(os.environ.get("YT_TOKEN_JSON") or "")
    except ValueError:
        raise FalloRed("YouTube: YT_TOKEN_JSON no es un JSON valido")
    try:
        r = _pedir("POST", info.get("token_uri") or "https://oauth2.googleapis.com/token", data={
            "client_id": info.get("client_id"), "client_secret": info.get("client_secret"),
            "refresh_token": info.get("refresh_token"), "grant_type": "refresh_token"})
    except _Cortado as e:
        raise FalloRed(f"YouTube (token): {e}")
    if r.status_code >= 400:
        raise FalloRed(_tapar(f"YouTube: no se pudo renovar el token — HTTP {r.status_code} "
                              f"{r.text[:200]}. Si dice invalid_grant, hay que re-autorizar."))
    acceso = r.json()["access_token"]
    _ocultar.append(acceso)

    esperado = os.environ.get("YT_CHANNEL_ID", "")
    try:
        c = _pedir("GET", f"{YT_API}/channels", acceso, params={"part": "id", "mine": "true"})
    except _Cortado as e:
        raise FalloRed(f"YouTube (canal): {e}")
    if c.status_code >= 400:
        raise FalloRed(_yt_error(c, "YouTube (canal)"))
    canales = [i.get("id") for i in (c.json() or {}).get("items") or []]
    if not esperado or esperado not in canales:
        raise FalloRed("YouTube: el token NO es del canal de Radio del Centro "
                       f"(YT_CHANNEL_ID). No se sube nada para no publicar en otro canal.")
    _yt_acceso, _yt_acceso_t = acceso, time.monotonic()
    return acceso


def yt_cambiar_snippet(video_id: str, meta: dict) -> dict:
    """Cambia título/descripción de un Short ya subido (videos.update, 50 unidades)."""
    acceso = _yt_sesion()
    r = _pedir("PUT", f"{YT_API}/videos", acceso, params={"part": "snippet"},
               json={"id": video_id, "snippet": meta["snippet"]})
    if r.status_code >= 400:
        raise FalloRed(_yt_error(r, "YouTube (cambiar la descripción)"))
    return {}


def _sin_angulos(texto: str) -> str:
    # YouTube rechaza el video entero si el titulo o la descripcion tienen < o >.
    return (texto or "").replace("<", "‹").replace(">", "›")


def metadatos_youtube(pieza: dict, url_web: str = "") -> dict:
    """`url_web`: la nota de la web de este hecho (17/10/2026, PDF «Prompt integral» §29: el Short
    lleva a su nota). Sin ella, la línea genérica «Más noticias de X en www…»."""
    g = pieza.get("guion") or {}
    # El pueblo del HECHO, no el del medio que lo publicó: el 27/09 salió «Fuertes
    # tormentas y caída de granizo afectaron a Bragado | 9 de Julio».
    pueblo = _pueblo(pieza.get("localidad_hecho") or pieza.get("localidad") or "")
    titulo = (g.get("titular") or "").strip()
    # La localidad en el titulo: en YouTube se busca por el nombre del pueblo, y el
    # titular muchas veces no lo dice porque la volanta ya lo decia en la placa.
    if pueblo and pueblo.lower() not in titulo.lower():
        titulo = f"{titulo} | {pueblo}"
    titulo = _sin_angulos(titulo)
    if len(titulo) > 100:                                   # tope duro de YouTube
        titulo = titulo[:99].rstrip() + "…"
    desc = _sin_angulos(texto_del_posteo(pieza, "youtube", url_web))
    if "#shorts" not in desc.lower():
        desc = f"{desc}\n\n#Shorts"
    etiquetas, vistas = [], set()
    for t in re.findall(r"#(\w+)", desc) + [pueblo, "policiales", "Buenos Aires"]:
        if t and t.lower() not in vistas and t.lower() != "shorts":
            vistas.add(t.lower())
            etiquetas.append(t)
    while etiquetas and sum(len(t) + 1 for t in etiquetas) > 400:   # tope: 500 caracteres
        etiquetas.pop()
    return {
        "snippet": {"title": titulo, "description": desc[:5000], "tags": etiquetas,
                    "categoryId": YT_CATEGORIA, "defaultLanguage": "es",
                    "defaultAudioLanguage": "es"},
        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False,
                   "embeddable": True, "containsSyntheticMedia": False},
    }


def _yt_listo(v: dict) -> dict:
    vid = v["id"]
    privacidad = (v.get("status") or {}).get("privacyStatus")
    info = {"id": vid, "url": f"https://youtube.com/shorts/{vid}", "privacidad": privacidad,
            # Recién SUBIDO: YouTube todavía lo procesa. Se confirma en la pasada siguiente
            # (verificar_shorts); hasta entonces no se da por visto en el canal.
            "subida": (v.get("status") or {}).get("uploadStatus") or "uploaded"}
    if privacidad and privacidad != "public":
        # Pasa si el proyecto de Google pierde la condicion que hoy deja subir publico.
        info["aviso"] = f"YouTube lo dejo {privacidad}, no publico"
    return info


YT_MINIATURA = "https://www.googleapis.com/upload/youtube/v3/thumbnails/set"


# ─────────────────────────────────────────────────────────────────────────────
# ¿El Short quedó de verdad en el canal? (17/10/2026, PDF «Prompt integral» §29: «un archivo
# subido, privado o en procesamiento todavía no debe declararse publicado»)
# ─────────────────────────────────────────────────────────────────────────────
HORAS_VERIFICAR_SHORTS = 48


def estado_shorts(ids: list):
    """{id: {subida, privacidad, motivo}} por videos.list (1 unidad cada 50 videos), o None si
    YouTube no contestó. Un id que no vuelve es un video que ya no existe."""
    if not ids:
        return {}
    acceso = _yt_sesion()
    out = {}
    for i in range(0, len(ids), 50):
        tanda = ids[i:i + 50]
        try:
            r = _pedir("GET", f"{YT_API}/videos", acceso, params={"part": "status", "id": ",".join(tanda)})
        except _Cortado:
            return None
        if r.status_code >= 400:
            return None
        for v in (r.json() or {}).get("items") or []:
            st = v.get("status") or {}
            out[v.get("id")] = {"subida": st.get("uploadStatus"), "privacidad": st.get("privacyStatus"),
                                "motivo": st.get("rejectionReason") or st.get("failureReason") or ""}
        for vid in tanda:
            out.setdefault(vid, {"subida": "no_existe"})
    return out


def verificar_shorts(registros: dict, horas: int = HORAS_VERIFICAR_SHORTS) -> list:
    """Confirma los Shorts que todavía no se verificaron (`registros`: {clave: {"youtube": {...}}},
    la memoria de policiales o la de nacionales). processed → «verificado»; rejected, failed,
    deleted o inexistente → deja de contar como publicado (estado «rechazado», con el motivo; no se
    resube solo).
    Si YouTube sigue procesando, se mira en la pasada siguiente. Devuelve los avisos."""
    pendientes = {}
    for e in registros.values():
        yt = e.get("youtube") if isinstance(e, dict) else None
        if not (isinstance(yt, dict) and yt.get("estado") == "ok" and yt.get("id") and not yt.get("verificado")):
            continue
        cuando = _hora(yt.get("cuando"))
        # La memoria de nacionales guarda la hora con zona; la de policiales, sin zona.
        ahora = datetime.now(cuando.tzinfo) if cuando and cuando.tzinfo else _ahora()
        if cuando and ahora - cuando > timedelta(hours=horas):
            continue
        pendientes[str(yt["id"])] = yt
    if not pendientes:
        return []
    try:
        estados = estado_shorts(list(pendientes))
    except FalloRed:
        return []
    if estados is None:
        return []
    avisos = []
    for vid, yt in pendientes.items():
        st = estados.get(vid) or {}
        subida = st.get("subida")
        yt["privacidad"] = st.get("privacidad") or yt.get("privacidad")
        if subida == "processed":
            yt["verificado"] = "procesado"
            if st.get("privacidad") != "public":
                yt["aviso"] = f"YouTube lo dejó {st.get('privacidad')}, no público"
                avisos.append(f"Short {vid}: {yt['aviso']}")
        elif subida in ("rejected", "failed", "deleted", "no_existe"):
            # «rechazado»: no cuenta como publicado, pero tampoco se vuelve a subir a ciegas (un
            # duplicado o una infracción volverían a rebotar). Queda a la vista para revisarlo.
            yt.update(estado="rechazado", verificado=subida,
                      detalle=f"YouTube: {subida}" + (f" ({st['motivo']})" if st.get("motivo") else ""))
            avisos.append(f"Short {vid}: {yt['detalle']}")
    return avisos


def _portada(pieza: dict, mp4: Path):
    """El cuadro fijo del reel (.jpg al lado del .mp4): volanta, título y foto."""
    for c in (pieza.get("placa"), mp4.with_suffix(".jpg")):
        if c and Path(c).is_file():
            return Path(c)
    return None


def _poner_miniatura(info: dict, pieza: dict, mp4: Path) -> dict:
    """La PORTADA del reel como miniatura del Short (pedido del editor, 27/09/2026).

    Sin esto YouTube elige un cuadro solo, y como la placa final «Seguinos en redes» dura 5
    de los 13 segundos, muchas veces elegía esa: todos los Shorts con la misma miniatura.
    YouTube acepta miniaturas propias en Shorts desde el 24/07/2026 (canales del Programa
    de Socios); por la API no está documentado, pero thumbnails.set contestó 200 en el canal
    de Radio del Centro el 27/09. Cuesta ~50 unidades del cupo general (no el de subidas).

    Si falla, el Short YA está publicado: se anota el aviso y nada más. YT_MINIATURA=0 lo
    apaga."""
    if (os.environ.get("YT_MINIATURA") or "1").strip() == "0":
        return info
    jpg = _portada(pieza, mp4)
    if not jpg:
        info["miniatura"] = "sin portada .jpg: queda la que elige YouTube"
        return info
    try:
        r = _pedir("POST", YT_MINIATURA, _yt_sesion(),
                   params={"videoId": info["id"], "uploadType": "media"},
                   headers={"Content-Type": "image/jpeg"}, content=jpg.read_bytes())
    except (_Cortado, OSError) as e:
        info["miniatura"] = f"no se pudo poner la portada ({e}): queda la que elige YouTube"
        return info
    if r.status_code >= 400:
        info["miniatura"] = (f"YouTube no aceptó la portada ({_yt_error(r, 'miniatura')}): "
                             f"queda la que elige YouTube")
    else:
        info["miniatura"] = "portada del reel"
    return info


def _sin_placa(mp4: Path, destino: Path):
    """El reel sin la placa final, para YouTube (reel_bot.sin_placa_final), o None para
    subir el original. Nunca frena la subida: si algo falla, va el reel entero."""
    if (os.environ.get("YT_SIN_PLACA") or "1").strip() == "0":
        return None
    try:
        from reels import reel_bot as R
        return R.sin_placa_final(mp4, destino)
    except Exception as e:                          # noqa: BLE001 — nunca frena la subida
        print(f"  (YouTube: no se pudo sacar la placa final: {type(e).__name__}: {e}; va el reel entero)")
        return None


# SOLO SHORTS (pedido del editor, 19/10/2026: «no subas a YT videos de más tiempo de lo que permite la
# plataforma para los Shorts, porque se me suben como videos largos»). Un Short dura hasta 3 minutos; desde
# el 18/10 el video del medio va entero, así que uno más largo no va a YouTube (sí a Instagram y Facebook).
YT_SHORT_MAX_SEG = 180


class LargoParaShort(Exception):
    """El video dura más que un Short: no se sube a YouTube. No es una falla."""


def _duracion(mp4) -> float:
    try:
        from reels import reel_bot as R
        return float(R.motor().duration_seconds(Path(mp4)))
    except Exception:                               # noqa: BLE001 — sin medida, manda lo anotado
        return 0.0


def yt_tope_short() -> float:
    try:
        return float(os.environ.get("YT_SHORT_MAX_SEG") or YT_SHORT_MAX_SEG)
    except ValueError:
        return YT_SHORT_MAX_SEG


def largo_para_short(pieza: dict) -> str:
    """El motivo si el reel (sin la placa de cierre, que a YouTube no va) dura más que un Short; "" si no."""
    dur = float((pieza.get("video") or {}).get("duracion") or 0)
    sin_placa = dur - (5 if (os.environ.get("YT_SIN_PLACA") or "1").strip() != "0" else 0)  # la placa: 5 s
    if sin_placa > yt_tope_short():
        return f"dura {sin_placa:.0f} s y un Short llega a {yt_tope_short():.0f} s: no va a YouTube"
    return ""


def publicar_youtube(pieza: dict, mp4: Path, meta: dict = None) -> dict:
    """Sube el Short SIN la placa final «Seguinos en redes» (pedido del editor, 27/09: así
    YouTube no puede elegirla de miniatura; en Facebook e Instagram la placa sigue) y le
    pone la portada del reel como miniatura (ver _poner_miniatura). YT_SIN_PLACA=0 sube
    el reel entero. `meta` (título, descripción…) lo traen las piezas que no son de policiales
    (nacionales/); sin él, se arma con metadatos_youtube(). Más largo que un Short: LargoParaShort."""
    motivo = largo_para_short(pieza)
    if motivo:
        raise LargoParaShort(motivo)
    with tempfile.TemporaryDirectory(prefix="yt_") as t:
        corto = _sin_placa(mp4, Path(t) / mp4.name)
        if _duracion(corto or mp4) > yt_tope_short():         # la medida real del archivo que sube
            raise LargoParaShort(f"el archivo dura {_duracion(corto or mp4):.0f} s: más que un Short")
        info = _subir_youtube(pieza, corto or mp4, meta)
    if corto:
        info["sin_placa"] = True
    return _poner_miniatura(info, pieza, mp4)


def _subir_youtube(pieza: dict, mp4: Path, meta: dict = None) -> dict:
    """videos.insert con subida reanudable: se abre la sesion con los datos del video y
    despues se manda el archivo. El video recien EXISTE cuando termina la subida, asi
    que un corte en el medio se puede retomar sin riesgo de duplicarlo."""
    acceso = _yt_sesion()
    datos = mp4.read_bytes()
    n = len(datos)
    try:
        r = _pedir("POST", YT_UPLOAD, acceso,
                   params={"uploadType": "resumable", "part": "snippet,status"},
                   headers={"Content-Type": "application/json; charset=UTF-8",
                            "X-Upload-Content-Type": "video/mp4",
                            "X-Upload-Content-Length": str(n)},
                   content=json.dumps(meta or metadatos_youtube(pieza)).encode("utf-8"))
    except _Cortado as e:
        raise FalloRed(f"YouTube (inicio): {e}")
    if r.status_code >= 400:
        raise FalloRed(_yt_error(r, "YouTube (inicio)"))
    sesion = r.headers.get("location") or ""
    if not sesion:
        raise FalloRed("YouTube (inicio): no devolvio la direccion de subida")

    desde, incompleto = 0, False
    for intento in range(4):
        if intento:
            _dormir(5 * intento)
            # Antes de mandar de nuevo, preguntar cuanto llego. Puede haber llegado todo
            # y haberse perdido solo la respuesta: ahi el video ya existe.
            try:
                st = _pedir("PUT", sesion, acceso, headers={"Content-Range": f"bytes */{n}"})
            except _Cortado:
                incompleto = False
                continue
            if st.status_code in (200, 201):
                return _yt_listo(st.json())
            if st.status_code != 308:
                raise FalloRed(_yt_error(st, "YouTube (estado de la subida)"))
            incompleto = True
            rango = st.headers.get("range") or ""          # "bytes=0-12345"
            desde = int(rango.rsplit("-", 1)[1]) + 1 if "-" in rango else 0
        cabeza = {"Content-Type": "video/mp4"}
        if desde:
            cabeza["Content-Range"] = f"bytes {desde}-{n - 1}/{n}"
        try:
            up = _pedir("PUT", sesion, acceso, headers=cabeza, content=datos[desde:])
        except _Cortado:
            continue
        if up.status_code in (200, 201):
            return _yt_listo(up.json())
        if up.status_code not in _HTTP_TRANSITORIO + (308,):
            raise FalloRed(_yt_error(up, "YouTube (subida)"))
    if incompleto:
        raise FalloRed("YouTube: la subida quedo incompleta despues de 4 intentos")
    raise SinConfirmar("YouTube: la subida se corto y no se pudo saber si termino")


# =============================================================================
# La tanda
# =============================================================================

def texto_del_posteo(pieza: dict, red: str, url_web: str = "", como_foto: bool = False) -> str:
    texto = (pieza.get("descripcion_tiktok") or "").strip()
    if red in ("facebook", "youtube") and url_web:
        # Pedido del editor (27/09): el posteo de Facebook lleva a la NOTA de la web (y el Short
        # también, desde el 17/10/2026). La
        # línea genérica «📲 Más noticias de X en www…» pasa a ser el link a esta nota;
        # si no estaba, el link va antes de los hashtags.
        linea = f"📲 Nota completa: {url_web}"
        partes = texto.split("\n\n")
        i = next((k for k, p in enumerate(partes) if p.startswith("📲")), None)
        if i is not None:
            partes[i] = linea
        else:
            j = len(partes) - 1 if partes and partes[-1].startswith("#") else len(partes)
            partes.insert(j, linea)
        texto = "\n\n".join(partes)
    # La fuente de la nota y de la foto o el video (21/12/2026, reels/fuente.py): Instagram y Facebook.
    if red in ("instagram", "facebook") and texto and pieza.get("medio"):
        texto = FUENTE.poner(texto, FUENTE.linea(pieza["medio"], FUENTE.imagen_de(pieza, como_foto)))
    if red == "instagram" and len(texto) > MAX_CAPTION_IG:
        texto = texto[:MAX_CAPTION_IG - 1].rstrip() + "…"
    return texto


def _mp4(pieza: dict, carpeta: Path):
    archivo = ((pieza.get("video") or {}).get("archivo") or "")
    if not archivo:
        return None
    p = Path(archivo)
    if p.exists():
        return p
    # La ruta es de la maquina que armo el reel (puede ser una ruta de Windows leida en
    # Linux, o al reves): se busca el mismo archivo al lado del _lote.json.
    p = carpeta / re.split(r"[\\/]", archivo)[-1]
    return p if p.exists() else None


def elegibles(lote: dict, carpeta: Path) -> tuple:
    """(listas, salteadas): las piezas que se pueden publicar y las que no, con el motivo."""
    listas, salteadas = [], []
    for p in lote.get("piezas") or []:
        v = p.get("video") or {}
        motivo = ""
        if not p.get("apto_para_publicar"):
            motivo = "no apta: " + (p.get("por_que_no") or "sin motivo anotado")
        elif v.get("error"):
            motivo = "el video fallo al armarse"
        elif not texto_del_posteo(p, "facebook"):
            motivo = "no tiene texto para el posteo"
        elif not (DURACION_REEL[0] <= float(v.get("duracion") or 0) <= DURACION_REEL[1]):
            motivo = f"dura {v.get('duracion')} s (un reel va de {DURACION_REEL[0]} a {DURACION_REEL[1]})"
        mp4 = None if motivo else _mp4(p, carpeta)
        if not motivo and not mp4:
            motivo = "no esta el .mp4"
        if motivo:
            salteadas.append({"orden": p.get("orden"), "titular": (p.get("guion") or {}).get("titular"),
                              "motivo": motivo})
        else:
            listas.append((p, mp4))

    def _cuando(par):
        return (par[0].get("publicar_en") or "", par[0].get("orden") or 0)
    return sorted(listas, key=_cuando), salteadas


def _clave(pieza: dict) -> str:
    return pieza.get("url_original") or pieza.get("placa") or ""


def sin_repetir(listas: list, ledger: dict, usar_ia: bool = True, previas: list = None) -> tuple:
    """(listas sin los hechos repetidos, salteadas con el motivo). Compara cada pieza contra
    TODO lo publicado en 10 días (`relevamiento.de_publicados`) y contra las piezas anteriores de
    este mismo lote. Una pieza que ya salió en alguna red es nuestra: sigue, para completar las
    redes que le falten."""
    previas = list(RV.de_publicados(RV.cargar_publicados()) if previas is None else previas)
    quedan, salteadas = [], []
    for pieza, mp4 in listas:
        hecho = ledger.get(_clave(pieza)) or {}
        if any(isinstance(v, dict) and v.get("estado") in ("ok", "sin_confirmar") for v in hecho.values()):
            quedan.append((pieza, mp4))
            continue
        ficha = RV.ficha_pieza(pieza)
        rep = RV.repetida(ficha, [p for p in previas if p.get("url") != ficha["url"]], usar_ia=usar_ia)
        if rep:
            salteadas.append({"orden": pieza.get("orden"), "titular": (pieza.get("guion") or {}).get("titular"),
                              "motivo": RV.motivo(rep)})
            continue
        quedan.append((pieza, mp4))
        previas.append(ficha)
    return quedan, salteadas


def cargar_ledger() -> dict:
    if not LEDGER.exists():
        return {}
    try:
        d = json.loads(LEDGER.read_text(encoding="utf-8"))
    except ValueError as e:
        # Con la memoria rota no se sabe que ya salio: publicar igual puede duplicar
        # todo lo del dia. Mejor no publicar y que llegue el aviso.
        raise SystemExit(f"estado/publicados.json esta roto ({e}): no se publica nada.")
    corte = (_ahora() - timedelta(days=DIAS_LEDGER)).isoformat()
    return {k: v for k, v in d.items() if (v.get("ultimo") or "") >= corte}


def guardar_ledger(d: dict):
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    tmp = LEDGER.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(LEDGER)


def faltantes(redes, publicar: bool) -> list:
    if not publicar:
        return []
    falta = []
    if "instagram" in redes:
        falta += [k for k in ("INSTAGRAM_USER_ID", "INSTAGRAM_ACCESS_TOKEN") if not os.environ.get(k)]
        if not _token_github():
            falta.append("GITHUB_TOKEN")
    if "facebook" in redes:
        falta += [k for k in ("FACEBOOK_PAGE_ID", "FACEBOOK_PAGE_ACCESS_TOKEN") if not os.environ.get(k)]
    if "youtube" in redes:
        falta += [k for k in ("YT_TOKEN_JSON", "YT_CHANNEL_ID") if not os.environ.get(k)]
    return falta


def _rechazar_tiktok(redes):
    """Defensa en profundidad: aunque alguien pida TikTok, no sale nada."""
    if "tiktok" in [r.lower() for r in redes] and not TIKTOK_ACTIVO:
        raise ValueError("TikTok esta DESACTIVADO hasta que TikTok apruebe el Direct Post: "
                         "no se publica ni se manda a borradores.")


def tope_youtube() -> int:
    try:
        return max(0, int(os.environ.get("YT_SHORTS_POR_DIA") or YT_SHORTS_POR_DIA_DEFAULT))
    except ValueError:
        return YT_SHORTS_POR_DIA_DEFAULT


def reserva_instagram() -> int:
    try:
        return max(0, int(os.environ.get("IG_RESERVA_BOT") or IG_RESERVA_BOT_DEFAULT))
    except ValueError:
        return IG_RESERVA_BOT_DEFAULT


def _lugar_en_instagram():
    """(libres para policiales, usados, total) en Instagram ahora, o None si no se pudo
    leer. Si no se puede leer se publica igual: el cupo es de 100 y un dia normal usa
    bastante menos; perder reels por un bache de lectura seria peor."""
    uid = os.environ.get("INSTAGRAM_USER_ID", "")
    tok = os.environ.get("INSTAGRAM_ACCESS_TOKEN", "")
    try:
        r = _pedir("GET", f"{GRAPH}/{uid}/content_publishing_limit", tok,
                   params={"fields": "config,quota_usage"})
        d = ((r.json() or {}).get("data") or [{}])[0] if r.status_code < 400 else {}
    except (_Cortado, ValueError, AttributeError, IndexError):
        return None
    usados, total = d.get("quota_usage"), (d.get("config") or {}).get("quota_total")
    if not isinstance(usados, int) or not isinstance(total, int):
        return None
    return total - reserva_instagram() - usados, usados, total


def ig_por_pasada() -> int:
    """Reels de Instagram de esta pasada: IG_POR_PASADA (o la vieja IG_PRUEBA_POR_PASADA) si
    está cargada; si no, 5."""
    fijo = (os.environ.get("IG_POR_PASADA") or os.environ.get("IG_PRUEBA_POR_PASADA") or "").strip()
    if fijo:
        try:
            return max(0, int(fijo))
        except ValueError:
            return IG_POR_PASADA_DEFAULT
    return IG_POR_PASADA_DEFAULT


def _huella_texto(texto: str) -> frozenset:
    return LD._huella({"titulo": texto})


def _huella_pieza(pieza: dict) -> frozenset:
    g = pieza.get("guion") or {}
    return _huella_texto(f"{g.get('titular') or ''} {g.get('bajada') or ''}")


def _mismo_hecho(pieza_h: frozenset, posteo_h: frozenset) -> bool:
    """¿El posteo de Instagram cuenta el mismo hecho que la pieza? Se mide cuánto de la
    pieza (titular + bajada) está contenido en el texto del posteo: un posteo es mucho más
    largo que un titular, así que el Jaccard del ledger daría siempre bajo."""
    if len(pieza_h) < 5 or not posteo_h:
        return False
    return len(pieza_h & posteo_h) / len(pieza_h) >= 0.6


def _recientes_instagram(horas: int = HORAS_INSTAGRAM_RECIENTE) -> list:
    """Huellas de lo publicado en el Instagram de la cuenta en las últimas `horas`: a mano,
    por el bot del diario o por este sistema. Si no se puede leer, lista vacía (no frena)."""
    uid = os.environ.get("INSTAGRAM_USER_ID", "")
    tok = os.environ.get("INSTAGRAM_ACCESS_TOKEN", "")
    desde = _ahora() - timedelta(hours=horas)
    try:
        r = _pedir("GET", f"{GRAPH}/{uid}/media", tok,
                   params={"fields": "caption,timestamp", "limit": 50})
        datos = (r.json() or {}).get("data") or [] if r.status_code < 400 else []
    except (_Cortado, ValueError):
        return []
    huellas = []
    for m in datos:
        try:
            cuando = datetime.strptime((m.get("timestamp") or "")[:19], "%Y-%m-%dT%H:%M:%S")
        except ValueError:
            continue
        if cuando < desde:            # timestamp de Meta en UTC; `desde` es aproximado: sobra
            continue
        # Solo el texto: sin la línea de la fuente, el link ni los hashtags.
        texto = " ".join(l for l in (m.get("caption") or "").splitlines()
                         if l.strip() and not l.lstrip().startswith(("📰", "🎥", "📷", "📲", "#")))
        huellas.append(_huella_texto(texto))
    return huellas


def fb_por_pasada() -> int:
    try:
        return max(0, int(os.environ.get("FB_POR_PASADA") or FB_POR_PASADA_DEFAULT))
    except ValueError:
        return FB_POR_PASADA_DEFAULT


def _reels_facebook(horas: int):
    """[(cuando, texto)] de los reels de la PÁGINA en las últimas `horas` (del bot, a mano o
    nuestros), o None si no se pudo leer."""
    pid = os.environ.get("FACEBOOK_PAGE_ID", "")
    tok = os.environ.get("FACEBOOK_PAGE_ACCESS_TOKEN", "")
    desde = _ahora() - timedelta(hours=horas)     # created_time viene en UTC, como la nube
    url, params, out = f"{GRAPH}/{pid}/video_reels", {"fields": "created_time,description", "limit": 100}, []
    try:
        for _ in range(3):                       # 300 reels alcanzan de sobra para 72 h
            r = _pedir("GET", url, tok, params=params)
            if r.status_code >= 400:
                return None
            d = r.json() or {}
            viejos = False
            for x in d.get("data") or []:
                try:
                    cuando = datetime.strptime((x.get("created_time") or "")[:19], "%Y-%m-%dT%H:%M:%S")
                except ValueError:
                    continue
                if cuando < desde:
                    viejos = True
                    continue
                out.append((cuando, x.get("description") or ""))
            url, params = (d.get("paging") or {}).get("next"), None
            if viejos or not url:
                break
    except (_Cortado, ValueError):
        return None
    return out


def _huella_posteo(texto: str) -> frozenset:
    """Solo el texto del posteo: sin la fuente, el link ni los hashtags."""
    return _huella_texto(" ".join(l for l in (texto or "").splitlines()
                                  if l.strip() and not l.lstrip().startswith(("📰", "🎥", "📷", "📲", "#"))))


# YOUTUBE: antes de subir, lo que YA está en el canal (pedido del editor, 28/09). El 27/09
# salieron repetidos: la misma nota con otra dirección, corridas que perdieron la memoria y
# el mismo hecho contado por otro medio (el temporal de Bragado salió 3 veces). Facebook e
# Instagram ya miraban la cuenta; YouTube no.
HORAS_YOUTUBE_RECIENTE = 72
# Temporales y alertas: un Short por pueblo cada 24 h. Cada medio cuenta la tormenta a su
# manera y el parecido de texto no alcanza (no juntó ninguna de las 3 de Bragado).
HORAS_TEMPORAL = 24
# Un Short ES de clima si lleva los hashtags que les pone guion.HASHTAGS_POR_TIPO. Mirar
# palabras sueltas no sirve: «Bomberos apagaron el fuego en un poste de luz durante el
# temporal» dice «temporal» y es un incendio.
_CLIMA_RE = re.compile(r"#clima\b|#alertameteorologica\b")
# Títulos: dos Shorts con títulos casi iguales son el mismo hecho aunque la bajada cambie
# («Despliegue de seguridad en Lobos deja…» / «…dejó…»). Cuánto del título más corto está
# en el otro: 0,6 en el mismo pueblo. Con OTRO pueblo hace falta mucho más, porque «Robaron
# una moto estacionada en el centro» pasa en todos lados: 0,8 sin contar los nombres de los
# pueblos Y un número en común (la ruta 191, el kilómetro 230), como el auto volcado de la
# ruta 191 que salió como de Salto y de Chacabuco.
TITULO_MISMO_PUEBLO = 0.6
TITULO_OTRO_PUEBLO = 0.8
_PUEBLOS_PLANOS = frozenset(w for n in _LOCALIDADES_NOMBRES.values() for w in re.findall(r"[a-z]+", LD._norm(n))
                            if len(w) >= 4)


def _numeros(texto: str) -> set:
    return set(re.findall(r"\b\d{2,}\b", texto or ""))


def _plano(texto: str) -> str:
    return LD._norm(texto or "")


def _recientes_youtube(horas: int = HORAS_YOUTUBE_RECIENTE) -> list:
    """[{cuando, texto}] de los Shorts del canal (Radio del Centro) de las últimas `horas`:
    nuestros o del bot. Si no se puede leer, lista vacía (no frena la publicación)."""
    desde = _ahora() - timedelta(hours=horas)       # publishedAt viene en UTC, como la nube
    try:
        acceso = _yt_sesion()
        c = _pedir("GET", f"{YT_API}/channels", acceso, params={"part": "contentDetails", "mine": "true"})
        items = (c.json() or {}).get("items") or [] if c.status_code < 400 else []
        subidos = ((items[0].get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads") \
            if items else None
        if not subidos:
            return []
        out, params = [], {"part": "snippet", "playlistId": subidos, "maxResults": 50}
        for _ in range(4):                          # 200 Shorts alcanzan para 72 h
            r = _pedir("GET", f"{YT_API}/playlistItems", acceso, params=params)
            if r.status_code >= 400:
                break
            d = r.json() or {}
            viejos = False
            for it in d.get("items") or []:
                s = it.get("snippet") or {}
                try:
                    cuando = datetime.strptime((s.get("publishedAt") or "")[:19], "%Y-%m-%dT%H:%M:%S")
                except ValueError:
                    continue
                if cuando < desde:
                    viejos = True
                    continue
                out.append({"cuando": cuando, "texto": f"{s.get('title') or ''}\n{s.get('description') or ''}"})
            if viejos or not d.get("nextPageToken"):
                break
            params = dict(params, pageToken=d["nextPageToken"])
        return out
    except (FalloRed, _Cortado, ValueError, KeyError, IndexError, AttributeError):
        return []


def _ya_en_youtube(pieza: dict, recientes: list) -> str:
    """El motivo si el hecho de la pieza ya tiene Short en el canal; "" si no."""
    pueblo = _pueblo(pieza.get("localidad_hecho") or pieza.get("localidad") or "")
    # Palabra entera: si no, «Salto» aparece adentro de «asalto».
    nombre = re.compile(rf"\b{re.escape(_plano(pueblo))}\b") if pueblo else None

    h = _huella_pieza(pieza)
    titulo = metadatos_youtube(pieza)["snippet"]["title"]
    th = _huella_texto(titulo)
    for r in recientes:
        if _mismo_hecho(h, _huella_posteo(r["texto"])):
            return "ese hecho ya está en el canal de YouTube"
        otro = r["texto"].split("\n", 1)[0]
        oh = _huella_texto(otro)
        if nombre and nombre.search(_plano(otro)):              # el mismo pueblo
            a, b, umbral = th, oh, TITULO_MISMO_PUEBLO
        elif _numeros(titulo) & _numeros(otro):                 # otro pueblo, mismo número
            a, b, umbral = th - _PUEBLOS_PLANOS, oh - _PUEBLOS_PLANOS, TITULO_OTRO_PUEBLO
        else:
            continue
        if len(a) >= 4 and len(b) >= 4 and len(a & b) / min(len(a), len(b)) >= umbral:
            return f"ese hecho ya está en el canal de YouTube («{otro[:60]}»)"
    if pieza.get("tipo") == "alerta_meteorologica" and nombre:
        corte = _ahora() - timedelta(hours=HORAS_TEMPORAL)
        for r in recientes:
            texto = _plano(r["texto"])
            if r["cuando"] >= corte and nombre.search(texto) and _CLIMA_RE.search(texto):
                return (f"ya hay un Short del temporal o la alerta de {pueblo} en las últimas "
                        f"{HORAS_TEMPORAL} h")
    return ""


def _elegir_por_viral(listas: list, ledger: dict, red: str, n: int, recientes: list,
                      donde: str, por: str = "frescura") -> tuple:
    """(claves elegidas, {clave: motivo}) para `red`, salteando los hechos que ya están en la
    cuenta. `por="viral"` (Facebook desde el 03/10, Instagram desde el 10/10): las `n` con MÁS
    POTENCIAL DE VIRALIZACIÓN según la IA; la cercanía y el video suman, y la hora solo
    desempata. `por="frescura"` (lo que usaba Instagram hasta el 10/10): las `n` MÁS NUEVAS de
    la pasada (viral y cercanía desempatan entre notas de minutos, ver reels/frescura.py)."""
    candidatas = [p for p, _ in listas
                  if ((ledger.get(_clave(p)) or {}).get(red) or {}).get("estado")
                  not in ("ok", "sin_confirmar")]
    motivos, validas = {}, []
    for pieza in candidatas:
        clave = _clave(pieza)
        h = _huella_pieza(pieza)
        if any(_mismo_hecho(h, r) for r in recientes):
            motivos[clave] = f"ese hecho ya está en {donde}"
            continue
        validas.append(pieza)
    # Pedidos del editor del 27/09, en este orden de peso: la noticia DEL MOMENTO
    # (reels/frescura.py), el VIDEO del medio por sobre la foto (BONO_VIDEO), la cercanía a
    # Chivilcoy (reels/cercania.py) y el viral de la IA.
    edad = {id(p): h for p, h in zip(validas, FR.edades(validas))}

    def video(p):
        # El reel de DECLARACIÓN (audio con quien habla, 10/10/2026) cuenta como video: también
        # retiene más que una foto quieta.
        return BONO_VIDEO if (p.get("tenia_video") or p.get("declaracion")) else 0

    def puntos(p):
        castigo = FR.PUNTOS_POR_HORA * edad[id(p)] if por == "frescura" else 0
        return (p.get("viral") or 5) + CER.bono_pieza(p) + video(p) - castigo

    validas.sort(key=lambda p: (puntos(p), -edad[id(p)], p.get("puntaje") or 0), reverse=True)
    elegidas = {_clave(p) for p in validas[:n]}
    for p in validas[n:]:
        extra = CER.bono_pieza(p)
        detalle = (f"viral {p.get('viral') or 5}/10" + (f" +{extra} por cercanía" if extra else "")
                   + (f" +{video(p)} por video" if video(p) else ""))
        motivos[_clave(p)] = (
            f"no está entre las {n} de la pasada: van las más nuevas "
            f"(esta, {FR.hace(edad[id(p)])}; {detalle})" if por == "frescura" else
            f"no está entre las {n} más virales de la pasada (esta: {detalle})")
    return elegidas, motivos


def _hay_candidatas(listas: list, ledger: dict, red: str) -> bool:
    return any(((ledger.get(_clave(p)) or {}).get(red) or {}).get("estado") not in ("ok", "sin_confirmar")
               for p, _ in listas)


def elegir_facebook(listas: list, ledger: dict, publicar: bool) -> tuple:
    """Facebook: las FB_POR_PASADA con más potencial de viralización (pedido del editor,
    03/10), no las más nuevas como Instagram. Ver FB_TOPE_REELS arriba."""
    n = fb_por_pasada()
    recientes = []
    if publicar and n and _hay_candidatas(listas, ledger, "facebook"):
        recientes = [_huella_posteo(t) for _, t in (_reels_facebook(HORAS_INSTAGRAM_RECIENTE) or [])]
    return _elegir_por_viral(listas, ledger, "facebook", n, recientes, "la página de Facebook",
                             por="viral")


def _lugar_en_facebook():
    """(reels de la página en 24 h, techo para policiales) o None si no se pudo leer."""
    reels = _reels_facebook(24)
    if reels is None:
        return None
    return len(reels), FB_TOPE_REELS - FB_MARGEN_BOT


def elegir_instagram(listas: list, ledger: dict, publicar: bool) -> tuple:
    """(claves elegidas, {clave: motivo} de las que no van) para Instagram en esta pasada."""
    n = ig_por_pasada()
    # Se lee la cuenta solo si hay algo que decidir (y nunca simulando).
    recientes = (_recientes_instagram() if (publicar and n and _hay_candidatas(listas, ledger, "instagram"))
                 else [])
    # Por VIRALIDAD, como Facebook (pedido del editor, 10/10: «los reels con mejor proyección
    # de viralidad posible»). Hasta entonces, Instagram elegía por frescura.
    return _elegir_por_viral(listas, ledger, "instagram", n, recientes, "el Instagram de la cuenta",
                             por="viral")


def _youtube_de_hoy(ledger: dict) -> int:
    """Shorts de policiales ya subidos hoy (cuentan tambien los sin confirmar: pudieron
    haber gastado cupo)."""
    hoy = _ahora().date().isoformat()
    return sum(1 for e in ledger.values()
               if (e.get("youtube") or {}).get("estado") in ("ok", "sin_confirmar")
               and (e["youtube"].get("cuando") or "").startswith(hoy))


def _hora(texto):
    try:
        return datetime.fromisoformat(texto) if texto else None
    except ValueError:
        return None


def _turno(pieza: dict, ultimo) -> datetime:
    """A que hora sale esta pieza: ya mismo la primera, y cada una a MINUTOS_ENTRE_POSTEOS de la
    anterior. La hora agendada por el flujo ya no manda (13/10/2026): con 30 minutos y solo las
    mejores de la pasada, la agenda de la tanda entera dejaba huecos de las que no salen."""
    hora = _ahora()
    if ultimo:
        hora = max(hora, ultimo + timedelta(minutes=MINUTOS_ENTRE_POSTEOS))
    return hora


# Las pasadas de policiales, en hora argentina (cron-job.org, ver .github/workflows/reels.yml). Una
# pasada termina de publicar antes de que arranque la siguiente: si no, se pisan (la segunda queda
# en fila) y salen dos reels juntos.
PASADAS_AR = CUPO.PASADAS_AR      # vive en reels/cupo.py desde el 17/10/2026 (la usa también la auditoría)
MARGEN_PASADA_MIN = 10       # la última sale al menos 10 minutos antes de la pasada siguiente
# Hechos policiales por pasada, sumando todas las redes: 3 desde el 17/10/2026 (antes 6). Es el
# cupo GLOBAL de reels/cupo.py (variable MAX_POLICE_REELS_PER_PASS); acá se acota además por lo
# que entra a 30 minutos antes de la pasada siguiente.


# Lo más que dura una pasada (25/10/2026). Con una sola corrida por día (18:30), «hasta la pasada
# siguiente» era el día siguiente: el 24/10 la corrida publicó los 5 de 19 a 21 y se quedó esperando el
# intercalado hasta que GitHub la cortó a las 5 h («timed out after 300 minutes»). Ahora cierra a las
# 18:30 + 3 h = 21:30 (el último turno es a las 21:00). Con pasadas cada 3 h o menos no cambia nada.
# 01/11/2026: con 6 reels el último va a las 21:30 → la pasada cierra a las 22:00 (18:30 + 3 h 30).
# 18/11/2026: corrida a las 22:30, 6 cada 15 min de 23:00 a 00:15 → cierra a las 00:30 (22:30 + 2 h).
# 31/12/2026: corrida a las 23:30, 5 cada 30 min de 00:00 a 02:00 → cierra a las 02:15 (23:30 + 2 h 45).
VENTANA_PASADA_MIN = 165


def cierre_de_la_pasada(ahora_ar: datetime = None) -> datetime:
    """Hasta cuándo puede publicar la pasada en curso: MARGEN_PASADA_MIN antes de la siguiente, y nunca
    más de VENTANA_PASADA_MIN después de su propio horario."""
    ahora = ahora_ar or _hora_ar()
    proxima = min(c for c in CUPO.inicios(ahora, (0, 1), PASADAS_AR) if c > ahora + timedelta(minutes=20))
    # La pasada en curso es la que viene justo antes de `proxima` (a 20 minutos de una pasada ya se la
    # cuenta como la actual, igual que `proxima`).
    inicio = max(c for c in CUPO.inicios(ahora, (-1, 0, 1), PASADAS_AR) if c < proxima)
    return min(proxima - timedelta(minutes=MARGEN_PASADA_MIN), inicio + timedelta(minutes=VENTANA_PASADA_MIN))


def lugares_en_la_pasada(ahora_ar: datetime = None) -> int:
    """Cuántas piezas entran en esta pasada a MINUTOS_ENTRE_POSTEOS: la primera ya, y las demás
    hasta el cierre de la pasada (cierre_de_la_pasada). Entre 1 y el cupo de la pasada."""
    ahora = ahora_ar or _hora_ar()
    libres = (cierre_de_la_pasada(ahora) - ahora).total_seconds() / 60
    return max(1, min(CUPO.maximo() or 1, int(libres // MINUTOS_ENTRE_POSTEOS) + 1))


def _falta(p: dict, ledger: dict) -> bool:
    hecho = ledger.get(_clave(p)) or {}
    return any((hecho.get(r) or {}).get("estado") not in ("ok", "sin_confirmar", "rechazado")
               for r in ("instagram", "facebook", "youtube"))


# 01/11/2026 («priorizá los que tengan videos hasta 1 minuto y medio»): el reel con el video del medio de
# hasta VIDEO_CORTO_SEG pasa adelante de uno con video más largo, y ese, de uno con foto.
VIDEO_CORTO_SEG = 90


def video_corto_seg() -> float:
    try:
        return float(os.environ.get("POL_VIDEO_CORTO_SEG") or VIDEO_CORTO_SEG)
    except ValueError:
        return VIDEO_CORTO_SEG


def nivel_video(p: dict) -> int:
    """2 = video del medio de hasta 1 minuto y medio (o declaración con audio), 1 = video más largo (o
    de duración desconocida, lotes de antes del 01/11), 0 = foto."""
    if p.get("declaracion"):
        return 2
    if not p.get("tenia_video"):
        return 0
    seg = float(p.get("video_seg") or 0)
    return 2 if 0 < seg <= video_corto_seg() else 1


def localidad_de(p: dict) -> str:
    """La localidad del HECHO, para repartir: la de la geografía, si no la que dijo la IA, si no la del medio."""
    return ((p.get("geo") or {}).get("nombre") or p.get("localidad_hecho") or p.get("localidad") or "").strip().lower()


# 31/12/2026 («que cada carrusel sea de un lugar distinto»): primero, uno por lugar. Si esa noche hay menos lugares que
# turnos (pasa casi siempre), se completa con un SEGUNDO hecho de un lugar ya usado y no más. POL_POR_LUGAR=1: solo uno.
POR_LUGAR_DEFAULT = 2


def por_lugar() -> int:
    try:
        return max(1, int(os.environ.get("POL_POR_LUGAR") or POR_LUGAR_DEFAULT))
    except ValueError:
        return POR_LUGAR_DEFAULT


def solo_las_que_entran(listas: list, ledger: dict, n: int, preferidas: set,
                        reservadas: frozenset = frozenset()) -> tuple:
    """(las `n` piezas de la pasada, salteadas).

    01/11/2026 (pedido del editor: «una sola corrida, 6 reels cada media hora, priorizá los que tengan videos
    hasta 1 minuto y medio y siempre tiene que ser el mejor de cada localidad cercana a Chivilcoy; si en
    alguna localidad no hay, podés repetir de otra pero que sea otra noticia»):
    - el orden de calidad: las `preferidas` (si alguien las pasa), el VIDEO corto (`nivel_video`), el viral
      de la IA y, a igual viral, la más cercana a Chivilcoy;
    - primera vuelta: la MEJOR de cada localidad, de a una por localidad;
    - segunda vuelta, solo si sobran lugares: la siguiente mejor de una localidad ya usada (otra noticia: el
      mismo hecho contado dos veces ya lo frenaron el relevamiento y la memoria).
    31/12/2026: con la ESCALA (reels/escala.py) manda la subcategoría del hecho —en la elección y en el orden de
    salida, del asesinato al robo—, y no hay más de por_lugar() hechos de un mismo lugar ni dos seguidos si queda otro.
    Con POL_ESCALA=0 salen en el orden de la pasada (la más nueva primero). Una pieza que ya salió en todas
    sus redes no ocupa lugar, y una que esta misma pasada ya había reservado (corrida repetida) entra sin
    ocupar uno nuevo y cuenta su localidad como usada."""
    def falta(p):
        return _falta(p, ledger)
    ya = [(i, p) for i, (p, _m) in enumerate(listas) if falta(p) and _clave(p) in reservadas]
    pendientes = [(i, p) for i, (p, _m) in enumerate(listas) if falta(p) and _clave(p) not in reservadas]
    escala = ESC.activa()
    rango = sorted(pendientes, key=lambda x: (_clave(x[1]) in preferidas,
                                              ESC.puntos(ESC.de_pieza(x[1])) if escala else 0,
                                              nivel_video(x[1]),
                                              x[1].get("viral") or 5,
                                              (x[1].get("geo") or {}).get("proximidad") or 0,
                                              -x[0]), reverse=True)
    usadas = {localidad_de(p) for _i, p in ya}
    cuenta = {}                                            # hechos por lugar en la pasada
    for _i, p in ya:
        cuenta[localidad_de(p)] = cuenta.get(localidad_de(p), 0) + 1
    # Los de esta pasada que ya salieron en todas sus redes (corrida repetida) también ocupan su lugar.
    for p, _m in listas:
        if not falta(p) and _clave(p) in reservadas:
            usadas.add(localidad_de(p))
            cuenta[localidad_de(p)] = cuenta.get(localidad_de(p), 0) + 1
    elegidas = []
    for i, p in rango:                                     # primera vuelta: una por localidad
        if len(elegidas) >= max(0, n):
            break
        loc = localidad_de(p)
        if loc and loc in usadas:
            continue
        usadas.add(loc)
        cuenta[loc] = cuenta.get(loc, 0) + 1
        elegidas.append(i)
    for i, p in rango:                                     # segunda vuelta: completar con otra noticia
        if len(elegidas) >= max(0, n):
            break
        loc = localidad_de(p)
        if i in elegidas or (escala and loc and cuenta.get(loc, 0) >= por_lugar()):
            continue
        cuenta[loc] = cuenta.get(loc, 0) + 1
        elegidas.append(i)
    entran = {i for i, _p in ya} | set(elegidas)
    quedan, salteadas = [], []
    for i, (p, m) in enumerate(listas):
        if i in entran or not falta(p):
            quedan.append((p, m))
        else:
            salteadas.append({"orden": p.get("orden"), "titular": (p.get("guion") or {}).get("titular"),
                              "motivo": f"no entra en la pasada: como mucho {CUPO.maximo()} hechos "
                                        f"policiales por pasada, un reel cada {MINUTOS_ENTRE_POSTEOS} "
                                        f"minutos ({max(0, n)} lugares libres)"
                                        + (f" y {por_lugar()} por lugar" if escala else "")})
    if escala:
        puesto = {i: k for k, (i, _p) in enumerate(rango)}
        indice = {id(p): i for i, (p, _m) in enumerate(listas)}
        salen = sorted([x for x in quedan if falta(x[0])], key=lambda x: (
            -ESC.puntos(ESC.de_pieza(x[0])), puesto.get(indice[id(x[0])], -1)))
        salen = ESC.en_orden([(0, x) for x in salen], lambda x: localidad_de(x[0]))
        quedan = [x for x in quedan if not falta(x[0])] + salen
    return quedan, salteadas


def fuera_del_radio(listas: list) -> tuple:
    """(listas dentro del radio de 100 km, salteadas). Segundo control antes de publicar
    (reels/geografia.py): el primero lo hizo el flujo al armar, pero un lote viejo o un cambio de
    radio no tienen que colarse. Nunca hay excepción por gravedad o viralidad."""
    quedan, salteadas = [], []
    for pieza, mp4 in listas:
        geo = GEO.evaluar_pieza(pieza)
        pieza["geo"] = geo
        if geo["elegible"]:
            quedan.append((pieza, mp4))
        else:
            salteadas.append({"orden": pieza.get("orden"), "titular": (pieza.get("guion") or {}).get("titular"),
                              "motivo": geo["motivo"], "geografia": geo["estado"]})
    return quedan, salteadas


# ─────────────────────────────────────────────────────────────────────────────
# INTERCALADO EN CADA CUENTA (17/10/2026, reels/intercalado.py)
# ─────────────────────────────────────────────────────────────────────────────
ESPERA_INTERCALADO_MIN = 10      # cada cuánto se vuelve a mirar la cuenta al final de la pasada
ULTIMOS_POSTEOS = 5


def _ultimos_posteos(red: str):
    """Lo último publicado en la cuenta (cualquier origen): [{id, cuando, texto, adjuntos}] o None."""
    try:
        if red == "instagram":
            r = _pedir("GET", f"{GRAPH}/{os.environ.get('INSTAGRAM_USER_ID', '')}/media",
                       os.environ.get("INSTAGRAM_ACCESS_TOKEN", ""),
                       params={"fields": "id,timestamp,caption", "limit": ULTIMOS_POSTEOS})
            if r.status_code >= 400:
                return None
            return [{"id": m.get("id"), "cuando": INT.cuando_local(m.get("timestamp")),
                     "texto": m.get("caption") or ""} for m in (r.json() or {}).get("data") or []]
        r = _pedir("GET", f"{GRAPH}/{os.environ.get('FACEBOOK_PAGE_ID', '')}/published_posts",
                   os.environ.get("FACEBOOK_PAGE_ACCESS_TOKEN", ""),
                   params={"fields": "id,created_time,message,attachments{target{id}}",
                           "limit": ULTIMOS_POSTEOS})
        if r.status_code >= 400:
            return None
        return [{"id": p.get("id"), "cuando": INT.cuando_local(p.get("created_time")),
                 "texto": p.get("message") or "",
                 "adjuntos": [((a.get("target") or {}).get("id"))
                              for a in ((p.get("attachments") or {}).get("data") or [])]}
                for p in (r.json() or {}).get("data") or []]
    except (_Cortado, ValueError, AttributeError):
        return None


def intercalado_libre(red: str, ledger: dict) -> tuple:
    """(se puede subir un policial a esa cuenta ya, motivo)."""
    if not INT.activo():
        return True, ""
    return INT.libre(red, _ultimos_posteos(red), ledger)


def _peso_espera(turno: dict) -> float:
    return INT.peso(turno["pieza"], CER.bono_pieza(turno["pieza"]))


def _publicar_red(red: str, pieza: dict, mp4: Path, carpeta: Path, url_web: str) -> dict:
    global _ig_sin_prueba
    if red == "ig_prueba":
        # A la fila (12/11/2026): lo publica la corrida de los reels de prueba, de a uno cada 30 minutos.
        res = _intentar(dejar_reel_prueba_instagram, pieza, mp4, f"{carpeta.name}_{mp4.name}")
        if res.get("estado") == "ok":
            res["estado"] = "pendiente"
        return res
    if red == "instagram":
        if pol_ig_prueba():
            res = _intentar(publicar_reel_prueba_instagram, pieza, mp4, f"{carpeta.name}_{mp4.name}")
            if res.get("estado") == "ok":
                res["formato"] = "reel de prueba"
        else:
            res = _intentar(publicar_instagram, pieza, mp4, f"{carpeta.name}_{mp4.name}")
        if res.get("estado") == "fallo" and _es_tope_de_prueba(res.get("detalle")):
            _ig_sin_prueba = True
            res = {"estado": "cupo", "detalle": "Instagram no acepta más reels de prueba por hoy (tope de la API)"}
        return res
    if va_como_link(pieza, mp4, url_web):
        return _intentar(publicar_nota_facebook, pieza, mp4, url_web)
    if va_como_foto(pieza, mp4):
        return _intentar(publicar_foto_facebook, pieza, mp4, url_web)
    return _intentar(publicar_facebook, pieza, mp4, url_web)


def _anotar(ledger: dict, pieza: dict, red: str, res: dict, pid: str):
    """La publicación en la memoria, después de CADA red: un corte no borra lo hecho."""
    g = pieza.get("guion") or {}
    res["cuando"] = _ahora().isoformat(timespec="seconds")
    e = ledger.setdefault(_clave(pieza), {"titular": g.get("titular"),
                                          "localidad": _pueblo(pieza.get("localidad") or "")})
    # Lo que el relevamiento compara la próxima vez (reels/relevamiento.py).
    geo = pieza.get("geo") or {}
    for k, v in (("bajada", g.get("bajada")), ("localidad_hecho", pieza.get("localidad_hecho")),
                 ("titulo_medio", pieza.get("titulo_medio")),
                 # Para auditar el radio y el cupo (17/10/2026).
                 ("distancia_km", geo.get("distancia_km")), ("precision_lugar", geo.get("precision")),
                 ("lugar_hecho", geo.get("nombre")), ("pasada", pid)):
        if v or v == 0:              # 0 km = Chivilcoy, que también se anota
            e.setdefault(k, v)
    e[red] = res
    e["ultimo"] = res["cuando"]
    guardar_ledger(ledger)


def _publicar_esperado(red: str, turno: dict, carpeta: Path, ledger: dict, pid: str):
    """Sube a `red` un reel que esperaba otra temática, y lo deja en su fila del informe."""
    pieza = turno["pieza"]
    print(f"\n#{pieza.get('orden')} {_ahora():%H:%M} · {NOMBRE_RED[red]}, después de otra temática — "
          f"{(pieza.get('guion') or {}).get('titular')}")
    res = _publicar_red(red, pieza, turno["mp4"], carpeta, turno["url_web"])
    res["intercalado"] = "esperó otra temática"
    turno["fila"][red] = res
    _mostrar(red, res)
    if res.get("estado") != "cupo":
        _anotar(ledger, pieza, red, res, pid)


def _minutos_hasta_el_cierre() -> float:
    """Minutos hasta el cierre de la pasada (cierre_de_la_pasada)."""
    ahora = _hora_ar()
    return (cierre_de_la_pasada(ahora) - ahora).total_seconds() / 60


def _esperar_intercalado(en_espera: dict, carpeta: Path, ledger: dict, pid: str):
    limite = _ahora() + timedelta(minutes=_minutos_hasta_el_cierre())
    cuantos = sum(len(v) for v in en_espera.values())
    print(f"\n{cuantos} reel(s) esperan otra temática en su cuenta; se mira cada "
          f"{ESPERA_INTERCALADO_MIN} min hasta las {limite:%H:%M}")
    while any(en_espera.values()) and _ahora() + timedelta(minutes=ESPERA_INTERCALADO_MIN) <= limite:
        _dormir(ESPERA_INTERCALADO_MIN * 60)
        for red in INT.REDES:
            if not en_espera[red]:
                continue
            _ids, ultima = INT.propios(ledger, red)
            if ultima and _ahora() - ultima < timedelta(minutes=MINUTOS_ENTRE_POSTEOS):
                continue                 # un reel cada 30 minutos en cada red, también acá
            if not intercalado_libre(red, ledger)[0]:
                continue
            mejor = max(en_espera[red], key=_peso_espera)
            en_espera[red].remove(mejor)
            _publicar_esperado(red, mejor, carpeta, ledger, pid)
    for red, lista in en_espera.items():
        for turno in lista:
            turno["fila"][red] = {"estado": "omitida", "detalle":
                                  f"intercalado: no salió otra temática en {NOMBRE_RED[red]} "
                                  f"antes de la pasada siguiente"}
            print(f"  #{turno['pieza'].get('orden')} {NOMBRE_RED[red]}: {turno['fila'][red]['detalle']}")


def _auditar_publicacion(informe: dict, listas: list, pid: str):
    """La publicación de la pasada en estado/auditoria.json (panel editorial, 17/10/2026)."""
    from reels import auditoria as AU
    geo = {p.get("orden"): (p.get("geo") or {}) for p, _ in listas}
    redes = ("youtube", "web", "facebook", "fb_youtube", "instagram", "ig_prueba")
    try:
        AU.anotar("publicacion", {
            "maximo": CUPO.maximo(), "reservadas": (informe.get("pasada") or {}).get("reservadas"),
            "piezas": [{"orden": f.get("orden"), "titular": f.get("titular"), "localidad": f.get("localidad"),
                        "km": geo.get(f.get("orden"), {}).get("distancia_km"), "hora": f.get("hora"),
                        "destinos": {r: {"estado": (f.get(r) or {}).get("estado"),
                                         "detalle": str((f.get(r) or {}).get("detalle") or "")[:140],
                                         "url": (f.get(r) or {}).get("url") or ""}
                                     for r in redes if f.get(r)}}
                       for f in informe.get("piezas") or []],
            "salteadas": [{"titular": x.get("titular"), "motivo": x.get("motivo")}
                          for x in informe.get("salteadas") or []],
            "buzon_x_tiktok": (informe.get("distribuidor") or {}).get("buzon"),
        }, pid=pid)
    except OSError as e:                      # la auditoría nunca frena la pasada
        print(f"(auditoría: no se pudo anotar: {e})")


def _intentar(fn, *args) -> dict:
    """Una red nunca tumba a la otra: cualquier error queda anotado y se sigue."""
    try:
        return {"estado": "ok", **fn(*args)}
    except SinConfirmar as e:
        return {"estado": "sin_confirmar", "detalle": _tapar(e)}
    except SinCupoYouTube as e:
        return {"estado": "fallo", "detalle": _tapar(e), "sin_cupo": True}
    except LargoParaShort as e:               # no es una falla: no es un Short
        return {"estado": "omitida", "detalle": str(e)}
    except FalloRed as e:
        return {"estado": "fallo", "detalle": _tapar(e)}
    except Exception as e:                    # un error de programacion tampoco
        return {"estado": "fallo", "detalle": _tapar(f"{type(e).__name__}: {e}")}


def _paso_web(pieza: dict, mp4: Path, carpeta: Path, fila: dict, hecho: dict,
              publicar: bool) -> dict:
    """La nota de la web (reels/web.py), con el Short adentro si YouTube ya salió."""
    if not publicar:
        return {"estado": "simulado", "titulo": (pieza.get("web") or {}).get("titulo"),
                "url": WEB.link(WEB.slug_de(pieza))}
    yt = fila.get("youtube") if (fila.get("youtube") or {}).get("estado") == "ok" else hecho.get("youtube")
    yt_id = (yt or {}).get("id") if (yt or {}).get("estado") == "ok" else ""

    def respaldo():
        # Si la foto del medio no se deja importar, va el cuadro del reel (vertical, con marca).
        jpg = mp4.with_suffix(".jpg") if mp4 else None
        return subir_a_release(jpg, f"{carpeta.name}_{jpg.name}") if jpg and jpg.exists() else ""

    return _intentar(WEB.publicar, lambda m, u, **kw: _pedir(m, u, "", **kw), pieza, yt_id or "",
                     respaldo)


def _simular(red: str, pieza: dict, mp4: Path, url_web: str = "") -> dict:
    """Todo lo que se puede verificar sin publicar."""
    texto = texto_del_posteo(pieza, "instagram" if red == "ig_prueba" else red, url_web)
    info = {"estado": "simulado", "kb": round(mp4.stat().st_size / 1024), "caracteres": len(texto)}
    if red == "facebook" and va_como_link(pieza, mp4, url_web):
        info.update(formato="link", link=link_para_facebook(url_web), texto=texto_link_nota(pieza))
    elif red == "facebook" and va_como_foto(pieza, mp4):
        info.update(formato="foto")
    if red in ("instagram", "ig_prueba"):
        de_prueba = red == "ig_prueba" or pol_ig_prueba()
        params = IG.contenedor_reel("https://ejemplo.invalid/reel.mp4", texto, prueba=True if de_prueba else None)
        if red == "instagram" and pol_ig_prueba():
            info["formato"] = "reel de prueba"
        info["prueba"] = json.loads(params.get("trial_params") or "null")
    elif red == "youtube":
        info["titulo"] = metadatos_youtube(pieza)["snippet"]["title"]
    return info


def publicar_lote(carpeta: Path, redes=REDES, publicar: bool = False) -> dict:
    global _yt_acceso, _yt_sin_cupo, _ig_sin_prueba
    _rechazar_tiktok(redes)
    # Y cualquier otra red que no este implementada, tambien antes de tocar nada.
    raras = [r for r in redes if r not in REDES]
    if raras:
        raise ValueError(f"redes desconocidas: {', '.join(raras)} (van: {', '.join(REDES)})")
    lote = json.loads((carpeta / "_lote.json").read_text(encoding="utf-8"))
    listas, salteadas = elegibles(lote, carpeta)
    ledger = cargar_ledger()
    # Los Shorts de las pasadas anteriores: ¿YouTube los terminó de procesar? (17/10/2026)
    if publicar and "youtube" in redes:
        antes = json.dumps(ledger, sort_keys=True, default=str)
        for aviso in verificar_shorts(ledger):
            print(f"  ⚠ {aviso}")
        if json.dumps(ledger, sort_keys=True, default=str) != antes:
            guardar_ledger(ledger)
    # El RELEVAMIENTO (12/10/2026): un hecho que ya salió —contado por otro medio, con otras
    # palabras— no se vuelve a subir a NINGUNA red. Se decide antes de repartir los cupos.
    # Radio de 100 km desde Chivilcoy (17/10/2026): antes que nada, porque lo lejano no compite.
    listas, lejos = fuera_del_radio(listas)
    salteadas += lejos
    listas, repetidas = sin_repetir(listas, ledger, usar_ia=publicar)
    salteadas += repetidas
    informe = {"lote": carpeta.name, "modo": "publicar" if publicar else "simulacion",
               "redes": list(redes), "piezas": [], "salteadas": salteadas}
    _yt_acceso, _yt_sin_cupo, _ig_sin_prueba = "", False, False
    yt_tope, yt_hoy, yt_pasada = tope_youtube(), _youtube_de_hoy(ledger), 0

    modo = "PUBLICANDO" if publicar else "SIMULACION — no se toca ninguna red"
    print(f"=== {modo} · lote {carpeta.name} · {len(listas)} pieza(s) · {', '.join(redes)} ===")
    if "youtube" in redes:
        print(f"  YouTube: tope {yt_tope} Short(s) por dia, ya subidos hoy {yt_hoy}")
    for s in salteadas:
        print(f"  salteada #{s['orden']}: {s['motivo']}")

    # La nota de la web va con Facebook (es para su link). Sin credenciales de Wix no se
    # frena la pasada: sale el reel igual, con el link general del diario.
    # La web acompaña a YouTube y a Facebook (03/10): sale si la pasada publica en alguna.
    web_on = WEB.activa() and ("facebook" in redes or "youtube" in redes)
    if web_on and publicar and WEB.faltantes():
        print(f"  Web: faltan {', '.join(WEB.faltantes())}: esta pasada sale sin notas en la web")
        web_on = False
    if web_on:
        informe["redes"].append("web")
    # El Short como enlace en Facebook, para las piezas que no van como reel (03/10).
    fb_link_on = fb_youtube_activo() and "facebook" in redes and "youtube" in redes
    if fb_link_on:
        informe["redes"].append("fb_youtube")
    # El reel de PRUEBA en Instagram (10/11/2026): hasta IG_PRUEBA_POLICIALES por noche.
    ig_prueba_tope = ig_prueba_policiales() if "instagram" in redes and not pol_ig_prueba() else 0
    ig_prueba_hechos = _ig_prueba_recientes(ledger) if ig_prueba_tope else 0
    if ig_prueba_tope:
        informe["redes"].append("ig_prueba")
        print(f"  Instagram (reel de prueba, solo con video): hasta {ig_prueba_tope} a la fila por noche, "
              f"ya van {ig_prueba_hechos}")
    # Un reel cada 30 minutos en cada red (13/10/2026): entra lo que cabe hasta la pasada siguiente.
    # Y como mucho 3 hechos por pasada entre TODAS las redes (reels/cupo.py, 17/10/2026). La pasada es
    # el horario: una corrida repetida (respaldo, a mano) comparte los lugares que ya se reservaron.
    pid = CUPO.pasada_id(PASADAS_AR, _hora_ar())
    reservadas = set(CUPO.reservadas(pid))
    lugares = min(lugares_en_la_pasada(), CUPO.libres(pid))
    # LA FILA de 15 minutos con nacionales (18/10/2026, reels/turnos.py): los policiales toman turnos
    # repartidos en la pasada, nunca dos seguidos. Cuántos entran lo dice la fila, no los 30 minutos.
    fila_turnos = None
    if TURNOS.activa():
        remota = publicar and os.environ.get("GITHUB_ACTIONS") == "true"
        fila_turnos = TURNOS.Fila(pid, token=None if remota else "")
        lugares = min(CUPO.libres(pid), len(TURNOS.plan_policiales(fila_turnos, CUPO.maximo(), _hora_ar())))
    # 01/11/2026: primero se eligen las que entran en la pasada (la mejor de cada localidad, las de video
    # corto adelante) y DESPUÉS Instagram y Facebook eligen entre esas. Antes Instagram y Facebook elegían
    # primero las más virales de todo el lote y eso pasaba por encima del reparto por localidad.
    listas, no_entran = solo_las_que_entran(listas, ledger, lugares, frozenset(), frozenset(reservadas))
    nuevas = [p for p, _ in listas if _falta(p, ledger) and _clave(p) not in reservadas]
    if publicar:
        reservadas = set(CUPO.reservar(pid, nuevas, _clave))
    informe["pasada"] = {"id": pid, "maximo": CUPO.maximo(), "reservadas": len(reservadas | {
        _clave(p) for p in nuevas})}
    salteadas += no_entran
    informe["salteadas"] = salteadas
    ig_elegidas, ig_motivos = set(), {}
    if "instagram" in redes:
        ig_elegidas, ig_motivos = elegir_instagram(listas, ledger, publicar)
        print(f"  Instagram: {len(ig_elegidas)} pieza(s) de esta pasada, "
              f"las más virales (tope {ig_por_pasada()} por pasada)")
    fb_elegidas, fb_motivos = set(), {}
    if "facebook" in redes:
        fb_elegidas, fb_motivos = elegir_facebook(listas, ledger, publicar)
        print(f"  Facebook: {len(fb_elegidas)} pieza(s) de esta pasada, las más virales "
              f"(tope {fb_por_pasada()} por pasada; la página admite {FB_TOPE_REELS} reels "
              f"por día por la API y los comparte con el bot)")
    for s_ in no_entran:
        print(f"  salteada #{s_['orden']}: {s_['motivo']}")
    print(f"  Pasada {pid}: {informe['pasada']['reservadas']} de {CUPO.maximo()} hechos policiales "
          f"(un reel cada {MINUTOS_ENTRE_POSTEOS} minutos)")
    for p, _ in listas:
        geo = p.get("geo") or {}
        print(f"    · {geo.get('nombre') or p.get('localidad_hecho')}: {geo.get('distancia_km')} km "
              f"({geo.get('precision') or 's/d'}), {ESC.NOMBRES[ESC.de_pieza(p)]}, viral {p.get('viral') or 5} — "
              f"{(p.get('guion') or {}).get('titular')}")
    # Lo que ya está en el canal de YouTube, para no repetir hechos (ver _ya_en_youtube).
    yt_recientes = []
    # Solo si alguna pieza todavía tiene que ir a YouTube y hay cupo: una pasada que no va a
    # subir nada no gasta ni un pedido.
    falta_yt = any(((ledger.get(_clave(p)) or {}).get("youtube") or {}).get("estado")
                   not in ("ok", "sin_confirmar") for p, _ in listas)
    if publicar and "youtube" in redes and falta_yt and yt_hoy < yt_tope:
        yt_recientes = _recientes_youtube()
        print(f"  YouTube: {len(yt_recientes)} Short(s) del canal en las últimas "
              f"{HORAS_YOUTUBE_RECIENTE} h, para no repetir hechos")

    ultimo = None
    en_espera = {red: [] for red in INT.REDES}       # reels que esperan otra temática
    turnos_pol = None                                # [(turno, hora)] de la fila, en orden
    if fila_turnos is not None:
        n = sum(1 for p, _ in listas if _falta(p, ledger))
        titulares = [(p.get("guion") or {}).get("titular") or "" for p, _ in listas if _falta(p, ledger)]
        turnos_pol = (TURNOS.reservar_policiales(fila_turnos, n, _hora_ar(), titulares) if publicar
                      else TURNOS.plan_policiales(fila_turnos, n, _hora_ar()))
        informe["fila"] = {"pasada": pid, "turnos": [f"{t:%H:%M}" for _k, t in turnos_pol]}
        print(f"  Fila de 15 minutos con nacionales: turnos de policiales "
              f"{', '.join(informe['fila']['turnos']) or 'ninguno libre'}")
    for pieza, mp4 in listas:
        clave = _clave(pieza)
        hecho = ledger.get(clave) or {}
        pendientes = [r for r in redes
                      if (hecho.get(r) or {}).get("estado") not in ("ok", "sin_confirmar", "rechazado")]
        g = pieza.get("guion") or {}
        pueblo = _pueblo(pieza.get("localidad") or "")
        fila = {"orden": pieza.get("orden"), "localidad": pueblo, "titular": g.get("titular")}

        # Red sin lugar: se saca de esta pieza ANTES de decidir si hay que esperar turno,
        # para que una pieza que solo iba a esa red no ocupe 5 minutos de la cola.
        # No se anota en la memoria: no es una falla, es el cupo.
        sin_lugar = {}
        if "instagram" in pendientes and clave not in ig_elegidas:
            pendientes.remove("instagram")
            sin_lugar["instagram"] = {"estado": "omitida", "detalle":
                                      ig_motivos.get(clave) or "no elegida para esta pasada"}
        if "facebook" in pendientes and clave not in fb_elegidas:
            pendientes.remove("facebook")
            sin_lugar["facebook"] = {"estado": "omitida", "detalle":
                                     fb_motivos.get(clave) or "no elegida para esta pasada"}
        # El tope es de REELS: una foto no lo usa. Hasta el 16/12/2026 también frenaba a las fotos y esos
        # policiales salían como enlace del Short (9/12: los seis de la noche, con 100 a 500 vistas).
        if publicar and "facebook" in pendientes and not va_como_foto(pieza, mp4):
            lugar = _lugar_en_facebook()
            if lugar and lugar[0] >= lugar[1]:
                pendientes.remove("facebook")
                sin_lugar["facebook"] = {"estado": "cupo", "detalle":
                    f"la página ya tiene {lugar[0]} reels en 24 h (Facebook admite "
                    f"{FB_TOPE_REELS}); los últimos {FB_MARGEN_BOT} quedan para el bot del diario"}
        if "youtube" in pendientes and yt_recientes:
            motivo = _ya_en_youtube(pieza, yt_recientes)
            if motivo:
                pendientes.remove("youtube")
                sin_lugar["youtube"] = {"estado": "omitida", "detalle": motivo}
        if "youtube" in pendientes and largo_para_short(pieza):
            pendientes.remove("youtube")
            sin_lugar["youtube"] = {"estado": "omitida", "detalle": largo_para_short(pieza)}
        if "youtube" in pendientes and (_yt_sin_cupo or yt_hoy + yt_pasada >= yt_tope):
            pendientes.remove("youtube")
            sin_lugar["youtube"] = {"estado": "cupo", "detalle":
                                    "YouTube agoto su cupo en esta pasada" if _yt_sin_cupo else
                                    f"ya van {yt_hoy + yt_pasada} Short(s) hoy (tope {yt_tope})"}
        # Instagram: el cupo real de la cuenta, que comparte con el bot. Solo al publicar
        # (simulando no se toca ninguna red).
        if publicar and "instagram" in pendientes and _ig_sin_prueba:
            pendientes.remove("instagram")
            sin_lugar["instagram"] = {"estado": "cupo", "detalle":
                "Instagram no acepta más reels de prueba por hoy (tope de la API)"}
        if publicar and "instagram" in pendientes:
            lugar = _lugar_en_instagram()
            if lugar and lugar[0] <= 0:
                pendientes.remove("instagram")
                sin_lugar["instagram"] = {"estado": "cupo", "detalle":
                    f"la cuenta ya uso {lugar[1]} de sus {lugar[2]} posteos de 24 h; los "
                    f"ultimos {reserva_instagram()} quedan para el bot del diario"}

        if not pendientes:
            fila["resultado"] = ("ya estaba publicada" if not sin_lugar else
                                 "solo faltaba " + " y ".join(NOMBRE_RED[r] for r in sin_lugar))
            fila.update(sin_lugar)
            informe["piezas"].append(fila)
            print(f"\n#{pieza.get('orden')} {pueblo} — {fila['resultado']}, se saltea")
            continue

        if turnos_pol is not None:
            if not turnos_pol:
                fila["resultado"] = "no entró en la fila de la pasada (sin turno libre)"
                fila.update(sin_lugar)
                informe["piezas"].append(fila)
                print(f"\n#{pieza.get('orden')} {pueblo} — {fila['resultado']}")
                continue
            _k, t_turno = turnos_pol.pop(0)
            hora = _ahora() + timedelta(seconds=max(0.0, (t_turno - _hora_ar()).total_seconds()))
        else:
            hora = _turno(pieza, ultimo)
        print(f"\n#{pieza.get('orden')} {hora:%H:%M} · {pueblo} — {g.get('titular')}")
        if publicar:
            falta = (hora - _ahora()).total_seconds()
            if falta > 0:
                print(f"  esperando {falta / 60:.1f} min ({MINUTOS_ENTRE_POSTEOS} minutos entre posteos)…",
                      flush=True)
                _dormir(falta)
            ultimo = _ahora()
        else:
            ultimo = hora
        fila["hora"] = ultimo.isoformat(timespec="minutes")

        url_web = ((hecho.get("web") or {}).get("url") or "") if web_on else ""
        # La NOTA de la web va con cada reel que sale en YOUTUBE (pedido del editor, 03/10:
        # más notas para Google), no solo con los de Facebook. Facebook la sigue llevando
        # porque su posteo enlaza a la nota.
        yt_hecho = (hecho.get("youtube") or {}).get("estado") in ("ok", "sin_confirmar")
        falta_web = (web_on and ("facebook" in pendientes or "youtube" in pendientes or yt_hecho)
                     and (hecho.get("web") or {}).get("estado") != "ok")
        # El enlace del Short en Facebook: solo si la pieza NO va (ni fue) a Facebook como reel.
        va_como_reel = ("facebook" in pendientes
                        or (hecho.get("facebook") or {}).get("estado") in ("ok", "sin_confirmar"))
        falta_link = (fb_link_on and not va_como_reel and ("youtube" in pendientes or yt_hecho)
                      and (hecho.get("fb_youtube") or {}).get("estado") not in ("ok", "sin_confirmar"))
        # El reel de PRUEBA: solo si en Instagram la pieza no va (ni fue) como reel normal.
        ig_hecho = hecho.get("instagram") or {}
        reel_normal_ig = not slides_de(pieza, mp4.parent) and (
            "instagram" in pendientes or ig_hecho.get("estado") in ("ok", "sin_confirmar"))
        # Solo con VIDEO del medio (12/11/2026): un reel hecho con la foto no va de prueba.
        falta_prueba = bool(ig_prueba_tope and not reel_normal_ig and ig_hecho.get("formato") != "reel"
                            and pieza.get("tenia_video")
                            and (hecho.get("ig_prueba") or {}).get("estado")
                            not in ("ok", "sin_confirmar", "rechazado", "pendiente", "vencido"))
        if falta_prueba and ig_prueba_hechos >= ig_prueba_tope:
            falta_prueba = False
            sin_lugar["ig_prueba"] = {"estado": "cupo", "detalle":
                                      f"ya van {ig_prueba_hechos} reels de prueba esta noche (tope {ig_prueba_tope})"}
        pasos = [r for r in ORDEN if r in pendientes or (r == "web" and falta_web)
                 or (r == "fb_youtube" and falta_link) or (r == "ig_prueba" and falta_prueba)]
        for red in pasos:
            if red == "web":
                res = _paso_web(pieza, mp4, carpeta, fila, hecho, publicar)
                if res.get("estado") in ("ok", "simulado"):
                    url_web = res.get("url") or ""
                elif publicar and (fila.get("youtube") or {}).get("link_nota"):
                    # La nota no salió: el Short no puede quedar con un link roto.
                    cambio = _intentar(yt_cambiar_snippet, fila["youtube"]["id"], metadatos_youtube(pieza))
                    fila["youtube"]["link_nota"] = ""
                    fila["youtube"]["descripcion"] = ("sin link: la nota no salió" if cambio.get("estado") == "ok"
                                                      else f"quedó con el link a una nota que no salió: "
                                                           f"{cambio.get('detalle')}")
            elif red == "fb_youtube":
                yt = fila.get("youtube") if "youtube" in fila else hecho.get("youtube")
                url_yt = (yt or {}).get("url") or ""
                # 16/12/2026: con portada, en lugar del enlace sale la FOTO con el texto (y no depende del Short).
                con_foto = va_como_foto(pieza, mp4)
                if not publicar and con_foto:
                    res = {"estado": "simulado", "formato": "foto",
                           "texto": texto_del_posteo(pieza, "facebook", url_web)}
                elif not publicar and (yt or {}).get("estado") == "simulado":
                    res = {"estado": "simulado", "texto": texto_link_youtube(pieza, url_web)}
                elif not con_foto and ((yt or {}).get("estado") != "ok" or not url_yt):
                    # Sin Short no hay enlace. No se anota: si el Short sale en otra corrida,
                    # el enlace puede salir ahí.
                    fila[red] = {"estado": "omitida", "detalle": "el Short no salió"}
                    _mostrar(red, fila[red])
                    continue
                elif publicar and not (libre_fb := intercalado_libre("facebook", ledger))[0]:
                    # El enlace también es un posteo policial de la página: no va pegado a otro.
                    fila[red] = {"estado": "omitida", "detalle": libre_fb[1]}
                    _mostrar(red, fila[red])
                    continue
                else:
                    res = (_intentar(publicar_foto_facebook, pieza, mp4, url_web) if con_foto else
                           _intentar(publicar_link_youtube, pieza, url_yt, url_web))
            elif red == "ig_prueba" and publicar:
                # A la fila (12/11/2026): sin intercalado, el reel de prueba no les llega a los seguidores.
                res = _publicar_red(red, pieza, mp4, carpeta, url_web)
                if res.get("estado") == "pendiente":
                    ig_prueba_hechos += 1
            elif not publicar:
                res = _simular(red, pieza, mp4, url_web)
            elif red in INT.REDES:
                # Intercalado (17/10/2026): si lo último de la cuenta ya es policial, este reel
                # espera otra temática. Y si otro reel de la pasada esperaba con más interés, el
                # hueco es para ese y el que espera es este.
                ok, motivo = intercalado_libre(red, ledger)
                turno = {"pieza": pieza, "mp4": mp4, "fila": fila, "url_web": url_web}
                if not ok:
                    en_espera[red].append(turno)
                    fila[red] = {"estado": "espera", "detalle": motivo}
                    _mostrar(red, fila[red])
                    continue
                if motivo:
                    print(f"  ({motivo})")
                mejor = max(en_espera[red], key=_peso_espera, default=None)
                if mejor and _peso_espera(mejor) > _peso_espera(turno):
                    en_espera[red].remove(mejor)
                    en_espera[red].append(turno)
                    fila[red] = {"estado": "espera", "detalle":
                                 "intercalado: el hueco lo tomó un reel de más interés que ya esperaba"}
                    _mostrar(red, fila[red])
                    _publicar_esperado(red, mejor, carpeta, ledger, pid)
                    continue
                res = _publicar_red(red, pieza, mp4, carpeta, url_web)
            elif red == "youtube":
                # El Short sale con el link de SU nota (17/10/2026): la que ya está o la que se crea
                # en esta misma vuelta (el slug se sabe antes). Si la nota no sale, se le saca.
                url_yt_nota = ((hecho.get("web") or {}).get("url")
                               or (WEB.link(WEB.slug_de(pieza)) if falta_web else ""))
                res = _intentar(publicar_youtube, pieza, mp4, metadatos_youtube(pieza, url_yt_nota))
                if res.pop("sin_cupo", False):
                    _yt_sin_cupo = True
                if url_yt_nota and res.get("estado") == "ok":
                    res["link_nota"] = url_yt_nota
            else:                                   # nunca un "else" que publique en algo
                raise ValueError(f"red sin implementar: {red}")
            if red == "youtube" and res.get("estado") in ("ok", "sin_confirmar", "simulado"):
                yt_pasada += 1
                # Y cuenta para las piezas que siguen en esta misma pasada.
                meta_yt = metadatos_youtube(pieza)["snippet"]
                yt_recientes.append({"cuando": _ahora(),
                                     "texto": f"{meta_yt['title']}\n{meta_yt['description']}"})
            fila[red] = res
            _mostrar(red, res)
            # Un cupo no se anota en la memoria: no es una falla, y así una corrida
            # posterior sobre la misma tanda puede volver a intentarlo.
            if publicar and res.get("estado") != "cupo":
                _anotar(ledger, pieza, red, res, pid)
        for red, info in sin_lugar.items():
            fila[red] = info
            _mostrar(red, info)
        informe["piezas"].append(fila)
        # X sincronizado (19/10/2026): la pieza que salió va al buzón del distribuidor EN EL MOMENTO (y se
        # sube al repo), no al final de la pasada.
        if publicar and any((fila.get(r) or {}).get("estado") == "ok" for r in redes):
            try:
                DIST.dejar([(pieza, mp4)], ledger, carpeta, subir_a_release,
                           os.environ.get("GITHUB_REPOSITORY") or REPO, TAG_RELEASE, _clave,
                           existe=lambda u: _pedir("HEAD", u).status_code == 200)
            except Exception as e:  # noqa: BLE001 — el buzón nunca frena la pasada
                print(f"  Distribuidor X/TikTok: no se pudo dejar en el buzón ({_tapar(e)})")

    # Los turnos que se reservaron y no se usaron vuelven a la fila (los toma nacionales).
    if publicar and fila_turnos is not None and turnos_pol:
        for k, _t in turnos_pol:
            fila_turnos.soltar(k)
    # Los reels que esperan otra temática en Instagram o Facebook: se mira la cuenta cada
    # ESPERA_INTERCALADO_MIN hasta 10 minutos antes de la pasada siguiente. Lo que no encuentra
    # hueco queda omitido en esa red (ya salió en YouTube y la web); nunca se rellena.
    if publicar and any(en_espera.values()):
        _esperar_intercalado(en_espera, carpeta, ledger, pid)

    # X y TikTok: no se publican acá. Todas las piezas aptas van al buzón del distribuidor
    # central (social_publisher), que elige las de más potencial dentro de su cupo diario.
    if publicar:
        try:
            informe["distribuidor"] = DIST.dejar(
                listas, ledger, carpeta, subir_a_release,
                os.environ.get("GITHUB_REPOSITORY") or REPO, TAG_RELEASE, _clave,
                existe=lambda u: _pedir("HEAD", u).status_code == 200)
        except Exception as e:  # noqa: BLE001 — el buzón nunca frena la pasada
            print(f"\nDistribuidor X/TikTok: no se pudo dejar el buzón ({_tapar(e)})")
    elif DIST.activo():
        print(f"\nDistribuidor X/TikTok: {len(listas)} pieza(s) irían al buzón (simulación)")

    (carpeta / "_publicacion.json").write_text(
        json.dumps(informe, ensure_ascii=False, indent=2), encoding="utf-8")
    if publicar:
        _auditar_publicacion(informe, listas, pid)
    if publicar:
        salio = any((f.get(r) or {}).get("estado") == "ok" for f in informe["piezas"] for r in redes)
        if salio:
            lote["publicado"] = True
            lote["nota"] = "Publicado por reels.publicador: ver _publicacion.json."
            (carpeta / "_lote.json").write_text(json.dumps(lote, ensure_ascii=False, indent=2),
                                                encoding="utf-8")
        if "instagram" in redes:
            # Los videos del Release ya no hacen falta pasadas las 24 h: Instagram
            # guarda su propia copia apenas procesa el contenedor.
            b = _barrer_release(1, repo=os.environ.get("GITHUB_REPOSITORY") or REPO,
                                tag=TAG_RELEASE, token=_token_github())
            if b.get("borrados"):
                print(f"\nRelease: {len(b['borrados'])} video(s) viejos borrados ({b['mb']} MB)")
    _resumen(informe)
    return informe


def _mostrar(red: str, res: dict):
    nombre = NOMBRE_RED[red]
    est = res.get("estado")
    if est == "simulado" and red == "web":
        print(f"  {nombre:<9} saldria la nota en Región: «{res.get('titulo')}» → {res.get('url')}")
    elif est == "simulado" and red == "fb_youtube":
        que = "la foto con su portada" if res.get("formato") == "foto" else "el enlace del Short"
        print(f"  {nombre:<9} saldria {que}: «{(res.get('texto') or ' ').splitlines()[0]}»")
    elif est == "simulado":
        if red in ("instagram", "ig_prueba"):
            extra = f" · reel de PRUEBA {res.get('prueba')}" if res.get("prueba") else " · reel NORMAL"
        elif red == "facebook":
            extra = {"link": f" · link a la nota {res.get('link')}", "foto": " · FOTO con su portada"}.get(
                res.get("formato"), " · reel NORMAL")
        else:
            extra = f" · Short publico en Radio del Centro: «{res.get('titulo')}»"
        print(f"  {nombre:<9} saldria{extra} · {res['kb']} KB · texto de {res['caracteres']} caracteres")
    elif est == "ok" and red == "web":
        print(f"  {nombre:<9} OK {res.get('url')}" + (" (ya estaba)" if res.get("ya_estaba") else ""))
    elif est == "ok":
        aviso = f" ⚠ {res['aviso']}" if res.get("aviso") else ""
        if res.get("miniatura") and res["miniatura"] != "portada del reel":
            aviso += f" · miniatura: {res['miniatura']}"
        elif res.get("miniatura"):
            aviso += " · con la portada como miniatura"
        if res.get("sin_link"):
            aviso += f" · salió como carrusel, sin link: {res['sin_link']}"
        print(f"  {nombre:<9} OK (id {res.get('id') or 'sin leer'}){aviso}")
    elif est in ("cupo", "omitida"):
        print(f"  {nombre:<9} no va: {res.get('detalle')}")
    elif est == "sin_confirmar":
        print(f"  {nombre:<9} SIN CONFIRMAR — {res.get('detalle')}")
    else:
        print(f"  {nombre:<9} FALLO — {res.get('detalle')}")


def _resumen(informe: dict):
    """Cuenta final. Con fallas escribe informe_publicacion.md, que el workflow mete en
    el issue de aviso."""
    cuenta = {}
    for f in informe["piezas"]:
        for r in informe["redes"]:
            est = (f.get(r) or {}).get("estado")
            if est:
                cuenta[(r, est)] = cuenta.get((r, est), 0) + 1
    print("\n=== " + (" · ".join(f"{r} {e}: {n}" for (r, e), n in sorted(cuenta.items()))
                        or "nada para publicar en esta tanda") + " ===")

    malas = [(f, r) for f in informe["piezas"] for r in informe["redes"]
             if (f.get(r) or {}).get("estado") in ("fallo", "sin_confirmar")]
    lineas = [f"- **{r}** · #{f['orden']} {f.get('localidad')} — {f.get('titular')}: "
              f"{f[r]['estado']} — {f[r].get('detalle')}" for f, r in malas]
    if malas:
        (RAIZ / "informe_publicacion.md").write_text(
            "### Publicación en redes\n\n" + "\n".join(lineas) + "\n", encoding="utf-8")
    resumen_gh = os.environ.get("GITHUB_STEP_SUMMARY")
    if resumen_gh:
        with open(resumen_gh, "a", encoding="utf-8") as fh:
            fh.write(f"### Publicación ({informe['modo']})\n\n")
            for (r, e), n in sorted(cuenta.items()):
                fh.write(f"- {r}: {e} × {n}\n")
            fh.write("\n" + "\n".join(lineas) + "\n\n")


def main():
    ap = argparse.ArgumentParser(description="Publica una tanda de reels en Instagram (prueba), "
                                             "Facebook (normal) y YouTube (Short). Sin --publicar, simula.")
    ap.add_argument("--publicar", action="store_true",
                    help="publicar DE VERDAD. Sin esto no se toca ninguna red")
    ap.add_argument("--lote", help="carpeta de la tanda; por defecto, la ultima de salida_reels/")
    ap.add_argument("--redes", default=",".join(REDES),
                    help="instagram,facebook,youtube (default: las tres). TikTok esta desactivado")
    args = ap.parse_args()

    entorno.consola_utf8()
    entorno.cargar()
    redes = tuple(r.strip().lower() for r in args.redes.split(",") if r.strip())
    try:
        _rechazar_tiktok(redes)
    except ValueError as e:
        print(e)
        return 2
    raras = [r for r in redes if r not in REDES]
    if raras or not redes:
        print(f"Redes desconocidas: {', '.join(raras) or '(ninguna)'}. Van: {', '.join(REDES)}")
        return 2

    if args.lote:
        carpeta = Path(args.lote)
    else:
        lotes = sorted(p.parent for p in SALIDA_REELS.glob("*/_lote.json"))
        carpeta = lotes[-1] if lotes else None
    if not carpeta or not (carpeta / "_lote.json").exists():
        print("No hay tanda para publicar. Corré primero:  python -m reels.flujo --con-ia --cadencia")
        return 0

    falta = faltantes(redes, args.publicar)
    if falta:
        # Antes de tocar nada: sin esto la primera red podria salir y la segunda no.
        print(f"Faltan credenciales: {', '.join(falta)}. No se publica nada.")
        return 2

    informe = publicar_lote(carpeta, redes, args.publicar)
    malas = [1 for f in informe["piezas"] for r in redes
             if (f.get(r) or {}).get("estado") in ("fallo", "sin_confirmar")]
    return 1 if malas else 0


if __name__ == "__main__":
    sys.exit(main())
