# -*- coding: utf-8 -*-
"""Genera los reels de una tanda y muestra qué se publicaría. ESTE PASO NO PUBLICA NADA.

    nota scrapeada → guion → reel 1080x1920 con el motor del bot → descripción → carpeta

El reel lo arma el MOTOR DEL BOT DEL DIARIO (estetica_bot/, vía reels/reel_bot.py), así
sale con su misma estética. Publicar es otro paso: reels/publicador.py.

Uso:
    venv\\Scripts\\python.exe -m reels.flujo                    # top 5 del último scrapeo
    venv\\Scripts\\python.exe -m reels.flujo --cuantos 3
    venv\\Scripts\\python.exe -m reels.flujo --localidad Junin
    venv\\Scripts\\python.exe -m reels.flujo --con-ia           # guion redactado por Claude
"""
import argparse
import glob
import json
import os
import re
import time
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from reels import cercania as CER
from reels import declaracion as DE
from reels import dia as DIA
from reels import escala as ESC
from reels import frescura as FR
from reels import geografia as GEO
from reels import guion as G
from reels import reel_bot as R
from reels import limpieza as L
from reels import ledger as LD
from reels import relevamiento as RV
from scraper import fetch

import entorno

RAIZ = Path(__file__).resolve().parent.parent
SALIDA_REELS = RAIZ / "salida_reels"
SITIO = "www.diariolacampaña.com.ar"   # la web del diario, donde se manda a la gente

# Prioridad de tipos: qué hecho rinde más en un reel. Un homicidio o un siniestro fatal
# paran el scroll; una causa judicial en trámite, no. Se usa para ELEGIR cuáles de las
# ~300 notas del día merecen reel, que es la decisión de fondo de todo esto.
PESO_TIPO = {
    "homicidio": 100, "accidente_vial": 90, "incendio": 85, "narcotrafico": 80,
    "robo": 75, "violencia_genero": 70, "desaparicion": 70, "muerte_dudosa": 65,
    "abuso_sexual": 60, "operativo_policial": 55, "estafa": 50, "suicidio": 30,
    "judicial": 40, "otro_policial": 35,
    # Pedido del editor (27/09): las alertas meteorológicas generan mucho tráfico.
    "alerta_meteorologica": 85,
}
# Cuánto pesa la escala de importancia: el doble, para que un robo con video no le gane a un hecho más grave con foto.
PESO_ESCALA = 2
PESO_GRAVEDAD = {"fatal": 40, "grave": 25, "media": 10, "leve": 0}

# FORMATO EN INSTAGRAM Y FACEBOOK (24/10/2026, pedido del editor: «policiales scrappeados: cambiarlo a formato
# carrusel estilo deslizá y leé»): la portada con la foto real del hecho y 3 a 5 láminas de texto (las mismas
# placas del carrusel explicativo de nacionales). El reel se sigue armando: va a YouTube como Short y a la
# nota de la web. POL_FORMATO=reel vuelve al reel en las redes.
# 31/10/2026, pedido del editor: «transformar los policiales scrappeados como reels». De fábrica vuelve el REEL
# en Instagram y Facebook; POL_FORMATO=carrusel vuelve al carrusel.
TITULOS_RESPALDO = ("Qué pasó", "Los detalles", "La investigación", "Cómo sigue", "Lo que se sabe")


def formato_redes() -> str:
    """02/11/2026 («volver carrusel los reels de policiales»): de fábrica CARRUSEL «deslizá y leé» en Instagram y
    Facebook (como del 24/10 al 31/10); POL_FORMATO=reel vuelve al reel. Desde el 06/11/2026, en Facebook el
    carrusel sale como link a la nota (reels/publicador.py, publicar_nota_facebook)."""
    return "reel" if (os.environ.get("POL_FORMATO") or "").strip().lower() == "reel" else "carrusel"


def laminas_de(g: dict) -> list:
    """Las láminas del guion; si la IA no las escribió (o vinieron menos de 2), los párrafos de la nota de
    la web desde el segundo (el primero ya lo cuenta la portada), con títulos genéricos."""
    laminas = [l for l in (g.get("laminas") or []) if l.get("titulo") and l.get("texto")]
    if len(laminas) >= 2:
        return laminas[:5]
    parrafos = [p.strip() for p in (g.get("nota_web") or "").split("\n\n") if len(p.strip()) >= 60][1:]
    return [{"titulo": t, "texto": x[:320]} for t, x in zip(TITULOS_RESPALDO, parrafos)][:4]


def volanta_de_portada(volanta: str, titular: str) -> tuple:
    """(volanta, titular) para la PORTADA del carrusel (15/11/2026, pedido del editor: «la misma estética de la
    volanta que ponés en los carruseles»: chica, arriba del título y sin dos puntos). El titular de policiales
    arranca con el lugar («Junín: un repartidor…»): ese «Junín» pasa a la volanta si ella no lo dice ya, y el
    título queda sin él y con mayúscula. La web y los textos de las redes no cambian."""
    from nacionales.filtro import norm
    volanta, titular = (volanta or "").strip().rstrip(":").strip(), (titular or "").strip()
    lugar, sep, resto = titular.partition(":")
    if not (sep and lugar.strip() and resto.strip() and len(lugar.split()) <= 4):
        return volanta, titular
    lugar, resto = lugar.strip(), resto.strip()
    if norm(lugar) not in norm(volanta):
        volanta = f"{lugar} · {volanta}" if volanta else lugar
    return volanta, resto[:1].upper() + resto[1:]


def armar_carrusel(g: dict, foto, carpeta: Path, nombre: str) -> list:
    """Portada + láminas, 1080x1350, en `carpeta`. [] si no alcanza para un carrusel (menos de 3)."""
    from nacionales import placa as P
    laminas = laminas_de(g)
    total = 1 + len(laminas)
    if total < 3:
        return []
    semilla = sum(ord(c) for c in nombre)
    volanta, titular = volanta_de_portada(g.get("volanta") or "", g["titular"])
    slides = [str(P.slide_carrusel("Policiales", volanta, titular, g.get("bajada") or "",
                                   carpeta / f"{nombre}_c01.jpg", sitio=SITIO, idx=1, total=total,
                                   semilla=semilla, foto=foto))]
    for i, l in enumerate(laminas, 2):
        slides.append(str(P.lamina_texto("Policiales", l["titulo"], l["texto"], carpeta / f"{nombre}_c{i:02d}.jpg",
                                         idx=i, total=total, sitio=SITIO, semilla=semilla)))
    return slides


def _ultimo_scrapeo() -> Path | None:
    archivos = sorted(glob.glob(str(RAIZ / "salida" / "policiales_*.json")))
    return Path(archivos[-1]) if archivos else None


# El relevamiento de lo publicado (reels/relevamiento.py, 12/10/2026): lo de los últimos 10 días
# se lee una vez por pasada, y lo que se arma en la pasada se suma a medida que sale.
_PUBLICADO = None
_EN_LA_PASADA = []


def _ya_publicado() -> list:
    global _PUBLICADO
    if _PUBLICADO is None:
        _PUBLICADO = RV.de_publicados(RV.cargar_publicados())
    return _PUBLICADO


def _puntaje(nota: dict) -> float:
    """Cuánto merece un reel esta nota."""
    if ESC.activa():
        p = PESO_ESCALA * ESC.puntos(ESC.de_nota(nota))      # la escala manda (31/12/2026, reels/escala.py)
    else:
        p = PESO_TIPO.get(nota.get("tipo") or "otro_policial", 35)
    p += PESO_GRAVEDAD.get(nota.get("gravedad") or "media", 10)
    p += min((nota.get("score_keywords") or 0), 24)      # el diccionario ya midió intensidad
    if nota.get("imagen"):
        p += 30      # sin foto el reel queda pobre: la que tiene imagen va primero
    if nota.get("video"):
        p += 45      # y el VIDEO del medio más todavía (pedido del editor, 27/09)
    if (nota.get("victimas") or 0) > 0:
        p += 15
    # Cercanía a Chivilcoy (reels/cercania.py): hasta +30, así las cercanas se arman y se
    # publican primero en cada pasada.
    p += 10 * CER.bono_nota(nota)
    return p


# Puntaje mínimo para entrar en la segunda vuelta. El umbral del diccionario es 5 y
# sirve para "revisá esto"; para OCUPAR un lugar en la tanda hace falta más margen.
UMBRAL_RELLENO = 8
# Para las localidades a 50 km o menos (y los hechos en la Ruta 5 o con Chivilcoy), la vara
# de la segunda nota es más baja, a pedido del editor (27/09): en el scrapeo de ese día
# quedaban afuera «Mercedes: la fiesta de estudiantes dejó un apuñalado» o «Escalofriante
# caso en Chacabuco», que el diccionario puntuó 6. Lo que no es policial lo frena igual
# el filtro de temario de la IA (guion.fuera_de_temario).
UMBRAL_RELLENO_CERCANAS = 6

# Cuánto del titular más corto tiene que estar contenido en el otro para darlos por el
# mismo hecho, entre notas de la MISMA localidad. 0,40 salió de medir el caso real:
# el par de Bragado da 0,43 y dos hechos distintos de una misma localidad rara vez
# pasan de 0,25.
CONTENCION_MISMA_LOCALIDAD = 0.40


# ─────────────────────────────────────────────────────────────────────────────
# CADENCIA DE PUBLICACION
# ─────────────────────────────────────────────────────────────────────────────
# Cinco minutos entre posteo y posteo. No es una preferencia estetica: subir cinco
# videos seguidos en el mismo minuto es el patron mas facil de reconocer que tiene
# una cuenta automatizada, y las redes lo tratan como spam mucho antes de mirar el
# contenido. Espaciarlos es lo que hace que una tanda parezca una redaccion
# trabajando y no un script vaciando una cola.
#
# El plan se calcula ACA, al armar la tanda, aunque todavia no exista el paso que
# publica. Dos razones: queda escrito en el lote —o sea que la pasada deja dicho a
# que hora va cada pieza, y se puede revisar antes— y el dia que se conecte TikTok
# el publicador solo tiene que leer `publicar_en`, no volver a decidir nada.
# 30 desde el 13/10/2026 (pedido del editor: «postear 1 reel cada 30 minutos, lo mismo para las otras
# redes»). Antes, 5. Cada pieza sale en todas sus redes juntas, así que en cada red queda un reel cada 30
# minutos como mucho; cuántas entran en una pasada lo decide el publicador (`lugares_en_la_pasada`).
# 18/11/2026: 15, la corrida de policiales sale toda en la hora que mejor rinde (23:00 a 00:15).
# 31/12/2026: 30 otra vez, 5 carruseles de 00:00 a 02:00.
MINUTOS_ENTRE_POSTEOS = 30

# Cuántas notas se ARMAN por pasada cuando no se pide un número (--cuantos 0): el tope de reels
# de la pasada (3) más margen para las que se caen al armar. Variable POLICIALES_ARMAR_POR_PASADA.
# 01/11/2026: 10 (antes 8) para que con 6 lugares sobre de dónde elegir una por localidad.
ARMAR_POR_PASADA_DEFAULT = 10


def armar_por_pasada() -> int:
    try:
        return max(1, int(os.environ.get("POLICIALES_ARMAR_POR_PASADA") or ARMAR_POR_PASADA_DEFAULT))
    except ValueError:
        return ARMAR_POR_PASADA_DEFAULT


def plan_de_publicacion(piezas: list, desde=None, minutos: int = MINUTOS_ENTRE_POSTEOS):
    """Le pone hora de publicacion a cada pieza, separadas `minutos` entre si.

    Solo entran las APTAS: una pieza con objeciones no ocupa un lugar en la cola.
    Si se le diera hora igual, el publicador tendria que acordarse de saltearla, y
    esa es justo la clase de detalle que se olvida.

    Devuelve la cantidad de piezas agendadas. Modifica las piezas en el lugar.
    """
    from datetime import timedelta
    desde = desde or datetime.now()
    agendadas = 0
    for p in piezas:
        if not p.get("apto_para_publicar"):
            p["publicar_en"] = None
            continue
        p["publicar_en"] = (desde + timedelta(minutes=minutos * agendadas)).isoformat(
            timespec="minutes")
        agendadas += 1
    return agendadas


# Qué pasó en el armado, SIEMPRE, aunque no se arme nada: lo lee salud.py. Sin esto, «36
# notas y 0 reels» no distinguía «no había nada nuevo» de «se rompió»: el 28/09 quedaban 2
# notas nuevas con la foto rota en el medio y la pasada salió como falla, culpando a
# Gemini o ffmpeg.
RESUMEN_PASADA = SALIDA_REELS / "_ultima_pasada.json"


def _resumen_pasada(sin_material: int = 0, ya_hechas: int = 0, nuevas: int = 0,
                    piezas: int = 0, descartadas=()):
    RESUMEN_PASADA.parent.mkdir(parents=True, exist_ok=True)
    RESUMEN_PASADA.write_text(json.dumps({
        "cuando": datetime.now().isoformat(timespec="seconds"),
        "sin_material": sin_material, "ya_hechas": ya_hechas, "nuevas": nuevas,
        "piezas": piezas, "descartadas": list(descartadas)}, ensure_ascii=False, indent=2),
        encoding="utf-8")


# MÁS DE UN MEDIO POR LOCALIDAD (pedido del editor, 21/12/2026: «tené en cuenta más medios de Chacabuco que no
# sean el Chacabuquero»). En diciembre, 35 de los 39 hechos de Chacabuco salieron del Chacabuquero, que publica
# mucho y rápido y siempre con foto. El medio que se llevó más de la mitad de los hechos de su localidad en la
# memoria (últimos 7 días, al menos 4) resta CASTIGO_MEDIO_DOMINANTE puntos, y SOLO cuando en la tanda hay
# notas de otro medio de la misma ciudad: así va la del otro medio si es parecida; si no hay otro, el dominante
# sale igual y las ciudades con un solo medio no pierden nada. POL_MEDIO_DOMINANTE=0 lo apaga.
CASTIGO_MEDIO_DOMINANTE = 25
MINIMO_HECHOS_DOMINANTE = 4
DIAS_DOMINANTE = 7


def _dominio(nota: dict) -> str:
    dom = (nota.get("dominio") or "").lower()
    if not dom:
        dom = re.sub(r"^https?://", "", (nota.get("url") or "").lower()).split("/")[0]
    return dom.removeprefix("www.")


def medios_dominantes(hechos: dict | None = None, ahora: float | None = None) -> set:
    """{(localidad, dominio)} del medio que se llevó más de la mitad de los hechos de su localidad."""
    if (os.environ.get("POL_MEDIO_DOMINANTE") or "1").strip() == "0":
        return set()
    hechos = LD._cargar() if hechos is None else hechos
    desde = (time.time() if ahora is None else ahora) - DIAS_DOMINANTE * 86400
    por_loc, por_medio = {}, {}
    for url, h in (hechos or {}).items():
        if ((h or {}).get("cuando") or 0) < desde:
            continue
        loc = ((h or {}).get("localidad") or "").lower()
        dom = _dominio({"url": url})
        if not loc or not dom:
            continue
        por_loc[loc] = por_loc.get(loc, 0) + 1
        por_medio[(loc, dom)] = por_medio.get((loc, dom), 0) + 1
    return {k for k, v in por_medio.items()
            if v >= MINIMO_HECHOS_DOMINANTE and v * 2 > por_loc.get(k[0], 0)}


def _loc(nota: dict) -> str:
    return (nota.get("localidad") or nota.get("localidad_medio") or "").lower()


def _castigo_medio(nota: dict, dominantes: set, con_otro_medio: set) -> float:
    """Solo si en la tanda hay una nota de OTRO medio de la misma localidad (`con_otro_medio`)."""
    loc = _loc(nota)
    return CASTIGO_MEDIO_DOMINANTE if loc in con_otro_medio and (loc, _dominio(nota)) in dominantes else 0


def _localidades_con_otro_medio(notas: list, dominantes: set) -> set:
    """Localidades con un medio dominante que en esta tanda traen también notas de otro medio."""
    salida = set()
    for n in notas:
        loc = _loc(n)
        if any(d[0] == loc for d in dominantes) and (loc, _dominio(n)) not in dominantes:
            salida.add(loc)
    return salida


def elegir(notas: list, cuantos: int, localidad: str = "") -> list:
    """Las mejores `cuantos` notas para hacer reel, sin repetir localidad si se puede.

    Repartir por localidad no es un capricho estético: tres reels seguidos de Junín
    dejan sin cobertura a las otras 27 y el feed se vuelve monotemático.
    """
    if localidad:
        pedidas = {x.strip().lower() for x in localidad.split(",")}
        notas = [n for n in notas
                 if (n.get("localidad_medio") or "").lower() in pedidas
                 or (n.get("localidad") or "").lower() in pedidas]

    dominantes = medios_dominantes()
    otros = _localidades_con_otro_medio(notas, dominantes)
    ordenadas = sorted(notas, key=lambda n: _puntaje(n) - _castigo_medio(n, dominantes, otros), reverse=True)
    elegidas, vistas = [], set()
    for n in ordenadas:                      # primera vuelta: una por localidad
        # La del HECHO, no la del medio. Esto además resuelve solo un problema que el
        # parecido de titulares no alcanzaba a resolver: cuando dos medios de pueblos
        # distintos cubren el MISMO hecho, los titulares pueden no parecerse en nada
        # —«Dictan prisión preventiva al edil libertario» y «Prisión preventiva para
        # el concejal de Bragado acusado de vender drogas» comparten tres palabras—
        # pero los dos son de Bragado, y la regla de una por localidad deja pasar uno
        # solo. Repartiendo por el medio, los dos entraban como localidades distintas.
        loc = (n.get("localidad") or n.get("localidad_medio") or "").lower()
        if loc in vistas:
            continue
        vistas.add(loc)
        elegidas.append(n)
        if len(elegidas) >= cuantos:
            return elegidas
    # Segunda vuelta: completar con una segunda nota de alguna localidad ya usada.
    # Acá hay que ser MÁS exigente que en la primera, no menos, porque lo que entra
    # es lo que quedó abajo en el orden. Sin esto, pedir 14 reels un día que hay 11
    # notas buenas metía las tres peores: en la prueba del 22/09 entró «Presentaron
    # la obra Infancias Robadas en la Casa de la Cultura» —que pasó el diccionario
    # porque la OBRA se llama «Robadas»— y el mismo hecho de Bragado dos veces.
    from reels import ledger as _LD
    huellas = [_LD._huella(n) for n in elegidas]

    for n in ordenadas:
        if len(elegidas) >= cuantos:
            break
        if n in elegidas:
            continue

        # (a) Solo lo que el diccionario dio por policial con holgura. Lo que entró
        #     raspando el umbral no merece un lugar cuando ya hay material mejor.
        umbral = UMBRAL_RELLENO_CERCANAS if CER.bono_nota(n) >= CER.BONO_CERCANA else UMBRAL_RELLENO
        if (n.get("score_keywords") or 0) < umbral:
            continue

        h = _LD._huella(n)
        # Si entra por la vara baja de las cercanas, el titular tiene que poder compararse
        # con los demás: «PRISIÓN PREVENTIVA PARA DÍAZ» (3 palabras útiles) repetía un
        # hecho ya elegido y el control de abajo no lo veía por corto.
        if (n.get("score_keywords") or 0) < UMBRAL_RELLENO and len(h) < 4:
            continue

        # (b) Y que no sea un hecho que ya está en la tanda. Dos medios distintos
        #     titulan el mismo hecho muy distinto —«Dictan prisión preventiva al edil
        #     libertario Díaz» y «Prisión preventiva para el concejal de Bragado
        #     acusado de vender drogas» comparten tres palabras de trece— así que el
        #     parecido general no alcanza. Lo que sí discrimina es que esas tres
        #     palabras son las DISTINTIVAS: acá se mide cuánto del titular más corto
        #     está contenido en el otro, y solo entre notas de la misma localidad,
        #     donde dos hechos del mismo día que comparten casi todo el vocabulario
        #     casi siempre son el mismo hecho contado dos veces.
        loc_n = (n.get("localidad") or n.get("localidad_medio") or "").lower()
        repetida = False
        for m, hm in zip(elegidas, huellas):
            loc_m = (m.get("localidad") or m.get("localidad_medio") or "").lower()
            if _LD._se_parecen(h, hm):
                repetida = True
                break
            if loc_n and loc_n == loc_m and len(h) >= 4 and len(hm) >= 4:
                contencion = len(h & hm) / min(len(h), len(hm))
                if contencion >= CONTENCION_MISMA_LOCALIDAD:
                    repetida = True
                    break
        if repetida:
            continue

        elegidas.append(n)
        huellas.append(h)
    return elegidas


_error_foto = ""       # por qué no bajó la última foto (para el motivo del descarte)


def _bajar_foto(url: str, destino: Path) -> Path | None:
    global _error_foto
    _error_foto = ""
    if not url:
        return None
    try:
        r = httpx.get(url, timeout=30, follow_redirects=True,
                      headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
        if r.status_code >= 400 or not r.content:
            _error_foto = f"HTTP {r.status_code}" if r.status_code >= 400 else "vino vacía"
            return None
        destino.write_bytes(r.content)
        return destino
    except Exception as e:
        _error_foto = type(e).__name__
        return None


# Una foto más chica que esto se ve pixelada estirada a 1080 de ancho, y se descarta
# (pedido del editor, 27/09: el reel de Chacabuco salió con una de 72x72, la miniatura que
# da el RSS de Blogger). Las de hoy iban de 442x248 a 1672x941.
FOTO_MIN_LADO_MAYOR = 400
FOTO_MIN_LADO_MENOR = 200


def _tamanio(ruta: Path):
    try:
        from PIL import Image
        with Image.open(ruta) as im:
            return im.size
    except Exception:
        return None


def _foto_usable(nota: dict, destino: Path) -> tuple:
    """(ruta, url, motivo): la foto de la nota si tiene tamaño para un reel.

    Primero la de la nota con la URL mejorada (fetch.mejorar_imagen pide el tamaño
    original a WordPress, los CDN y Blogger). Si igual es chica, la foto principal de la
    página (og:image), que suele ser la grande. Si ninguna sirve: (None, "", motivo)."""
    probadas, motivo = set(), ""
    candidatas = [nota.get("imagen")]
    for i in range(2):
        for url in candidatas:
            url = fetch.mejorar_imagen(url or "")
            if not url or url in probadas:
                continue
            probadas.add(url)
            if not _bajar_foto(url, destino):
                motivo = motivo or ("La imagen que declara la nota no se pudo bajar"
                                    + (f" ({_error_foto})." if _error_foto else "."))
                continue
            t = _tamanio(destino)
            if t and max(t) >= FOTO_MIN_LADO_MAYOR and min(t) >= FOTO_MIN_LADO_MENOR:
                return destino, url, ""
            motivo = (f"La foto es demasiado chica ({t[0]}x{t[1]}): se vería pixelada."
                      if t else "La imagen que declara la nota no se pudo abrir.")
        if i == 0:                               # segunda vuelta: la foto de la página
            d = fetch.detalle(nota.get("url") or "", permitir_navegador=False)
            candidatas = [d.get("imagen")] if d.get("ok") else []
    destino.unlink(missing_ok=True)
    return None, "", motivo or "La nota no trae imagen."


# Tope de descarga del video. Un clip de nota local pesa 2-15 MB; arriba de esto
# suele ser una pelicula entera mal enlazada o un stream, y no vale la pena esperarlo
# para despues usar 8 segundos.
MAX_VIDEO_MB = 150          # el video del medio va entero desde el 18/10/2026 (antes 60 y 15 s mudos)
# Ningún reel con un video de más de 3 minutos (pedido del editor, 21/10/2026): uno más largo no se usa
# (el video no se corta: la pieza sigue con la foto, o no sale si necesitaba el video). REEL_VIDEO_MAX_SEG.
MAX_VIDEO_SEG = 180


def max_video_seg() -> float:
    try:
        return float(os.environ.get("REEL_VIDEO_MAX_SEG") or MAX_VIDEO_SEG)
    except ValueError:
        return MAX_VIDEO_SEG


def _duracion(video) -> float:
    """Segundos del video (0 si no hay o no se pudo medir)."""
    if not video:
        return 0.0
    try:
        from reels import reel_bot as R
        return round(float(R.motor().duration_seconds(Path(video)) or 0), 1)
    except Exception:                                  # noqa: BLE001 — sin poder medirlo, cuenta como largo
        return 0.0


def _dura_demasiado(video: Path) -> bool:
    try:
        from reels import reel_bot as R
        return float(R.motor().duration_seconds(video) or 0) > max_video_seg()
    except Exception:                                  # noqa: BLE001 — sin poder medirlo, no se frena
        return False


HLS_BANDA = 2_500_000         # la versión que se baja de un video en trozos (Crónica): hasta 720p


def _es_hls(url: str) -> bool:
    return (url or "").split("?")[0].lower().endswith(".m3u8")


def _variante_hls(lista: str, url: str) -> str:
    """De la lista de versiones (.m3u8), la mejor que no pase HLS_BANDA. Si no es una lista de versiones, la misma URL."""
    from urllib.parse import urljoin
    versiones = [(int(b), urljoin(url, u.strip())) for b, u in
                 re.findall(r"#EXT-X-STREAM-INF:[^\n]*?\bBANDWIDTH=(\d+)[^\n]*\n+([^#\s][^\n]*)", lista or "")]
    if not versiones:
        return url
    abajo = [v for v in versiones if v[0] <= HLS_BANDA]
    return (max(abajo) if abajo else min(versiones))[1]


def _bajar_hls(url: str, destino: Path) -> Path | None:
    """Un video que el medio sirve en trozos (HLS, 16/12/2026: Crónica), unido en un MP4 sin recomprimir."""
    try:
        r = httpx.get(url, timeout=30, follow_redirects=True,
                      headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
        r.raise_for_status()
        orden = [R.motor()._ffmpeg(), "-y", "-loglevel", "error", "-i", _variante_hls(r.text, str(r.url)),
                 "-map", "0:v:0", "-map", "0:a:0?", "-c", "copy", "-movflags", "+faststart",
                 "-t", str(max_video_seg() + 5), "-fs", str(MAX_VIDEO_MB * 1024 * 1024), str(destino)]
        hecho = subprocess.run(orden, capture_output=True, timeout=300)
        if hecho.returncode or not destino.is_file() or destino.stat().st_size <= 10240 or _dura_demasiado(destino):
            destino.unlink(missing_ok=True)
            return None
        return destino
    except Exception:                                  # noqa: BLE001 — sin el video, la pieza sigue como si no tuviera
        destino.unlink(missing_ok=True)
        return None


def _bajar_video(url: str, destino: Path) -> Path | None:
    """Baja el video de la nota, si pesa lo razonable.

    Se descarga por trozos y mirando el tamaño a medida que entra, porque el
    Content-Length miente o no viene: sin el corte, una URL mal puesta puede tener
    a la corrida bajando cientos de megas.
    """
    if not url:
        return None
    if _es_hls(url):
        return _bajar_hls(url, Path(destino))
    try:
        tope = MAX_VIDEO_MB * 1024 * 1024
        with httpx.stream("GET", url, timeout=60, follow_redirects=True,
                          headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}) as r:
            if r.status_code >= 400:
                return None
            total = 0
            with open(destino, "wb") as fh:
                for trozo in r.iter_bytes(65536):
                    total += len(trozo)
                    if total > tope:
                        fh.close()
                        destino.unlink(missing_ok=True)
                        return None
                    fh.write(trozo)
        if total <= 10240:                             # menos de 10 KB no es un video
            return None
        if _dura_demasiado(destino):                   # más de 3 minutos: no va (21/10/2026)
            destino.unlink(missing_ok=True)
            return None
        return destino
    except Exception:
        destino.unlink(missing_ok=True)
        return None


def _slug(texto: str, n: int = 40) -> str:
    limpio = re.sub(r"[^a-z0-9]+", "-", (texto or "").lower())
    return limpio.strip("-")[:n] or "nota"


# Cuánto del texto completo de la nota lee la IA. Las notas de estos medios van de 500 a 5.000
# caracteres; 4.000 alcanza para todas menos las crónicas largas, y es poco para el modelo.
TOPE_TEXTO_COMPLETO = 4000


def material(nota: dict) -> dict:
    """Vuelve a bajar la nota para tener CUERPO con el que redactar.

    El scrapeo no guarda el texto original (Ley 11.723, mismo criterio que NoticIAs):
    en la salida quedan titular, link y fecha. Pero para escribir una bajada y un pie
    que no repitan el titular hace falta el cuerpo, así que se baja acá, se usa para
    redactar, y NO se persiste: a la carpeta de revisión solo va el texto propio.
    """
    d = fetch.detalle(nota.get("url") or "", permitir_navegador=False)
    if not d.get("ok"):
        return nota
    # El TEXTO COMPLETO va aparte y solo lo lee la IA del guion (pedido del editor, 10/10:
    # «no obviar nombres, edades, lugares o info crucial»). Hasta ese día, si el RSS traía
    # resumen, la IA leía SOLO ese resumen de una o dos oraciones: la edad de la víctima, los
    # autos, la calle o el hospital nunca le llegaban. El resumen sigue mandando para lo
    # demás (la localidad del arranque, el guion por reglas), porque el volcado del cuerpo a
    # veces trae al final la nota de al lado.
    completo = (d.get("cuerpo") or "")[:TOPE_TEXTO_COMPLETO]
    if d.get("audio") and not nota.get("audio"):
        # El audio de la nota (declaraciones, 10/10/2026): el scrapeo no siempre baja la nota
        # entera (con copete y fecha del RSS no la abre), acá sí.
        nota = dict(nota, audio=d["audio"])
    if nota.get("resumen"):
        return dict(nota, texto_completo=completo) if completo else nota
    # og:description primero: es el resumen que escribio el medio, corto y del tema. El
    # volcado del cuerpo se usa solo si no hay, porque en varios sitios trae la nota de
    # al lado y la bajada termina hablando de otra cosa.
    texto = d.get("descripcion") or ""
    if len(texto) < 80 and d.get("cuerpo"):
        texto = d["cuerpo"]
    nota = dict(nota, texto_completo=completo) if completo else nota
    return dict(nota, cuerpo=texto[:1500]) if texto else nota


def lugar_del_hecho(g: dict, nota: dict) -> tuple:
    """(lugar, evaluación) del hecho. Con el guion de la IA, el lugar que ella leyó en la nota
    (`lugar_del_hecho`), controlado contra el texto; sin IA (guion por reglas, que igual no se
    publica), la localidad del padrón que resolvió el guion."""
    if isinstance(g.get("lugar_del_hecho"), dict):
        texto = " ".join(str(nota.get(k) or "") for k in ("titulo", "resumen", "copete", "cuerpo",
                                                          "texto_completo"))
        lugar = GEO.lugar_de_la_ia(g["lugar_del_hecho"], texto, nota.get("localidad") or "")
    else:
        lugar = dict(GEO.ubicar(g.get("localidad_hecho") or nota.get("localidad")
                                or nota.get("localidad_medio") or ""), segun="padron")
    return lugar, GEO.evaluar(lugar)


def procesar(nota: dict, carpeta: Path, usar_ia: bool, idx: int,
             hacer_video: bool = True, preferir: str = "") -> dict:
    """Una nota → guion + placa + descripción. Devuelve el informe de la pieza."""
    # La imagen PRIMERO y el guion después, aunque parezca al revés. Si la nota se
    # queda sin imagen, la pieza no se arma; redactando antes se habría gastado una
    # llamada a la IA para un guion que nadie va a usar.
    #
    # El VIDEO tiene prioridad sobre la foto: un reel con imágenes en movimiento
    # retiene mucho más que una foto quieta. Si el medio publicó uno propio,
    # ese va al reel y la foto queda de respaldo.
    tmp_dir = Path(tempfile.gettempdir())
    clip = _bajar_video(nota.get("video") or "", tmp_dir / f"reel_clip_{idx}.mp4")

    tmp = tmp_dir / f"reel_foto_{idx}.jpg"
    foto = None
    if clip and not R.cuadro_de_video(clip, tmp_dir / f"reel_cuadro_{idx}.jpg"):
        clip = None          # un video del que no sale ni un cuadro no se puede usar
    if clip:
        # 10/12/2026: sin la placa de cierre del medio (reels/placa_medio.py; VIDEO_SIN_PLACA_MEDIO=0).
        from reels import placa_medio as PM
        PM.quitar(clip, nota.get("medio") or "", nota.get("titulo") or "")
    # La foto se baja igual aunque haya video: si el motor no puede con el clip, el
    # reel se arma con la foto en vez de perder la pieza.
    foto, imagen_usada, sin_foto = _foto_usable(nota, tmp)

    # El filtro de la tanda mira que la nota DECLARE una imagen; esto comprueba que la
    # imagen realmente se pueda bajar y tenga tamaño. Un enlace roto, un 403 o una
    # miniatura de 72x72 dejan la placa igual de mal que no tener foto: no se arma.
    if not foto and not clip:
        return {"orden": idx, "descartada": True,
                "por_que_no": sin_foto,
                "localidad": nota.get("localidad_medio"), "medio": nota.get("medio"),
                "titulo": nota.get("titulo"), "url_original": nota.get("url")}

    nota = material(nota)
    # La COMPETENCIA (15/11/2026, reels/competencia.py): una nota copiada de La Razón de Chivilcoy, La Gaceta del
    # Oeste, DeChivilcoy o Chivilcoy al Día no sale. Antes del guion: no se gasta la IA.
    from reels import competencia as COMP
    rival = COMP.de_la_nota(nota)
    if rival:
        return {"orden": idx, "descartada": True, "competencia": rival, "por_que_no": COMP.motivo(rival),
                "localidad": nota.get("localidad_medio"), "medio": nota.get("medio"),
                "titulo": nota.get("titulo"), "url_original": nota.get("url")}
    g = G.generar(nota, usar_ia=usar_ia, preferir=preferir, sitio=SITIO)

    # ¿El guion cuenta el hecho de ESTA nota? La foto y el enlace son de ella: si la IA leyó otra
    # noticia de la página, no sale. Antes de gastar en el resto.
    otro_hecho = "" if g.get("fuera_de_temario") else G.guion_de_otro_hecho(g, nota)
    if otro_hecho:
        return {"orden": idx, "descartada": True, "por_que_no": otro_hecho,
                "localidad": nota.get("localidad_medio"), "medio": nota.get("medio"),
                "titulo": nota.get("titulo"), "url_original": nota.get("url")}

    # Se lee al otro día (31/12/2026, reels/dia.py): una alerta del tiempo que ya venció no sale.
    vencida = "" if g.get("fuera_de_temario") else DIA.alerta_vencida(g, nota.get("texto_completo") or "")
    if vencida:
        return {"orden": idx, "descartada": True, "por_que_no": vencida,
                "localidad": nota.get("localidad_medio"), "medio": nota.get("medio"),
                "titulo": nota.get("titulo"), "url_original": nota.get("url")}

    # Radio de 100 km desde Chivilcoy (17/10/2026, reels/geografia.py). Cuenta dónde OCURRIÓ el
    # hecho, que lo lee la IA de la nota entera; antes de gastar en el video.
    lugar, geo = lugar_del_hecho(g, nota)
    if not g.get("fuera_de_temario") and not geo["elegible"]:
        return {"orden": idx, "descartada": True, "geografia": geo["estado"], "por_que_no": geo["motivo"],
                "lugar_hecho": lugar, "geo": geo,
                "localidad": nota.get("localidad_medio"), "medio": nota.get("medio"),
                "titulo": nota.get("titulo"), "url_original": nota.get("url")}

    # ¿Este HECHO ya se publicó, o ya salió en esta pasada, contado por otro medio? (pedido del
    # editor, 12/10/2026: el robo del Cementerio Judío de Carlos Casares salió dos veces, una por
    # La Trocha y otra por Diario Junín). Se mira con el guion ya escrito —el titular nuestro, el
    # pueblo del hecho— y antes de gastar en el reel.
    ficha = RV.ficha(g.get("titular"), g.get("bajada"), g.get("localidad_hecho") or nota.get("localidad"),
                     nota.get("titulo"), nota.get("url"), datetime.now().isoformat(timespec="seconds"),
                     g.get("descripcion_final"))
    if not g.get("fuera_de_temario"):
        rep = RV.repetida(ficha, _ya_publicado() + _EN_LA_PASADA,
                          usar_ia=g.get("via", "").startswith(("claude", "gemini")))
        if rep:
            return {"orden": idx, "descartada": True, "repetida": True, "por_que_no": RV.motivo(rep),
                    "localidad": nota.get("localidad_medio"), "medio": nota.get("medio"),
                    "titulo": nota.get("titulo"), "url_original": nota.get("url")}

    # ¿La foto (o el video) trae la marca de agua de la competencia? (15/11/2026: Junín 24 publicó el choque de
    # Chivilcoy con la foto de La Razón). Después de los descartes baratos, para no gastar la IA de más.
    if not g.get("fuera_de_temario"):
        cuadro = tmp_dir / f"reel_cuadro_{idx}.jpg"
        rival = COMP.en_imagen([foto, cuadro if clip and cuadro.is_file() else None])
        if rival:
            print(f"   descartada: la imagen tiene la marca de {rival}", flush=True)
            return {"orden": idx, "descartada": True, "competencia": rival,
                    "por_que_no": COMP.motivo(rival) + " (marca en la imagen)",
                    "localidad": nota.get("localidad_medio"), "medio": nota.get("medio"),
                    "titulo": nota.get("titulo"), "url_original": nota.get("url")}

    # ¿El video es de ESTE hecho? (14/11/2026, reels/control_video.py): la página de un medio puede traer el
    # de otra nota. Si no corresponde, la pieza sale con la foto (y sin reel de prueba, que pide video).
    control_video = None
    if clip and hacer_video:
        from reels import control_video as CV
        control_video = CV.controlar(clip, nota.get("titulo") or g.get("titular") or "", g.get("bajada") or "",
                                     " ".join(str(nota.get(k) or "") for k in ("resumen", "copete", "cuerpo")),
                                     nota.get("video_titulo") or "", carpeta=tmp_dir)
        if not control_video["ok"]:
            print(f"   video descartado: «{(g.get('titular') or '')[:60]}»: {control_video['motivo']}", flush=True)
            clip = None
            if not foto:
                return {"orden": idx, "descartada": True, "por_que_no": control_video["motivo"],
                        "localidad": nota.get("localidad_medio"), "medio": nota.get("medio"),
                        "titulo": nota.get("titulo"), "url_original": nota.get("url")}

    nombre = f"{idx:02d}_{_slug(nota.get('localidad_medio'))}_{_slug(g['titular'], 30)}"
    img = carpeta / f"{nombre}.jpg"
    avisos = []
    # Que el hecho sea de otra localidad que la del medio no rompe la pieza, pero hay
    # que verlo: cambia la volanta, el hashtag y el "Más noticias de" del posteo.
    if g.get("aviso_localidad"):
        avisos.append(g["aviso_localidad"])

    # El reel y su cuadro fijo los arma el MOTOR DEL BOT (reels/reel_bot.py): la misma
    # estética que los reels del diario, decidida en el bot. El .jpg queda al lado del .mp4.
    vid = None
    # Si el reel sale 4:5 (material horizontal), el bloque de abajo va blanco o grafito,
    # ALTERNADO con el del posteo anterior (pedido del editor, 12/10/2026).
    tema = R.proximo_tema()
    # DECLARACIÓN (10/10/2026, pedido del editor): si la nota trae un AUDIO, el reel es el de la
    # declaración —el audio con la foto o el video de la nota, quién habla y frases—. Solo con el
    # guion de la IA y si se sabe quién habla; si no, el reel de siempre.
    decl = None
    if (hacer_video and nota.get("audio") and not g.get("fuera_de_temario")
            and g.get("via", "").startswith(("claude", "gemini"))):
        try:
            decl = DE.preparar(nota, g, tmp_dir, f"reel_{idx}")
            vid = R.armar_declaracion(decl, carpeta / f"{nombre}.mp4", foto=None if clip else foto,
                                      clip=clip, respaldo=g["titular"], tema=tema)
            vid["portada"] = R.portada(g, Path(vid["archivo"]), foto=foto, clip=clip,
                                       tema=vid.get("tema") or tema)
            g["descripcion_final"] = DE.caption_con_escucha(g["descripcion_final"], decl["nombre"])
        except (DE.DeclaracionError, R.ReelError) as e:
            avisos.append(f"La nota trae un audio pero no salió el reel de declaración: {e}")
            decl, vid = None, None
        except Exception as e:                      # noqa: BLE001 — nunca se pierde la pieza por esto
            avisos.append(f"El reel de declaración falló ({type(e).__name__}: {e}); va el de siempre.")
            decl, vid = None, None
    # Lo que la IA dijo que no es policial no se va a publicar: no vale la pena armarle
    # el video (ni subirlo como artefacto). Queda el JSON con el motivo.
    if vid:
        pass                                        # ya salió el reel de la declaración
    elif hacer_video and not g.get("fuera_de_temario"):
        try:
            vid = R.armar(g, carpeta / f"{nombre}.mp4", foto=None if clip else foto, clip=clip,
                          tema=tema, foto_tapa=foto)
        except R.ReelError as e:
            vid = {"error": str(e)}
            if clip and foto:
                try:
                    vid = R.armar(g, carpeta / f"{nombre}.mp4", foto=foto, tema=tema)
                    avisos.append(f"El video del medio no se pudo usar ({e}); va la foto.")
                except R.ReelError as e2:
                    vid = {"error": str(e2)}
    if isinstance(vid, dict) and vid.get("tema"):
        R.anotar_tema(vid["tema"])
    if vid:
        pass
    elif foto:
        try:
            R.placa_fija(g, foto, img)
        except Exception as e:
            avisos.append(f"No se pudo armar la vista fija: {type(e).__name__}: {e}")
    # El carrusel de Instagram y Facebook (24/10/2026). La portada lleva la foto real; si el medio solo
    # trajo video, un cuadro del video.
    slides = []
    if formato_redes() == "carrusel" and not g.get("fuera_de_temario"):
        tapa = foto or R.cuadro_de_video(clip, tmp_dir / f"reel_cuadro_{idx}.jpg") if clip else foto
        try:
            slides = armar_carrusel(g, tapa, carpeta, nombre)
        except Exception as e:                      # noqa: BLE001 — sin carrusel, sale el reel
            avisos.append(f"No se pudo armar el carrusel ({type(e).__name__}: {e}); va el reel.")
        if not slides:
            avisos.append("No alcanzó el texto para un carrusel: en Instagram y Facebook va el reel.")

    # El camino SIN IA copia oraciones del medio tal cual y arma el zocalo truncando el
    # titular. Sirve para VER el flujo, no para publicar: publicar texto copiado del medio
    # de origen es otra cosa que resumirlo con palabras propias. Queda marcado en el JSON
    # para que ningun paso posterior lo tome por publicable.
    # Dos condiciones, y las dos hacen falta. La primera es QUIEN lo escribio: por
    # reglas no es publicable, porque la bajada repite oraciones del medio de origen.
    objeciones = []
    if not g.get("via", "").startswith(("claude", "gemini")):
        objeciones.append(
            "Guion armado por reglas: la bajada reproduce oraciones del medio de origen y "
            "el zocalo es un recorte del titular. Hay que generarlo con --con-ia.")

    # La segunda es QUE dice. Un campo vacio deja un hueco en la placa, y como no hay
    # nadie revisando antes de que salga, el hueco se publica. Paso de verdad en una
    # corrida: la bajada salio en blanco y la pieza no objeto nada. El guion por IA
    # cae a los campos del guion por reglas cuando el modelo deja uno vacio, asi que
    # el agujero llega igual aunque haya escrito la IA.
    # (El zócalo ya no se chequea: la estética del bot no lo dibuja.)
    for campo, minimo in (("titular", 15), ("volanta", 3), ("bajada", 25)):
        if len((g.get(campo) or "").strip()) < minimo:
            objeciones.append(f"El campo '{campo}' quedo vacio o demasiado corto: "
                              f"en la placa se ve como un hueco.")

    # La tercera: que SEA del temario. El diccionario del scraper deja pasar notas que no
    # son policiales (el 27/09, una alerta meteorológica); la IA, que lee la nota entera
    # para redactar, lo decide en la misma llamada. Ver guion.fuera_de_temario().
    if g.get("fuera_de_temario"):
        objeciones.append(f"No es del temario de policiales (según la IA): "
                          f"{g['fuera_de_temario']}")

    # La cuarta: que no se note la copia (pedido del editor, 03/10). guion.guion_ia ya le
    # pidió a la IA que reescribiera lo calcado; si aun así quedó una frase larga del medio,
    # no sale. Un tramo más corto o el nombre del medio quedan como aviso.
    copia = g.get("copia") or {}
    if copia.get("racha", 0) >= G.UMBRAL_COPIA_BLOQUEO:
        objeciones.append(f"El {copia['campo']} copia {copia['racha']} palabras seguidas de la "
                          f"nota original («{copia['tramo'][:90]}»), aun después de pedir que "
                          f"lo reescriba.")
    elif copia.get("racha", 0) >= G.UMBRAL_COPIA:
        avisos.append(f"El {copia['campo']} repite {copia['racha']} palabras seguidas del "
                      f"original: «{copia['tramo'][:90]}».")
    if copia.get("nombra_medio"):
        avisos.append("El texto nombra al medio de origen.")

    apto = not objeciones
    pieza = {
        "orden": idx,
        "apto_para_publicar": apto,
        "por_que_no": " ".join(objeciones),
        "localidad": nota.get("localidad_medio"),
        "medio": nota.get("medio"),
        "tipo": nota.get("tipo") or g.get("tipo") or "(sin clasificar)",
        "gravedad": nota.get("gravedad") or "(sin clasificar)",
        "puntaje": round(_puntaje(nota), 1),
        "url_original": nota.get("url"),
        "titulo_medio": nota.get("titulo") or "",
        "tenia_foto": bool(foto),
        "tenia_video": bool(clip),
        "video_control": control_video,
        # Cuánto dura el video del medio (01/11/2026): el publicador pone primero los de hasta 1 min 30 s.
        "video_seg": _duracion(clip),
        "tenia_audio": bool(nota.get("audio")),
        "declaracion": ({k: decl.get(k) for k in ("nombre", "cargo", "frases", "tramo", "url_audio",
                                                  "duracion_audio", "transcripcion")} if decl else None),
        "guion": {k: g[k] for k in ("volanta", "titular", "bajada", "zocalo", "pie", "via")},
        "copia": copia,
        "descripcion_tiktok": g["descripcion_final"],
        # Para la nota de la web (reels/web.py) y para elegir qué va a Instagram.
        "viral": g.get("viral", 5),
        "web": {"titulo": g.get("titulo_web") or g["titular"],
                "cuerpo": g.get("nota_web") or g["bajada"]},
        "imagen_url": imagen_usada or nota.get("imagen") or "",
        "localidad_hecho": g.get("localidad_hecho") or nota.get("localidad") or "",
        # Dónde ocurrió y a cuántos km de Chivilcoy (reels/geografia.py): lo vuelve a mirar el
        # publicador y queda en la memoria para auditar la selección.
        "lugar_hecho": lugar,
        "geo": geo,
        # Hora de publicación en el medio (UTC): Facebook e Instagram llevan la del momento.
        "publicado": FR.publicado_utc(nota),
        "placa": str(img),
        "video": vid,
        # «carrusel» (portada + láminas, `slides`) o «reel» en Instagram y Facebook (24/10/2026).
        "formato": "carrusel" if slides else "reel",
        "slides": slides,
        "estetica": f"bot {R.origen()}",
        "avisos": avisos,
    }
    # La ruta queda guardada porque este archivo se reescribe mas tarde, cuando se
    # calcula el plan de publicacion: la hora de cada pieza se sabe recien al final,
    # con la tanda entera armada, y tiene que quedar tambien en el .json de la pieza
    # y no solo en el lote.
    if apto:
        _EN_LA_PASADA.append(ficha)
    pieza["_json"] = str(carpeta / f"{nombre}.json")
    (carpeta / f"{nombre}.json").write_text(
        json.dumps(pieza, ensure_ascii=False, indent=2), encoding="utf-8")
    return pieza


def _auditar(scrapeadas: int, lejanas: list, sin_material: int, ya_hechas: int, piezas: list,
             descartadas: list):
    """El armado de la pasada en estado/auditoria.json (panel editorial, 17/10/2026)."""
    from reels import auditoria as AU
    fuera = [{"titulo": (n.get("titulo") or "")[:110], "localidad": ev.get("nombre"),
              "km": ev.get("distancia_km"), "motivo": ev.get("motivo"), "etapa": "antes del guion"}
             for n, ev in lejanas]
    fuera += [{"titulo": (d.get("titulo") or "")[:110], "localidad": (d.get("geo") or {}).get("nombre"),
               "km": (d.get("geo") or {}).get("distancia_km"), "motivo": d.get("por_que_no"),
               "etapa": "con el guion"}
              for d in descartadas if d.get("geografia") == "fuera_de_radio"]
    AU.anotar("armado", {
        "notas_scrapeadas": scrapeadas, "sin_foto_ni_video": sin_material, "ya_tuvieron_reel": ya_hechas,
        "fuera_de_radio": fuera,
        "pendientes_ubicacion": [{"titulo": (d.get("titulo") or "")[:110], "motivo": d.get("por_que_no")}
                                 for d in descartadas if d.get("geografia") == "pendiente"],
        "repetidas": [{"titulo": (d.get("titulo") or "")[:110], "motivo": d.get("por_que_no")}
                      for d in descartadas if d.get("repetida")],
        "otras_descartadas": [{"titulo": (d.get("titulo") or "")[:110], "motivo": d.get("por_que_no")}
                              for d in descartadas if not d.get("repetida") and not d.get("geografia")],
        "armadas": [{"titular": (p.get("guion") or {}).get("titular"), "localidad": (p.get("geo") or {}).get("nombre")
                     or p.get("localidad_hecho"), "km": (p.get("geo") or {}).get("distancia_km"),
                     "banda": (p.get("geo") or {}).get("banda"), "viral": p.get("viral"),
                     "apta": p.get("apto_para_publicar"), "por_que_no": p.get("por_que_no") or ""}
                    for p in piezas],
    })


def main():
    ap = argparse.ArgumentParser(description="FASE 1 — genera reels de policiales. NO publica.")
    ap.add_argument("--cuantos", type=int, default=5,
                    help="cuántos reels generar; 0 = TODAS las notas que sirvan (sin tope)")
    ap.add_argument("--localidad", help="filtra por localidad (separadas por coma)")
    ap.add_argument("--con-ia", action="store_true",
                    help="el guion lo redacta la IA (Gemini gratis si hay claves; si no, Claude)")
    ap.add_argument("--proveedor", choices=["gemini", "claude"], default="",
                    help="forzar proveedor. Vacío = Gemini si hay claves (gratis)")
    ap.add_argument("--cadencia", action="store_true",
                    help=f"agendar las piezas cada {MINUTOS_ENTRE_POSTEOS} min "
                         f"(para la automatizacion; en una corrida manual no hace falta)")
    ap.add_argument("--sin-ledger", action="store_true",
                    help="ignorar la memoria y permitir repetir notas ya usadas")
    ap.add_argument("--entrada", help="JSON de scrapeo; por defecto, el último de salida/")
    ap.add_argument("--sin-video", action="store_true",
                    help="solo la placa fija, sin armar el .mp4 (más rápido para revisar)")
    ap.add_argument("--conservar-dias", type=int, default=L.DIAS_RETENCION,
                    help=f"cuántos días de corridas guardar (default {L.DIAS_RETENCION}; 0 = no limpiar)")
    args = ap.parse_args()

    # Las claves, antes de cualquier otra cosa. Sin esto --con-ia no puede andar en
    # una maquina local: en la nube las pone el workflow, pero aca las tiene el .env
    # y hasta ahora no habia quien lo leyera. El sintoma era un "la IA fallo:
    # RuntimeError" que no explicaba nada.
    entorno.consola_utf8()
    cargadas = entorno.cargar()
    if args.con_ia and not cargadas:
        print("(no se leyo ninguna clave del .env; se usa lo que haya en el entorno)")

    faltan = R.faltantes()
    if faltan:
        print(f"OJO: al motor de reels del bot le falta: {', '.join(faltan)}. "
              f"Traelo con  venv\\Scripts\\python.exe tools\\traer_estetica_bot.py")

    entrada = Path(args.entrada) if args.entrada else _ultimo_scrapeo()
    if not entrada or not entrada.exists():
        print("No hay salida de scrapeo. Corré primero:  python -m scraper.run --sin-ia")
        return 1

    notas = json.loads(entrada.read_text(encoding="utf-8"))["notas"]
    notas_scrapeadas = list(notas)
    print(f"=== FASE 1 — generación de reels (NO se publica nada) ===")
    print(f"Entrada: {entrada.name} ({len(notas)} notas policiales)")

    # Sin imagen ni video no hay reel que valga. La placa queda con media pantalla
    # vacía —se ve como un armado a medio hacer— y el .mp4 pesa 330 KB contra 800 de
    # una con foto, porque es casi todo fondo liso. En la tanda del 22/09 pasó en 3
    # de 14 y las tres salieron marcadas listas para publicar.
    #
    # Se descartan ACÁ, antes de elegir, y no al final: así no ocupan uno de los
    # lugares de la tanda ni gastan una llamada a la IA para un guion que no se usa.
    # De qué localidad es cada hecho, antes de repartir. Sin esto, una nota de
    # Pergamino publicada por un medio de Chacabuco ocupa el lugar de Chacabuco.
    notas = [dict(n, localidad=G.localidad_de_la_nota(n)[0]) for n in notas]

    # Radio de 100 km (17/10/2026): lo que con SEGURIDAD es lejano se va acá, gratis, antes de
    # bajar fotos o pedirle el guion a la IA. Lo dudoso sigue: el guion lee el lugar exacto.
    lejanas = []
    for n in notas:
        ev = GEO.prefiltro(n, n["localidad"])
        if ev:
            lejanas.append((n, ev))
    if lejanas:
        afuera = {id(n) for n, _ in lejanas}
        notas = [n for n in notas if id(n) not in afuera]
        por_pueblo = {}
        for _n, ev in lejanas:
            por_pueblo[f"{ev.get('nombre')} ({ev.get('distancia_km')} km)"] = \
                por_pueblo.get(f"{ev.get('nombre')} ({ev.get('distancia_km')} km)", 0) + 1
        print(f"{len(lejanas)} nota(s) fuera del radio de {GEO.radio_km():g} km de Chivilcoy: "
              + ", ".join(f"{k} ×{v}" for k, v in sorted(por_pueblo.items())))

    con_material = [n for n in notas if (n.get("imagen") or n.get("video"))]
    sin_material = len(notas) - len(con_material)
    if sin_material:
        print(f"{sin_material} nota(s) descartadas por no tener ni foto ni video.")
    notas = con_material
    if not notas:
        print("Ninguna nota de la tanda trae imagen: no hay nada que armar.")
        _resumen_pasada(sin_material=sin_material)
        return 0
    print()

    # Memoria entre pasadas: las tres corridas del dia miran ventanas que se superponen,
    # asi que sin esto la nota fuerte de la manana volveria a salir a la tarde y a la noche.
    if args.sin_ledger:
        # --sin-ledger apaga la MEMORIA entre pasadas, no el dedup de esta tanda. Son
        # dos cosas distintas y confundirlas se vio en la vista previa del 22/09: la
        # misma nota del femicidio de Pergamino salio dos veces, una por el medio de
        # Chacabuco y otra por el de Pergamino, y la prision preventiva del concejal de
        # Bragado tambien, desde 9 de Julio y desde Carlos Casares. Cuatro de catorce
        # piezas eran dos hechos repetidos.
        print("--sin-ledger: no se consulta la memoria de pasadas anteriores "
              "(el dedup dentro de esta tanda sigue activo).")
        candidatas, repetidas = LD.filtrar_tanda(notas)
        if repetidas:
            print(f"{repetidas} nota(s) salteadas por ser el mismo hecho que otra de "
                  f"esta misma tanda.")
    else:
        candidatas, repetidas = LD.filtrar(notas)
        print(f"Memoria: {LD.resumen()}" +
              (f" — {repetidas} nota(s) ya tuvieron reel y se saltean" if repetidas else ""))

    # 0 = sin tope, decidido por el editor el 27/09/2026: ni por pueblo ni por día. Lo
    # único que sigue afuera es lo que elegir() descarta por calidad (lo que entró
    # raspando el diccionario) y el mismo hecho contado dos veces.
    # Desde el 17/10/2026 salen como mucho 3 reels por pasada (reels/cupo.py): armar
    # 15 para tirar 12 es gastar IA y video de más. Se arman las mejores ARMAR_POR_PASADA (con
    # margen por las que se caen al armar: repetidas, fuera del temario o del radio); las demás
    # no se anotan en la memoria y pueden entrar en la pasada siguiente si siguen siendo de hoy.
    cuantos = args.cuantos if args.cuantos > 0 else min(len(candidatas), armar_por_pasada())
    elegidas = elegir(candidatas, cuantos, args.localidad or "")
    if not elegidas:
        print("No quedan notas nuevas para hacer reel (o ninguna coincide con el filtro).")
        _resumen_pasada(sin_material=sin_material, ya_hechas=repetidas)
        if not args.sin_ledger:
            _auditar(len(notas_scrapeadas), lejanas, sin_material, repetidas, [], [])
        return 0
    # Se arman y se publican en orden de llegada al medio, la más nueva primero (pedido
    # del editor, 27/09): lo del momento sale al principio de la pasada.
    elegidas = FR.ordenar(elegidas)

    sello = datetime.now().strftime("%Y-%m-%d_%H%M")
    carpeta = SALIDA_REELS / sello
    carpeta.mkdir(parents=True, exist_ok=True)

    piezas, descartadas = [], []
    for i, nota in enumerate(elegidas, 1):
        print(f"[{i}/{len(elegidas)}] {nota.get('localidad_medio', '?')} — "
              f"{(nota.get('titulo') or '')[:58]}")
        pieza = procesar(nota, carpeta, args.con_ia, i, hacer_video=not args.sin_video,
                         preferir=args.proveedor)
        if pieza.get("descartada"):
            # No se le hizo guion ni placa: no hay nada que mostrar más que el motivo.
            descartadas.append(pieza)
            print(f"      DESCARTADA — {pieza['por_que_no']}\n")
            continue
        piezas.append(pieza)
        g = pieza["guion"]
        print(f"      volanta : {g['volanta']}")
        print(f"      titular : {g['titular']}")
        print(f"      bajada  : {g['bajada'][:74]}")
        print(f"      zócalo  : {g['zocalo']}   (guion vía: {g['via']})")
        print(f"      viral   : {pieza.get('viral')}/10 · web: {pieza['web']['titulo'][:62]}")
        print(f"      foto    : {'sí' if pieza['tenia_foto'] else 'no'}"
              f"{' · video del medio' if pieza['tenia_video'] else ''}")
        v = pieza.get("video")
        if v and not v.get("error"):
            print(f"      video   : {v['duracion']}s · {v['peso_kb']} KB · {'+'.join(v['tramos'])}")
        elif v:
            print(f"      video   : FALLÓ — {v['error'][:60]}")
        if not pieza["apto_para_publicar"]:
            print(f"      NO SE PUBLICA — {pieza['por_que_no'][:110]}")
        if pieza["avisos"]:
            for a in pieza["avisos"]:
                print(f"      ⚠ {a}")
        print()

    # La cadencia NO se aplica en las corridas manuales, que es como corre esto hoy:
    # una vista previa se mira toda junta, y ponerle horarios a algo que se revisa a
    # mano solo confunde. Los 5 minutos son para el dia que exista el paso que publica
    # solo — ahi la automatizacion pasa --cadencia y cada pieza sale con su hora.
    agendadas = plan_de_publicacion(piezas) if args.cadencia else 0
    for pz in piezas:                       # que la hora quede tambien en cada pieza
        ruta = pz.pop("_json", None)
        if ruta:
            Path(ruta).write_text(json.dumps(pz, ensure_ascii=False, indent=2),
                                  encoding="utf-8")
    if agendadas:
        ultima = max(p["publicar_en"] for p in piezas if p.get("publicar_en"))
        print(f"Plan de publicación: {agendadas} pieza(s), una cada "
              f"{MINUTOS_ENTRE_POSTEOS} minutos, la última {ultima[11:]}.")

    (carpeta / "_lote.json").write_text(json.dumps({
        "generado": datetime.now().isoformat(),
        "entrada": str(entrada),
        "publicado": False,
        "nota": "FASE 1: piezas generadas para revisión. No se subió nada a ninguna red.",
        "minutos_entre_posteos": MINUTOS_ENTRE_POSTEOS,
        "piezas": piezas,
        # Las que no llegaron a armarse quedan anotadas igual: una nota que desaparece
        # sin dejar rastro es indistinguible de una que nunca existió.
        "descartadas": descartadas,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    _resumen_pasada(sin_material=sin_material, ya_hechas=repetidas, nuevas=len(elegidas),
                    piezas=len(piezas), descartadas=[d.get("por_que_no") or "" for d in descartadas])
    if not args.sin_ledger:
        _auditar(len(notas_scrapeadas), lejanas, sin_material, repetidas, piezas, descartadas)

    if not args.sin_ledger:
        # Se anota DESPUES de que las piezas salieron, no antes: si la corrida se cae a la
        # mitad, las notas que no llegaron a tener reel tienen que poder reintentarse.
        #
        # Se casa por URL y no con zip(elegidas, piezas). Desde que una nota puede
        # descartarse, las dos listas ya no van en paralelo: el zip emparejaría cada
        # nota con la pieza de OTRA y el ledger anotaría como hechas notas que no se
        # hicieron — que además se perderían para siempre, porque el ledger no las
        # volvería a ofrecer.
        hechas = {p.get("url_original") for p in piezas if p.get("placa")}
        # Las repetidas también: el hecho ya está publicado, no hay que volver a evaluarlas. Y las
        # que la IA ubicó fuera del radio o sin lugar claro: ya se pagó el guion para saberlo.
        hechas |= {d.get("url_original") for d in descartadas if d.get("repetida") or d.get("geografia")}
        con_pieza = [n for n in elegidas if n.get("url") in hechas]
        total = LD.registrar(con_pieza)
        print(f"Memoria actualizada: {len(con_pieza)} nota(s) anotadas, {total} en total")

    # Los intermedios de ffmpeg ya no sirven: el .mp4 está armado. Se borran acá y no al
    # otro día, que son ~2 MB por pasada sin ninguna razón para sobrevivir al video.
    if not args.sin_video:
        inter = L.borrar_intermedios(carpeta)
        if inter["borrados"]:
            print(f"Intermedios de ffmpeg borrados: {len(inter['borrados'])} archivos, "
                  f"{inter['mb']} MB liberados")

    if args.conservar_dias > 0:
        barrido = L.barrer(args.conservar_dias)
        if barrido["mb_total"]:
            print(f"Limpieza: {barrido['mb_total']} MB de corridas con más de "
                  f"{args.conservar_dias} día(s)")

    if descartadas:
        print(f"{len(descartadas)} nota(s) descartadas al armar:")
        for d in descartadas:
            print(f"   - {str(d.get('localidad'))[:14]:<14} {str(d.get('titulo'))[:56]} — "
                  f"{str(d.get('por_que_no'))[:90]}")

    print(f"=== {len(piezas)} placas en {carpeta} ===")
    print("No se publicó nada. Revisá las imágenes y los .json antes del próximo paso.")
    sin_ia = [p for p in piezas if not p["apto_para_publicar"]]
    if sin_ia:
        print(f"\nOJO: {len(sin_ia)} de {len(piezas)} piezas se armaron POR REGLAS, no con IA.")
        print("Sirven para ver la estética y el flujo, pero NO son publicables: la bajada")
        print("reproduce oraciones del medio de origen en vez de resumirlas con palabras")
        print("propias. Para material publicable hace falta --con-ia y una clave: GEMINI_API_KEY")
        print("(gratis, el mismo pool que usa el bot) o, si no, ANTHROPIC_API_KEY.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
