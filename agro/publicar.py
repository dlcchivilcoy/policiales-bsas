# -*- coding: utf-8 -*-
"""Publica UNA pieza agro: Short en YouTube (Radio del Centro) → nota en la web (sección Agro, ex Campo) →
reel en Facebook e Instagram de @diarioyradioagro.

Activado por el editor el 14/10/2026 («activá el sistema y hacé una como primer posteo»), con el
arranque decidido el 13/10: 3 reels por día en 3 pasadas (ver agro/seleccion.py).

Reusa los publicadores de policiales (reels/publicador.py: reintentos, contenedores de IG que mienten,
Facebook que procesa en silencio, subida reanudable de YouTube). Esos leen las credenciales de
INSTAGRAM_* / FACEBOOK_*, que son las de @diarioyradio. Para publicar en agro se ponen las AGRO_*
en su lugar SOLO mientras dura la publicación (`credenciales_agro`), con una SALVAGUARDA: si algún
ID agro es uno del diario, no publica nada. Así un error de configuración nunca termina con una
nota del agro en la cuenta del diario.

El orden importa: YouTube primero (la web solo muestra videos de YouTube dentro de la nota), después
la nota web (el texto de Facebook lleva su link), después Facebook e Instagram.

Una red que falla no frena a las demás; lo que salió queda anotado en la memoria para no repetirlo.

17/10/2026 (más contenido, pedido del editor): además del reel (ahora 4:5; Facebook recibe una copia
9:16 con bandas, como policiales), CARRUSELES (nota web → Instagram carrusel → Facebook: las diapositivas
como fotos de una publicación con el link a la nota; no van a YouTube) e HISTORIAS (Instagram y Facebook,
foto 9:16). La portada de cada posteo queda subida al Release para que la tanda de historias siguiente
(otra corrida) la muestre como «novedad».
"""
import json
import os
import re
from contextlib import contextmanager
from pathlib import Path

DIARIO_IDS = {"1456376377985890", "17841405971293744"}   # página e IG de @diarioyradio
CAMPO_ID = "0b4eafce-3bb8-44df-96dd-43e53fa24a9c"         # sección «Agro» de la web (ex «Campo», 14/10/2026)
# Categoría INTERNA «Agro automáticas» (31/10/2026): la web la usa para dejar estas notas fuera de la portada
# (pedido del editor: «las scrappeadas van a su categoría pero no en portada»). Siguen en la sección Agro.
AGRO_AUTO_ID = "1a32fc33-5c95-473a-9d63-3461c2841bb8"
REDES = ("youtube", "web", "facebook", "instagram")
_CLAVES = ("INSTAGRAM_USER_ID", "INSTAGRAM_ACCESS_TOKEN", "FACEBOOK_PAGE_ID", "FACEBOOK_PAGE_ACCESS_TOKEN")


# ─────────────────────────────────────────────────────────────────────────────────────────────
# FACEBOOK DE AGRO: solo videos y con tope (22/11/2026). El editor: «cómo hago para que el facebook de
# diarioyradioagro comience a tener nuevos seguidores, porque está hiper estancado». Lo medido (últimos 100
# posteos): los carruseles (álbumes de fotos) tuvieron una mediana de 2 visualizaciones y los videos 15, con uno
# de 19.013 que trajo 48 seguidores en una semana (de 1.432 en agosto a 1.494). 91 de 100 posteos sin ninguna
# reacción y hasta 23 posteos por día en una página de 1.500 seguidores: Facebook reparte menos cada posteo de
# una página a la que casi nadie le reacciona. Ahora:
#   - los carruseles NO van a Facebook (siguen en Instagram; AGRO_FB_CARRUSEL=1 los vuelve);
#   - Facebook recibe como máximo AGRO_FB_MAX_DIA videos en 24 h (6; 0 = sin tope), contados en la página;
#   - los virales de prueba solo entran si quedan AGRO_FB_RESERVA lugares libres (2) para lo propio del campo.
# ─────────────────────────────────────────────────────────────────────────────────────────────
def fb_carruseles() -> bool:
    return (os.environ.get("AGRO_FB_CARRUSEL") or "0").strip() == "1"


def _entero(nombre: str, defecto: int) -> int:
    try:
        return max(0, int((os.environ.get(nombre) or "").strip() or defecto))
    except ValueError:
        return defecto


def fb_tope() -> int:
    return _entero("AGRO_FB_MAX_DIA", 6)


def fb_reserva() -> int:
    return _entero("AGRO_FB_RESERVA", 2)


def posteos_facebook_24h(contar=None):
    """Publicaciones de la página de Facebook ACTIVA (llamar adentro de credenciales_agro) en las últimas 24 h,
    o None si no se pudo leer (entonces no se frena: mejor publicar de más que perder un posteo)."""
    if contar is not None:
        return contar()
    import time
    from reels import publicador as PB
    pid = os.environ.get("FACEBOOK_PAGE_ID", "")
    tok = os.environ.get("FACEBOOK_PAGE_ACCESS_TOKEN", "")
    if not pid or not tok:
        return None
    try:
        r = PB._pedir("GET", f"{PB.GRAPH}/{pid}/posts", tok,
                      params={"since": int(time.time()) - 86400, "fields": "id", "limit": 100})
        if r.status_code >= 400:
            return None
        return len((r.json() or {}).get("data") or [])
    except Exception:                                      # noqa: BLE001
        return None


# 25/11/2026 (el editor: «tratá de tener un buen margen óptimo de tiempo entre cada posteo en la totalidad del día»):
# lo que sale fuera de la grilla del día (agro/agenda.py: el vigía del tiempo, los reels de la zona, de la Provincia y
# el perfil) mira el último posteo del Instagram de agro y, si salió hace menos de AGRO_MARGEN_MIN (20), espera lo que
# falte, como mucho AGRO_MARGEN_ESPERA_MAX (20 min). Sin poder leerlo, no frena.
def margen_min() -> int:
    return _entero("AGRO_MARGEN_MIN", 20)


def ultimo_posteo_instagram(leer=None):
    """El datetime (UTC) del último posteo del feed de Instagram de agro, o None."""
    if leer is not None:
        return leer()
    from datetime import datetime
    from reels import publicador as PB
    try:
        with credenciales_agro():
            uid, tok = os.environ.get("INSTAGRAM_USER_ID", ""), os.environ.get("INSTAGRAM_ACCESS_TOKEN", "")
            if not uid or not tok:
                return None
            r = PB._pedir("GET", f"{PB.GRAPH}/{uid}/media", tok, params={"fields": "timestamp", "limit": 1})
        if r.status_code >= 400:
            return None
        datos = (r.json() or {}).get("data") or []
        return datetime.strptime(datos[0]["timestamp"], "%Y-%m-%dT%H:%M:%S%z") if datos else None
    except Exception:                                      # noqa: BLE001
        return None


def esperar_margen(log=print, leer=None, dormir=None, ahora=None) -> float:
    """Espera hasta que pasen margen_min() minutos desde el último posteo de agro. Devuelve los segundos esperados."""
    import time
    from datetime import datetime, timezone
    minimo = margen_min()
    if not minimo:
        return 0.0
    ultimo = ultimo_posteo_instagram(leer)
    if ultimo is None:
        return 0.0
    ahora = ahora or datetime.now(timezone.utc)
    falta = minimo * 60 - (ahora - ultimo).total_seconds()
    falta = min(falta, _entero("AGRO_MARGEN_ESPERA_MAX", 20) * 60)
    if falta <= 0:
        return 0.0
    log(f"   margen: el último posteo de agro salió hace {(ahora - ultimo).total_seconds() / 60:.0f} min; "
        f"espero {falta / 60:.0f} min")
    (dormir or time.sleep)(falta)
    return falta


def lugar_facebook(reserva: int = 0, contar=None):
    """None si hay lugar en el Facebook de agro; si no, {"omitido": motivo} (no cuenta como falla)."""
    tope = fb_tope()
    if not tope:
        return None
    n = posteos_facebook_24h(contar)
    if n is None or n < tope - reserva:
        return None
    extra = f", {reserva} reservados para lo propio" if reserva else ""
    return {"omitido": f"el Facebook de agro ya tiene {n} posteos en 24 h (tope {tope}{extra})"}


# 10/12/2026 (análisis de @diarioyradioagro del 14/11 al 8/12, 573 posteos): en el Facebook de agro las noticias en reel tienen 2 a 10 vistas; solo rinden los reels de
# DATOS (zona, lluvia, El campo hoy: 230-250) y los sucesos. Las demás noticias no van a Facebook.
# AGRO_FB_SOLO_DATOS=0 vuelve a subir todo. Y el reel de LLUVIA («¿cuándo llueve?») salió tres días seguidos a las 11
# y en Facebook cayó a 14-21 vistas: si ya hubo uno de lluvia en la página en las últimas FB_LLUVIA_HORAS, no se repite.
FB_LLUVIA_HORAS = 30
LLUVIA_RX = re.compile(r"llueve|tormenta en chivilcoy|lluvia prevista", re.I)


def fb_solo_datos() -> bool:
    return (os.environ.get("AGRO_FB_SOLO_DATOS") or "1").strip() != "0"


def va_a_facebook(pieza: dict) -> bool:
    if not fb_solo_datos():
        return True
    s = pieza.get("score") or {}
    return bool(pieza.get("datos") or (pieza.get("imagen") or {}).get("origen") == "datos"
                # 26/12/2026: un suceso va como video solo si es SU video; el reel armado con la foto, no.
                or ((s.get("policial_rural") or s.get("suceso")) and pieza.get("con_video", True)))


# 26/12/2026 (análisis de agro; el usuario: «Sí, los cuatro»): PRUEBA de fotos en el Facebook de agro. Los videos quedan
# clavados en 230 a 250 vistas sin una compartida; en @diarioyradio la foto con la portada escrita rinde bastante más que
# el reel. Hasta AGRO_FB_FOTOS_DIA (2; 0 la apaga) noticias por día de sucesos o clima salen como UNA foto, la portada,
# con el texto y el link a la nota. El clima usa un solo lugar hasta las 17, para dejarle el otro a un suceso. Medir
# alrededor del 10/1/2027.
FB_FOTO_CLIMA_DESDE = 17


def fb_fotos_dia() -> int:
    return _entero("AGRO_FB_FOTOS_DIA", 2)


def fotos_facebook_de(mem: dict, ahora) -> int:
    """Cuántas noticias salieron hoy como foto en el Facebook de agro (la memoria de la pasada)."""
    hoy = ahora.strftime("%Y-%m-%d")
    return sum(1 for p in (mem.get("elegidas") or []) if (p.get("cuando") or "").startswith(hoy)
               and isinstance(p.get("publicado"), dict)
               and ((p["publicado"].get("facebook") or {}).get("formato") == "foto"))


def toca_foto_facebook(score: dict, ya_hoy: int, ahora, titulo: str = "") -> bool:
    """`titulo`: la marca «suceso» sola es ancha (un asado, un mapa satelital la traían): tiene que decirlo el título."""
    from agro import virales as VI
    s = score or {}
    libres = fb_fotos_dia() - ya_hoy
    if libres <= 0:
        return False
    if s.get("policial_rural") or (s.get("suceso") and VI.SUCESO.search(VI._norm(titulo))):
        return True
    return s.get("tema_doc") == "clima" and (libres > 1 or fb_fotos_dia() == 1 or ahora.hour >= FB_FOTO_CLIMA_DESDE)


def foto_facebook(pieza: dict, url_web: str = "", log=print):
    """La portada como foto en la página ACTIVA (adentro de credenciales_agro). None si a esta pieza no le toca."""
    portada = pieza.get("portada")
    if not pieza.get("fb_foto") or pieza.get("datos") or not portada or not Path(portada).is_file():
        return None
    lleno = lugar_facebook(reserva=1)                      # un lugar queda siempre para la lluvia y los datos
    if lleno:
        log(f"   Facebook: {lleno['omitido']}")
        return lleno
    from agro import guion as GU
    from nacionales import pasada as NPA
    try:
        salida = dict(NPA.publicar_foto_facebook(Path(portada), GU.texto_red(pieza["guion"], "facebook", url_web)),
                      formato="foto")
        log(f"   Facebook (foto con portada): {salida.get('id')}")
        return salida
    except Exception as e:                                 # noqa: BLE001
        log(f"   Facebook (foto) FALLÓ: {type(e).__name__}: {str(e)[:200]}")
        return {"error": f"{type(e).__name__}: {str(e)[:200]}"}


def es_de_lluvia(pieza: dict) -> bool:
    return bool(LLUVIA_RX.search(((pieza.get("guion") or {}).get("titular") or "")))


def lluvia_reciente_en_facebook(leer=None) -> bool:
    """¿Ya salió un reel de lluvia en la página ACTIVA en las últimas FB_LLUVIA_HORAS? (adentro de credenciales_agro).
    Si no se puede leer, False: mejor publicar."""
    if leer is not None:
        return leer()
    import time
    from reels import publicador as PB
    pid = os.environ.get("FACEBOOK_PAGE_ID", "")
    tok = os.environ.get("FACEBOOK_PAGE_ACCESS_TOKEN", "")
    if not pid or not tok:
        return False
    try:
        r = PB._pedir("GET", f"{PB.GRAPH}/{pid}/posts", tok,
                      params={"since": int(time.time()) - FB_LLUVIA_HORAS * 3600, "fields": "message", "limit": 100})
        if r.status_code >= 400:
            return False
        return any(LLUVIA_RX.search(p.get("message") or "") for p in (r.json() or {}).get("data") or [])
    except Exception:                                      # noqa: BLE001
        return False


class SalvaguardaAgro(RuntimeError):
    """Las credenciales agro faltan o apuntan a la cuenta del diario."""


def credenciales() -> dict:
    pag = (os.environ.get("AGRO_FACEBOOK_PAGE_ID") or "").strip()
    ig = (os.environ.get("AGRO_INSTAGRAM_USER_ID") or "").strip()
    tok = (os.environ.get("AGRO_FACEBOOK_PAGE_ACCESS_TOKEN") or "").strip()
    tok_ig = (os.environ.get("AGRO_INSTAGRAM_ACCESS_TOKEN") or "").strip() or tok   # el de página sirve
    faltan = [n for n, v in (("AGRO_FACEBOOK_PAGE_ID", pag), ("AGRO_INSTAGRAM_USER_ID", ig),
                             ("AGRO_FACEBOOK_PAGE_ACCESS_TOKEN", tok)) if not v]
    if faltan:
        raise SalvaguardaAgro("faltan " + ", ".join(faltan))
    if pag in DIARIO_IDS or ig in DIARIO_IDS:
        raise SalvaguardaAgro("los IDs agro son los de @diarioyradio: no se publica nada")
    otros = {(os.environ.get(k) or "").strip() for k in ("FACEBOOK_PAGE_ACCESS_TOKEN", "INSTAGRAM_ACCESS_TOKEN")}
    if tok in otros - {""} and tok:
        raise SalvaguardaAgro("el token agro es el mismo que el del diario: no se publica nada")
    return {"INSTAGRAM_USER_ID": ig, "INSTAGRAM_ACCESS_TOKEN": tok_ig,
            "FACEBOOK_PAGE_ID": pag, "FACEBOOK_PAGE_ACCESS_TOKEN": tok}


@contextmanager
def credenciales_agro():
    """Pone las AGRO_* donde las leen los publicadores de policiales y, al salir (aunque falle),
    deja todo como estaba."""
    nuevas = credenciales()
    antes = {k: os.environ.get(k) for k in _CLAVES}
    os.environ.update(nuevas)
    try:
        yield nuevas
    finally:
        for k, v in antes.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def pieza_publicador(pieza: dict) -> dict:
    """La pieza agro con la forma que esperan reels/publicador.py y reels/web.py."""
    from agro import guion as GU
    g = pieza["guion"]
    return {"descripcion_tiktok": GU.texto_red(g, "instagram"),
            # 4:5 → FB en 9:16. La duración: un reel de más de 90 s (con el video de la fuente) va a Facebook
            # como video de la página (reels/publicador.publicar_facebook).
            "video": {"alto": (pieza.get("reel") or {}).get("alto") or 1350,
                      "duracion": (pieza.get("reel") or {}).get("duracion") or 0},
            "guion": {"titular": g["titular"], "bajada": g["bajada"]},
            "placa": pieza.get("portada"),
            "web": {"titulo": g.get("titulo_web") or g["titular"], "cuerpo": g.get("nota_web", "")},
            "url_original": pieza["rep"]["url"],
            "imagen_url": ""}       # la foto de otro medio NUNCA se usa en la web: va la nuestra


def metadatos_youtube(pieza: dict, url_web: str = "") -> dict:
    from agro import guion as GU
    from reels import publicador as PB
    g = pieza["guion"]
    titulo = re.sub(r"[<>]", "", g["titular"]).strip()
    if len(titulo) > 100:
        titulo = titulo[:99].rstrip() + "…"
    desc = re.sub(r"[<>]", "", GU.texto_red(g, "youtube", url_web))
    etiquetas = [t.lstrip("#") for t in g.get("hashtags") or []] + ["agro", "campo", "Argentina"]
    ia = (pieza.get("imagen") or {}).get("origen") == "ia"
    return {"snippet": {"title": titulo, "description": desc[:5000], "tags": etiquetas[:12],
                        "categoryId": PB.YT_CATEGORIA, "defaultLanguage": "es", "defaultAudioLanguage": "es"},
            # Imagen ilustrativa generada con IA: se declara (política de YouTube de contenido sintético).
            "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False, "embeddable": True,
                       "containsSyntheticMedia": ia}}


def publicar(pieza: dict, ya: dict = None, redes=REDES, log=print) -> dict:
    """Publica la pieza según su formato (reel o carrusel). Devuelve {red: {"id"…} | {"error": …}} y
    «portada_url» (la portada subida al Release, para las historias)."""
    # La portada (imagen + texto SEO, agro/portada.py) se sube PRIMERO: es la miniatura del reel en
    # Instagram (cover_url) y en Facebook, y la «novedad» de las historias.
    portada_url = _subir_portada(pieza)
    redes = tuple(pieza.get("redes") or redes)         # el reel del clima: solo Facebook e Instagram
    if pieza.get("formato") == "carrusel":
        salida = publicar_carrusel(pieza, ya, log=log)
    else:
        if pieza.get("youtube") is False:              # solo el primer reel de cada corrida (agro/pasada.py)
            redes = tuple(r for r in redes if r != "youtube")
        salida = publicar_reel(pieza, ya, redes, log=log, portada_url=portada_url)
    salida["portada_url"] = portada_url
    return salida


def _subir_portada(pieza: dict) -> str:
    from reels import publicador as PB
    portada = pieza.get("portada")
    if not portada or not Path(portada).is_file():
        return ""
    try:
        return PB.subir_a_release(Path(portada), f"agro_{pieza['id']}_portada.jpg")
    except Exception:                                      # noqa: BLE001 — solo la usa la historia
        return ""


def _reel_instagram(pp: dict, mp4: Path, nombre: str, portada_url: str = "", colab: str = "") -> dict:
    """El reel en Instagram con la PORTADA propia de miniatura en la grilla (`cover_url`, 17/10/2026).
    Es publicador.publicar_instagram más la portada; si Instagram no la toma, sale sin ella.
    `colab` (20/11/2026, los reels de datos de la zona): el usuario invitado como COLABORADOR; si Instagram no lo
    toma, sale solo en agro. El resultado dice "colab": "si"/"no"."""
    from reels import instagram as IG
    from reels import publicador as PB
    if not portada_url and not colab:
        return PB.publicar_instagram(pp, mp4, nombre)
    uid = os.environ.get("INSTAGRAM_USER_ID", "")
    tok = os.environ.get("INSTAGRAM_ACCESS_TOKEN", "")
    url = PB.subir_a_release(mp4, nombre)
    caption = PB.texto_del_posteo(pp, "instagram")
    params = IG.contenedor_reel(url, caption, portada=portada_url) if portada_url else IG.contenedor_reel(url, caption)
    con_colab = "no"
    if colab:
        try:
            cid = PB._contenedor_listo(uid, tok, dict(params, collaborators=json.dumps([colab])))
            portada, con_colab = ("propia" if portada_url else "la que elige Instagram"), "si"
        except PB.FalloRed:
            cid = None                                     # sin colab, como siempre (abajo)
        if con_colab == "si":
            return {"id": PB._publicar_contenedor(uid, tok, cid, caption) or None, "portada": portada,
                    "colab": con_colab}
    try:
        cid = PB._contenedor_listo(uid, tok, params)
        portada = "propia" if portada_url else "la que elige Instagram"
    except PB.FalloRed:
        params.pop("cover_url", None)                      # una portada rechazada no cuesta el reel
        cid = PB._contenedor_listo(uid, tok, params)
        portada = "la que elige Instagram (rechazó la propia)"
    salida = {"id": PB._publicar_contenedor(uid, tok, cid, caption) or None, "portada": portada}
    if colab:
        salida["colab"] = con_colab
    return salida


def _miniatura_facebook(video_id: str, jpg) -> str:
    """La portada como miniatura del reel de Facebook (POST /{video}/thumbnails, is_preferred). Por la
    API no está documentado para reels: si no la toma, queda la que elige Facebook (que con el primer
    cuadro del reel ya es la misma portada)."""
    from reels import publicador as PB
    tok = os.environ.get("FACEBOOK_PAGE_ACCESS_TOKEN", "")
    if not video_id or not jpg or not Path(jpg).is_file():
        return "sin portada"
    try:
        r = PB._pedir("POST", f"{PB.GRAPH}/{video_id}/thumbnails", tok, data={"is_preferred": "true"},
                      files={"source": ("portada.jpg", Path(jpg).read_bytes(), "image/jpeg")})
    except Exception as e:                                 # noqa: BLE001
        return f"no se pudo ({type(e).__name__})"
    return "propia" if r.status_code < 400 else f"la del primer cuadro (HTTP {r.status_code})"


def publicar_reel(pieza: dict, ya: dict = None, redes=REDES, log=print, portada_url: str = "") -> dict:
    """Publica en las `redes` que todavía no salieron (`ya`: {red: resultado} de un intento anterior).
    Devuelve {red: {"id"…} | {"error": …}}. Nunca lanza por una red: la siguiente sigue."""
    from reels import publicador as PB
    from reels import web as W
    ya = dict(ya or {})
    mp4 = Path((pieza.get("reel") or {}).get("archivo") or "")
    if not mp4.is_file():
        return {"error": "la pieza no tiene reel"}
    pp = pieza_publicador(pieza)
    salida = dict(ya)

    def hecho(red):
        return red in salida and not (salida[red] or {}).get("error")

    if "youtube" in redes and not hecho("youtube"):
        try:
            info = PB._subir_youtube(pp, mp4, metadatos_youtube(pieza))
            salida["youtube"] = PB._poner_miniatura(info, pp, mp4)
            log(f"   YouTube: {salida['youtube'].get('url') or salida['youtube'].get('id')}")
        except PB.SinCupoYouTube as e:
            # 19/10/2026: 6 Shorts por día comparten el cupo de la API con policiales y nacionales. Sin
            # cupo, el reel sale igual en las demás redes y no se cuenta como falla.
            salida["youtube"] = {"omitido": f"sin cupo de YouTube por hoy ({str(e)[:120]})"}
            log(f"   YouTube: {salida['youtube']['omitido']}")
        except Exception as e:                             # noqa: BLE001
            salida["youtube"] = {"error": f"{type(e).__name__}: {str(e)[:200]}"}
            log(f"   YouTube FALLÓ: {salida['youtube']['error']}")
    yt_id = (salida.get("youtube") or {}).get("id") if hecho("youtube") else ""

    if "web" in redes and not hecho("web") and W.activa() and not W.faltantes():
        imagen = (pieza.get("imagen") or {}).get("archivo")
        try:
            respaldo = (lambda: PB.subir_a_release(Path(imagen), f"agro_{pieza['id']}.jpg")) if imagen else ""
            salida["web"] = W.publicar(lambda m, u, **kw: PB._pedir(m, u, "", **kw), pp, youtube_id=yt_id or "",
                                       foto_respaldo=respaldo, categorias=[CAMPO_ID, AGRO_AUTO_ID])
            log(f"   Web: {salida['web'].get('url')}")
        except Exception as e:                             # noqa: BLE001
            salida["web"] = {"error": f"{type(e).__name__}: {str(e)[:200]}"}
            log(f"   Web FALLÓ: {salida['web']['error']}")
    url_web = (salida.get("web") or {}).get("url", "") if hecho("web") else ""

    with credenciales_agro():
        foto_fb = foto_facebook(pieza, url_web, log) if ("facebook" in redes and not hecho("facebook")) else None
        lleno = lugar_facebook() if ("facebook" in redes and not hecho("facebook") and not foto_fb) else None
        if foto_fb:
            salida["facebook"] = foto_fb
        elif "facebook" in redes and not hecho("facebook") and not va_a_facebook(pieza):
            salida["facebook"] = {"omitido": "en Facebook de agro solo van los reels de datos y los sucesos "
                                             "(AGRO_FB_SOLO_DATOS=0 sube todo)"}
            log(f"   Facebook: {salida['facebook']['omitido']}")
        elif ("facebook" in redes and not hecho("facebook") and es_de_lluvia(pieza)
              and lluvia_reciente_en_facebook()):
            salida["facebook"] = {"omitido": f"ya hubo un reel de lluvia en Facebook en las últimas {FB_LLUVIA_HORAS} h"}
            log(f"   Facebook: {salida['facebook']['omitido']}")
        elif lleno:
            salida["facebook"] = lleno
            log(f"   Facebook: {lleno['omitido']}")
        elif "facebook" in redes and not hecho("facebook"):
            try:
                salida["facebook"] = PB.publicar_facebook(pp, mp4, url_web)
                salida["facebook"]["miniatura"] = _miniatura_facebook(salida["facebook"].get("id"), pieza.get("portada"))
                log(f"   Facebook: video {salida['facebook'].get('id')} (miniatura: {salida['facebook']['miniatura']})")
            except Exception as e:                         # noqa: BLE001
                salida["facebook"] = {"error": f"{type(e).__name__}: {str(e)[:200]}"}
                log(f"   Facebook FALLÓ: {salida['facebook']['error']}")
        if "instagram" in redes and not hecho("instagram"):
            try:
                salida["instagram"] = _reel_instagram(pp, mp4, f"agro_{pieza['id']}.mp4", portada_url,
                                                      colab=usuario_diario() if pieza.get("colab_diario") else "")
                log(f"   Instagram: {salida['instagram'].get('id')} (portada: {salida['instagram'].get('portada', '—')})")
            except Exception as e:                         # noqa: BLE001
                salida["instagram"] = {"error": f"{type(e).__name__}: {str(e)[:200]}"}
                log(f"   Instagram FALLÓ: {salida['instagram']['error']}")
        if historias_de_reels():
            _reel_a_historias(pieza, mp4, salida, redes, hecho, log)
    if pieza.get("colab_diario") and pieza.get("aceptar_colab", True):
        _aceptar_si_hay_colab(salida, log)
    return salida


# ─────────────────────────────────────────────────────────────────────────────────────────────
# El reel también como HISTORIA (01/11/2026, pedido del editor: «para @diarioyradioagro sacá las historias
# que venías cargando y cargá como historia los reels que subís»). Cada reel que sale en Instagram o en
# Facebook sale además como historia en esa misma red, con el mismo video llevado a 9:16 (bandas grafito,
# audio a 48 kHz: Facebook lo pide). Meta acepta historias de video de 3 a 60 s: un reel más largo (los que
# llevan el video del medio entero) no va a historia, como en el diario. Una historia que falla no pinta la
# corrida de rojo («fallo», no «error») ni se reintenta: lo que salió queda anotado y no se duplica.
# AGRO_REEL_HISTORIA=0 la apaga.
# ─────────────────────────────────────────────────────────────────────────────────────────────
HISTORIA_SEG = (3.0, 60.0)


def historias_de_reels() -> bool:
    return (os.environ.get("AGRO_REEL_HISTORIA") or "1").strip() != "0"


def historias_de_carruseles() -> bool:
    """13/11/2026, pedido del usuario: «sacar las historias sobre carruseles, dejar solo reels». La portada del
    carrusel ya no va a historia; AGRO_CARRUSEL_HISTORIA=1 la vuelve a prender (y AGRO_REEL_HISTORIA=0 apaga las dos)."""
    return historias_de_reels() and (os.environ.get("AGRO_CARRUSEL_HISTORIA") or "0").strip() == "1"


def _video_historia(mp4: Path) -> Path:
    """Copia 1080x1920 del reel (4:5 → bandas grafito arriba y abajo) con el audio en AAC 48 kHz."""
    import subprocess
    from reels import reel_bot as R
    destino = mp4.with_name(mp4.stem + "_historia.mp4")
    subprocess.run([R.motor()._ffmpeg(), "-y", "-v", "error", "-i", str(mp4), "-map", "0:v:0", "-map", "0:a?",
                    "-vf", "scale=1080:-2,pad=1080:1920:0:(oh-ih)/2:color=0x202226,setsar=1",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "128k", "-movflags", "+faststart",
                    str(destino)], check=True, capture_output=True, timeout=600)
    return destino


def _historia_video_instagram(url: str) -> dict:
    from reels import publicador as PB
    uid = os.environ.get("INSTAGRAM_USER_ID", "")
    tok = os.environ.get("INSTAGRAM_ACCESS_TOKEN", "")
    cid = PB._contenedor_listo(uid, tok, {"media_type": "STORIES", "video_url": url})
    return {"id": PB._publicar_contenedor(uid, tok, cid, "") or None}


def _historia_video_facebook(mp4: Path) -> dict:
    """/{página}/video_stories en tres pasos: start → el archivo → finish (PUBLISHED)."""
    from reels import publicador as PB
    pid = os.environ.get("FACEBOOK_PAGE_ID", "")
    tok = os.environ.get("FACEBOOK_PAGE_ACCESS_TOKEN", "")
    base = f"{PB.GRAPH}/{pid}/video_stories"
    r = PB._pedir("POST", base, tok, data={"upload_phase": "start"})
    if r.status_code >= 400:
        raise PB.FalloRed(PB._error(r, "Facebook (historia: empezar)"))
    d = r.json() or {}
    datos = Path(mp4).read_bytes()
    r = PB._pedir("POST", d["upload_url"], "", content=datos, timeout=300,
                  headers={"Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(len(datos))})
    if r.status_code >= 400:
        raise PB.FalloRed(PB._error(r, "Facebook (historia: subir el video)"))
    r = PB._pedir("POST", base, tok, data={"upload_phase": "finish", "video_id": d["video_id"],
                                            "video_state": "PUBLISHED"})
    if r.status_code >= 400:
        raise PB.FalloRed(PB._error(r, "Facebook (historia: publicar)"))
    return {"id": str((r.json() or {}).get("post_id") or d["video_id"])}


def _reel_a_historias(pieza: dict, mp4: Path, salida: dict, redes, hecho, log=print) -> None:
    """Las historias del reel en las redes donde el reel ya salió y la historia todavía no."""
    from reels import publicador as PB
    from reels import reel_bot as R
    faltan = [red for red in ("instagram", "facebook")
              if red in redes and hecho(red) and f"historia_{red}" not in salida]
    if not faltan:
        return
    try:
        dur = float(R.motor().duration_seconds(mp4) or 0)
    except Exception:                                      # noqa: BLE001
        dur = 0.0
    if not HISTORIA_SEG[0] <= dur <= HISTORIA_SEG[1]:
        for red in faltan:
            salida[f"historia_{red}"] = {"omitido": f"el reel dura {dur:.0f} s (la historia admite de 3 a 60 s)"}
        log(f"   Historia: no va (el reel dura {dur:.0f} s; Meta admite de 3 a 60 s)")
        return
    try:
        video = _video_historia(mp4)
    except Exception as e:                                 # noqa: BLE001
        for red in faltan:
            salida[f"historia_{red}"] = {"fallo": f"no se pudo pasar a 9:16: {type(e).__name__}: {str(e)[:150]}"}
        log(f"   Historia: no se pudo pasar a 9:16 ({type(e).__name__})")
        return
    for red in faltan:
        try:
            if red == "instagram":
                url = PB.subir_a_release(video, f"agro_{pieza['id']}_historia.mp4")
                salida["historia_instagram"] = _historia_video_instagram(url)
            else:
                salida["historia_facebook"] = _historia_video_facebook(video)
            log(f"   Historia {red}: {salida[f'historia_{red}'].get('id')}")
        except Exception as e:                             # noqa: BLE001
            salida[f"historia_{red}"] = {"fallo": f"{type(e).__name__}: {str(e)[:200]}"}
            log(f"   Historia {red} FALLÓ: {salida[f'historia_{red}']['fallo']}")


# ─────────────────────────────────────────────────────────────────────────────────────────────
# Carrusel
# ─────────────────────────────────────────────────────────────────────────────────────────────
def _carrusel_instagram(urls: list, caption: str, colab: str = "") -> dict:
    """Las diapositivas como contenedores hijos y el CAROUSEL padre (lo mismo que nacionales). `colab` (28/11/2026,
    los sucesos rurales): el usuario invitado como colaborador; si Instagram no lo toma, sale solo en agro."""
    from reels import publicador as PB
    uid = os.environ.get("INSTAGRAM_USER_ID", "")
    tok = os.environ.get("INSTAGRAM_ACCESS_TOKEN", "")
    hijos = []
    for url in urls:
        hijos.append(PB._contenedor_listo(uid, tok, {"image_url": url, "is_carousel_item": "true"}))
    params = {"media_type": "CAROUSEL", "children": ",".join(hijos), "caption": caption[:PB.MAX_CAPTION_IG]}
    if colab:
        try:
            padre = PB._contenedor_listo(uid, tok, dict(params, collaborators=json.dumps([colab])))
            return {"id": PB._publicar_contenedor(uid, tok, padre, caption) or None, "diapositivas": len(urls),
                    "colab": "si"}
        except PB.FalloRed:
            pass                                       # sin colab, como siempre
    padre = PB._contenedor_listo(uid, tok, params)
    salida = {"id": PB._publicar_contenedor(uid, tok, padre, caption) or None, "diapositivas": len(urls)}
    if colab:
        salida["colab"] = "no"
    return salida


# 28/11/2026 (métricas 14-27/11: los sucesos rurales, 1.546 de vistas medianas, y los reels de datos de la zona, 3-4 mil,
# son lo que más rinde): SOLO esas piezas salen en colaboración con @diarioyradio (las demás colabs siguen apagadas
# desde el 25/11). AGRO_COLAB_SUCESOS=0 lo apaga.
# 10/12/2026 (el editor: «desactivá compartir colaboraciones de @diarioyradioagro en @diarioyradio»): APAGADA;
# AGRO_COLAB_SUCESOS=1 la vuelve.
def colab_sucesos(score: dict) -> bool:
    if (os.environ.get("AGRO_COLAB_SUCESOS") or "0").strip() != "1":
        return False
    s = score or {}
    return bool(s.get("policial_rural") or s.get("suceso"))


def _aceptar_si_hay_colab(salida: dict, log=print) -> None:
    """Con la cuenta del diario, acepta la invitación (fuera de credenciales_agro)."""
    ig = salida.get("instagram") or {}
    if ig.get("id") and ig.get("colab") == "si" and "colab_aceptada" not in salida:
        try:
            salida["colab_aceptada"] = aceptar_colab(ig["id"], log=log)
        except Exception as e:                         # noqa: BLE001 — se puede aceptar a mano desde la app
            salida["colab_aceptada"] = {"estado": "pendiente", "detalle": f"{type(e).__name__}: {str(e)[:200]}"}


def _fotos_facebook(urls: list, mensaje: str) -> dict:
    """Una publicación del muro con las diapositivas como fotos (lo más parecido a un carrusel en una
    página): cada foto se sube sin publicar y después va todo junto con el texto."""
    from reels import publicador as PB
    pid = os.environ.get("FACEBOOK_PAGE_ID", "")
    tok = os.environ.get("FACEBOOK_PAGE_ACCESS_TOKEN", "")
    ids = []
    for i, url in enumerate(urls):
        r = PB._pedir("POST", f"{PB.GRAPH}/{pid}/photos", tok, data={"url": url, "published": "false"})
        if r.status_code >= 400:
            raise PB.FalloRed(PB._error(r, f"Facebook (foto {i + 1})"))
        ids.append(str((r.json() or {}).get("id")))
    datos = {"message": mensaje}
    for i, fid in enumerate(ids):
        datos[f"attached_media[{i}]"] = json.dumps({"media_fbid": fid})
    try:
        r = PB._pedir("POST", f"{PB.GRAPH}/{pid}/feed", tok, data=datos)
    except PB._Cortado as e:
        raise PB.SinConfirmar(f"Facebook (publicación con fotos): {e}")
    if r.status_code >= 400:
        raise PB.FalloRed(PB._error(r, "Facebook (publicación con fotos)"))
    return {"id": str((r.json() or {}).get("id") or ""), "fotos": len(ids)}


def publicar_carrusel(pieza: dict, ya: dict = None, log=print) -> dict:
    """Web (si es una noticia) → Instagram (carrusel) → Facebook (fotos + link)."""
    from agro import guion as GU
    from reels import publicador as PB
    from reels import web as W
    salida = dict(ya or {})
    jpgs = [j for j in (pieza.get("carrusel") or {}).get("archivos") or [] if Path(j).is_file()]
    if len(jpgs) < 2:
        return {"error": "el carrusel no tiene diapositivas"}
    g = pieza["guion"]

    def hecho(red):
        return red in salida and not (salida[red] or {}).get("error")

    if not pieza.get("datos") and not hecho("web") and W.activa() and not W.faltantes():
        imagen = (pieza.get("imagen") or {}).get("archivo") or jpgs[0]
        try:
            pp = pieza_publicador(pieza)

            def respaldo():
                return PB.subir_a_release(Path(imagen), f"agro_{pieza['id']}.jpg")
            salida["web"] = W.publicar(lambda m, u, **kw: PB._pedir(m, u, "", **kw), pp, youtube_id="",
                                       foto_respaldo=respaldo, categorias=[CAMPO_ID, AGRO_AUTO_ID])
            log(f"   Web: {salida['web'].get('url')}")
        except Exception as e:                             # noqa: BLE001
            salida["web"] = {"error": f"{type(e).__name__}: {str(e)[:200]}"}
            log(f"   Web FALLÓ: {salida['web']['error']}")
    url_web = (salida.get("web") or {}).get("url", "") if hecho("web") else ""
    caption = (pieza.get("carrusel") or {}).get("caption") or GU.texto_red(g, "instagram")
    mensaje = caption if pieza.get("datos") else GU.texto_red(g, "facebook", url_web)
    marca = re.sub(r"[^\w-]", "", str(pieza["id"]))[:40]
    try:
        urls = [PB.subir_a_release(Path(j), f"agro_{marca}_c{i:02d}.jpg") for i, j in enumerate(jpgs)]
    except Exception as e:                                 # noqa: BLE001
        error = {"error": f"no se pudieron subir las diapositivas: {type(e).__name__}: {str(e)[:160]}"}
        log(f"   Carrusel FALLÓ: {error['error']}")
        return dict(salida, **{red: error for red in ("instagram", "facebook") if not hecho(red)})
    with credenciales_agro():
        if not hecho("instagram"):
            try:
                salida["instagram"] = _carrusel_instagram(
                    urls, caption, colab=usuario_diario() if pieza.get("colab_diario") else "")
                log(f"   Instagram (carrusel): {salida['instagram'].get('id')}")
            except Exception as e:                         # noqa: BLE001
                salida["instagram"] = {"error": f"{type(e).__name__}: {str(e)[:200]}"}
                log(f"   Instagram FALLÓ: {salida['instagram']['error']}")
        foto_fb = foto_facebook(pieza, url_web, log) if not hecho("facebook") else None
        if foto_fb:
            salida["facebook"] = foto_fb
        elif not hecho("facebook") and not fb_carruseles():
            salida["facebook"] = {"omitido": "los carruseles no van al Facebook de agro (AGRO_FB_CARRUSEL=1 los vuelve)"}
            log(f"   Facebook: {salida['facebook']['omitido']}")
        elif not hecho("facebook"):
            try:
                salida["facebook"] = _fotos_facebook(urls, mensaje)
                log(f"   Facebook (fotos): {salida['facebook'].get('id')}")
            except Exception as e:                         # noqa: BLE001
                salida["facebook"] = {"error": f"{type(e).__name__}: {str(e)[:200]}"}
                log(f"   Facebook FALLÓ: {salida['facebook']['error']}")
        if not pieza.get("datos") and historias_de_carruseles():
            _carrusel_a_historia(pieza, marca, salida, hecho, log)
    if pieza.get("colab_diario"):
        _aceptar_si_hay_colab(salida, log)
    return salida


def _carrusel_a_historia(pieza: dict, marca: str, salida: dict, hecho, log=print) -> None:
    """La portada como historia donde el carrusel ya salió (6/11/2026: los reels sin video pasaron a
    carrusel y sin esto casi no quedaban historias; ver _reel_a_historias). AGRO_REEL_HISTORIA=0 apaga."""
    from datetime import date

    from agro import historias as H
    from reels import publicador as PB
    faltan = [red for red in ("instagram", "facebook") if hecho(red) and f"historia_{red}" not in salida]
    if not faltan:
        return
    try:
        placa = H.placa_novedad({"portada": pieza.get("portada"), "formato": "carrusel"},
                                Path(pieza["portada"]).with_name(f"{marca}_historia.jpg"), date.today(),
                                pieza["guion"].get("volanta") or "Agro")
        url = PB.subir_a_release(placa, f"agro_{marca}_historia.jpg")
    except Exception as e:                                 # noqa: BLE001
        for red in faltan:
            salida[f"historia_{red}"] = {"fallo": f"no se pudo armar: {type(e).__name__}: {str(e)[:150]}"}
        log(f"   Historia: no se pudo armar ({type(e).__name__})")
        return
    for red in faltan:
        try:
            salida[f"historia_{red}"] = (_historia_instagram(url) if red == "instagram" else _historia_facebook(url))
            log(f"   Historia {red}: {salida[f'historia_{red}'].get('id')}")
        except Exception as e:                             # noqa: BLE001
            salida[f"historia_{red}"] = {"fallo": f"{type(e).__name__}: {str(e)[:200]}"}
            log(f"   Historia {red} FALLÓ: {salida[f'historia_{red}']['fallo']}")


# ─────────────────────────────────────────────────────────────────────────────────────────────
# Historias
# ─────────────────────────────────────────────────────────────────────────────────────────────
ESPERAS_HISTORIA_IG = (20, 60)       # contenedores nuevos si Instagram confirma que la historia no salió


def _historia_instagram(url: str) -> dict:
    from reels import publicador as PB
    uid = os.environ.get("INSTAGRAM_USER_ID", "")
    tok = os.environ.get("INSTAGRAM_ACCESS_TOKEN", "")
    # 26/10/2026: media_publish contestó 400 «No se encuentra el contenido multimedia con el identificador…»
    # con un contenedor FINISHED (la historia del dólar de las 19; la corrida quedó en rojo). Ese contenedor
    # ya no sirve: se arma uno NUEVO. FalloRed = Instagram confirmó que NO salió, así que no se duplica.
    for intento in range(len(ESPERAS_HISTORIA_IG) + 1):
        if intento:
            PB._dormir(ESPERAS_HISTORIA_IG[intento - 1])
        try:
            cid = PB._contenedor_listo(uid, tok, {"image_url": url, "media_type": "STORIES"})
            return {"id": PB._publicar_contenedor(uid, tok, cid, "") or None}
        except PB.FalloRed as e:
            if intento == len(ESPERAS_HISTORIA_IG):
                raise
            print(f"   (Instagram: la historia no salió — {str(e)[:120]}; va con un contenedor nuevo)")


def _historia_facebook(url: str) -> dict:
    from reels import publicador as PB
    pid = os.environ.get("FACEBOOK_PAGE_ID", "")
    tok = os.environ.get("FACEBOOK_PAGE_ACCESS_TOKEN", "")
    r = PB._pedir("POST", f"{PB.GRAPH}/{pid}/photos", tok, data={"url": url, "published": "false"})
    if r.status_code >= 400:
        raise PB.FalloRed(PB._error(r, "Facebook (foto de la historia)"))
    foto = str((r.json() or {}).get("id"))
    try:
        r = PB._pedir("POST", f"{PB.GRAPH}/{pid}/photo_stories", tok, data={"photo_id": foto})
    except PB._Cortado as e:
        raise PB.SinConfirmar(f"Facebook (historia): {e}")
    if r.status_code >= 400:
        raise PB.FalloRed(PB._error(r, "Facebook (historia)"))
    d = r.json() or {}
    return {"id": str(d.get("post_id") or d.get("id") or foto)}


# ─────────────────────────────────────────────────────────────────────────────────────────────
# @diarioyradio (23/10/2026, pedido del editor: «quiero que las historias de @diarioyradioagro también se
# carguen en @diarioyradio (clima, alertas, commodities, dólar, soja, trigo, maíz)» y el reel de datos de
# las 5 «como colab»). Acá SÍ se usan las credenciales del diario, a propósito y solo para esto; la
# salvaguarda (credenciales_diario) mira que sean las de @diarioyradio y no las de agro.
# ─────────────────────────────────────────────────────────────────────────────────────────────
TIPOS_AL_DIARIO = {"alerta", "clima", "clima_manana", "granos", "dolar", "chicago",
                   "semana_granos", "semana_dolar", "semana_chicago"}
DIARIO_IG_USUARIO = "diarioyradio"


def historias_al_diario() -> bool:
    """¿Se copian las historias de datos en @diarioyradio? APAGADO desde el 28/10/2026 a pedido del editor
    («deshabilitá las historias que se suben a @diarioyradio de @diarioyradioagro»). Variable del repo
    AGRO_HISTORIAS_DIARIO=1 las vuelve a prender."""
    return (os.environ.get("AGRO_HISTORIAS_DIARIO") or "0").strip() == "1"


def usuario_diario() -> str:
    return (os.environ.get("DIARIO_IG_USUARIO") or DIARIO_IG_USUARIO).strip().lstrip("@")


def credenciales_diario() -> dict:
    """Las del diario tal como están en el entorno (las que usan policiales y nacionales), verificadas."""
    ig = (os.environ.get("INSTAGRAM_USER_ID") or "").strip()
    pag = (os.environ.get("FACEBOOK_PAGE_ID") or "").strip()
    tok_fb = (os.environ.get("FACEBOOK_PAGE_ACCESS_TOKEN") or "").strip()
    tok_ig = (os.environ.get("INSTAGRAM_ACCESS_TOKEN") or "").strip() or tok_fb
    faltan = [n for n, v in (("INSTAGRAM_USER_ID", ig), ("FACEBOOK_PAGE_ID", pag),
                             ("FACEBOOK_PAGE_ACCESS_TOKEN", tok_fb)) if not v]
    if faltan:
        raise SalvaguardaAgro("faltan las del diario: " + ", ".join(faltan))
    if ig not in DIARIO_IDS or pag not in DIARIO_IDS:
        raise SalvaguardaAgro("las credenciales del diario no son las de @diarioyradio")
    return {"INSTAGRAM_USER_ID": ig, "INSTAGRAM_ACCESS_TOKEN": tok_ig, "FACEBOOK_PAGE_ID": pag,
            "FACEBOOK_PAGE_ACCESS_TOKEN": tok_fb}


def publicar_historias_diario(tanda: list, log=print) -> dict:
    """Las historias de datos también en Instagram y Facebook de @diarioyradio. En Instagram solo si al
    diario le queda cupo (las 100 por día las comparte con el bot, policiales y nacionales)."""
    from reels import publicador as PB
    try:
        credenciales_diario()
    except SalvaguardaAgro as e:
        log(f"   @diarioyradio: no se copian las historias ({e})")
        return {"error": str(e)}
    lugar = PB._lugar_en_instagram()
    con_ig = lugar is None or lugar[0] >= len(tanda)
    if not con_ig:
        log(f"   @diarioyradio: sin cupo de Instagram ({lugar[1]}/{lugar[2]}): las historias van solo a Facebook")
    items = []
    for i, h in enumerate(tanda):
        r = {}
        try:
            url = PB.subir_a_release(Path(h["archivo"]), f"agro_hist_diario_{Path(h['archivo']).parent.name}_{i:02d}.jpg")
        except Exception as e:                             # noqa: BLE001
            items.append({"error": f"subida: {e}"[:200]})
            continue
        for red, fn in (("instagram", _historia_instagram), ("facebook", _historia_facebook)):
            if red == "instagram" and not con_ig:
                r[red] = {"omitido": "sin cupo de Instagram"}
                continue
            try:
                r[red] = fn(url)
            except Exception as e:                         # noqa: BLE001
                r[red] = {"error": f"{type(e).__name__}: {str(e)[:200]}"}
        log(f"   @diarioyradio historia {i + 1} ({h['tipo']}): IG {_ver(r.get('instagram'))} · FB {_ver(r.get('facebook'))}")
        items.append(r)
    return {"items": items}


def _ver(r) -> str:
    r = r or {}
    return str(r.get("id") or r.get("error") or r.get("omitido") or "—")


def aceptar_colab(media_id: str, log=print, esperas=(5, 10, 20, 30, 60)) -> dict:
    """Con la cuenta de @diarioyradio, acepta la invitación a colaborar en `media_id` (Instagram,
    /collaboration_invites, desde diciembre de 2025). La invitación tarda unos segundos en aparecer."""
    from reels import publicador as PB
    c = credenciales_diario()
    uid, tok = c["INSTAGRAM_USER_ID"], c["INSTAGRAM_ACCESS_TOKEN"]
    ultimo = ""
    for espera in (0,) + tuple(esperas):
        if espera:
            PB._dormir(espera)
        r = PB._pedir("GET", f"{PB.GRAPH}/{uid}/collaboration_invites", tok)
        if r.status_code >= 400:
            ultimo = PB._error(r, "invitaciones de colab")
            continue
        ids = {str(x.get("media_id") or x.get("id") or "") for x in (r.json() or {}).get("data") or []}
        if str(media_id) not in ids:
            ultimo = "la invitación todavía no aparece"
            continue
        r = PB._pedir("POST", f"{PB.GRAPH}/{uid}/collaboration_invites", tok,
                      data={"media_id": str(media_id), "accept": "true"})
        if r.status_code < 400 and (r.json() or {}).get("success", True):
            log("   colab: @diarioyradio aceptó")
            return {"estado": "aceptada"}
        ultimo = PB._error(r, "aceptar la colab")
    log(f"   colab: no se pudo aceptar sola ({ultimo}); queda para aceptarla desde la app de @diarioyradio")
    return {"estado": "pendiente", "detalle": ultimo}


def publicar_historias(tanda: list, log=print) -> dict:
    """Cada historia en Instagram y en Facebook, en orden. Una que falla no frena a las demás.
    {"items": [{"instagram": {...}, "facebook": {...}}…]}."""
    from reels import publicador as PB
    items = []
    with credenciales_agro():
        for i, h in enumerate(tanda):
            r = {}
            try:
                url = PB.subir_a_release(Path(h["archivo"]), f"agro_hist_{Path(h['archivo']).parent.name}_{i:02d}.jpg")
            except Exception as e:                         # noqa: BLE001
                items.append({"instagram": {"error": f"subida: {e}"[:200]}, "facebook": {"error": "sin subida"}})
                continue
            for red, fn in (("instagram", _historia_instagram), ("facebook", _historia_facebook)):
                try:
                    r[red] = fn(url)
                except Exception as e:                     # noqa: BLE001
                    r[red] = {"error": f"{type(e).__name__}: {str(e)[:200]}"}
            log(f"   historia {i + 1} ({h['tipo']}): IG {r['instagram'].get('id') or r['instagram'].get('error')}"
                f" · FB {r['facebook'].get('id') or r['facebook'].get('error')}")
            items.append(r)
    return {"items": items}
