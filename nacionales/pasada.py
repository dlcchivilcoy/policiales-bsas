# -*- coding: utf-8 -*-
"""NOTICIAS NACIONALES: Infobae → nota en la web, Short, posteo en Facebook y carrusel nocturno.

    venv\\Scripts\\python.exe -m nacionales.pasada                      # SIMULA (arma, no publica)
    venv\\Scripts\\python.exe -m nacionales.pasada --publicar
    venv\\Scripts\\python.exe -m nacionales.pasada --publicar --esperar-carrusel 22:00
    venv\\Scripts\\python.exe -m nacionales.pasada --publicar --solo-carrusel

Pedido del editor (06/10/2026), en sus palabras:
- «noticias nacionales/provinciales/regionales que tengan que ver con Chivilcoy por afectación
  directa o indirecta», y también «internas políticas, juicios, y cuestiones de relevancia como
  peregrinación a Luján, noticias que sean populares o que generen viralización».
- Instagram: «un carrusel nocturno a las 22hs agrupando todo lo que encuentres», con un título
  con buen SEO → «Noticias nacionales de hoy».
- Facebook: «publicaciones separadas con link a la nota rearmada a mi web» (no reels: «la idea
  sería no saturar con reels»).
- YouTube: «shorts individuales».
- La foto (07/10): la de la nota de Infobae —en el Short, la placa de Facebook, la web y el
  carrusel—, SALVO que el epígrafe diga que es de una agencia (AP, AFP, Reuters, EFE, Getty…:
  facturan cada foto usada). Esas, y las notas sin foto, salen con la placa propia (placa.py).

Cómo queda, por pasada (corre en las mismas pasadas que policiales, en un trabajo aparte):
1. Infobae (nacionales/infobae.py) → filtro y orden por relevancia y cobertura (filtro.py).
2. Hasta NAC_POR_PASADA notas nuevas (3), sin pasar de NAC_POR_DIA (12) ni repetir un tema de
   las últimas 24 h. Guion con la IA (guion.py); la que no sirve queda anotada y no se reintenta.
3. Por pieza, en orden: Short en YouTube (con el link de su nota) → nota en la web (sección
   Nacionales y portada, con el Short adentro) → Facebook, SOLO las más virales: hasta
   NAC_FB_POR_PASADA (2) y NAC_FB_POR_DIA (8). Es un posteo con la PLACA y el link a la nota:
   Facebook no lee bien la foto de una nota de Wix recién publicada (memoria del bot, «FB
   previsualización misma foto») y si se postea solo el link sale con una foto equivocada.
   → Instagram (desde el 18/10/2026, también las generales): REEL con el video original de la nota o
   CARRUSEL explicativo con su foto. El texto lleva el sitio, NUNCA el link de la nota (pedido del
   editor, 18/10: «sacá el link a la nota y poné el link de mi página web»).
   LA FILA (18/10/2026, noche; reels/turnos.py): un posteo cada 15 minutos entre policiales,
   nacionales y variedad, hasta 12 por pasada, nunca dos de la misma categoría seguidos. Esta pasada
   toma los turnos que policiales no reservó, de a uno, en el momento. Antes: 30 minutos entre piezas.
4. APAGADO desde el 18/10/2026 (pedido del editor: las generales van una por una a Instagram): el
   workflow corre con --sin-carrusel. Lo que sigue queda por si se vuelve a prender. Desde las 22 (la
   pasada de las 21:05 esperaba con --esperar-carrusel 22:00), el carrusel de
   Instagram con lo que salió desde el carrusel anterior: hasta 10 diapositivas, una por nota y
   la primera es la portada (desde el 12/10 no hay tapa con la lista de titulares). Estilo
   portal en grafito (placa.slide_carrusel): las fotos horizontales alternan dos estilos con la
   foto arriba y las demás van a sangre con el titular en una caja que no tapa caras. Es un
   posteo NORMAL del feed: los «reels de prueba» de Instagram son solo para reels.

DESDE EL 24/10/2026 (agenda v8, nacionales/agenda.py) las corridas propias son dos: a las 4 (a las 7 desde el
29/12/2026), SOLO WEB (5 notas
de cada categoría, sin redes: corrida_web) y a las 22, UN CARRUSEL con las 10 generales más importantes del
día (corrida_carrusel), en Instagram y como álbum en Facebook. Lo de arriba sigue valiendo para las pasadas
sin agenda.

La memoria vive en estado/nacionales.json (se commitea como la de policiales).
"""
import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import entorno
from nacionales import agenda as AG
from nacionales import categorias as CAT
from nacionales import filtro as F
from nacionales import guion as NG
from nacionales import impacto as IM
from nacionales import infobae as IB
from nacionales import placa as P
from nacionales import portales as PO
from nacionales import senales as SE
from reels import distribuidor as DIST
from reels import publicador as PUB
from reels import turnos as TURNOS
from reels import web as WEB

RAIZ = Path(__file__).resolve().parent.parent
MEMORIA = RAIZ / "estado" / "nacionales.json"
SALIDA = RAIZ / "salida_nacionales"
TZ_AR = timezone(timedelta(hours=-3))
DIAS_MEMORIA = 7
ES_POLICIAL = re.compile(r"\b(polic[ií]a\w*|detuv\w+|deten(?:ido|ida|idos|idas)|rob(?:o|os|aron|ó)|asalt\w+|allan\w+|"
                         r"cri(?:men|menes)|homicid\w+|femicid\w+|asesin\w+|estaf\w+|narco\w*|conden(?:a|ó|aron)|banda|"
                         r"choque|chocar\w*|chocó|accidente|muri[óo]|murieron|vuelco|volcó)\b")
# 28/12/2026: la web ya no tiene la sección Nacionales (ni las de variedad): el enlace general es /noticias.
SECCION_WEB = f"https://{WEB.SITIO}/noticias"

POR_PASADA = 3              # nacionales generales por pasada (la fila de 15 min, 18/10/2026)
POR_DIA = 18                # y por día (eran 12)
FB_POR_PASADA = 2
FB_POR_DIA = 8
FB_VIRAL_MINIMO = 7         # a Facebook, solo las de potencial viral 7 o más (con los topes de arriba)
PENALIDAD_CATEGORIA = 12    # puntos que pierde una categoría por cada pieza que ya salió en la pasada
CARRUSEL_MAX = 10           # diapositivas, una por nota (el tope de Instagram; sin tapa desde el 12/10)
CARRUSEL_MIN = 2
HORA_CARRUSEL = (22, 0)
# 24/10/2026 (noche, «nacionales: hacer un reel que se postee 23 hs; si necesita hacer la corrida antes, tipo
# 22 hs, hacela»): el resumen de las 10 noticias del día sale como REEL a las 23:00. La corrida sigue a las
# 22 (elige, sube a la web lo nuevo y arma el video) y espera hasta las 23 para publicar.
# NAC_RESUMEN_FORMATO=carrusel vuelve al carrusel de las 22.
# 25/10/2026 («corrida/posteo Nacionales: cambiarlo a formato carrusel»): vuelve a ser CARRUSEL de fábrica,
# y sigue saliendo a las 23:00. NAC_RESUMEN_FORMATO=reel vuelve al reel.
HORA_RESUMEN_REEL = (23, 0)
SEG_POR_PLACA_RESUMEN = 5
HORAS_TEMA = 24             # un tema ya contado no se repite en este lapso
MAX_ESPERA_CARRUSEL = 100   # minutos: más que esto no se espera (la pasada vendría muy atrasada)


def _entero(nombre: str, defecto: int) -> int:
    try:
        return max(0, int((os.environ.get(nombre) or "").strip()))
    except ValueError:
        return defecto


def _ahora() -> datetime:
    return datetime.now(TZ_AR)


def _dormir(segundos: float):
    time.sleep(segundos)


# =============================================================================
# Memoria
# =============================================================================

def cargar() -> dict:
    try:
        d = json.loads(MEMORIA.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        d = {}
    for k in ("piezas", "descartadas", "carruseles"):
        d.setdefault(k, {})
    return d


def guardar(mem: dict):
    limite = (_ahora() - timedelta(days=DIAS_MEMORIA)).isoformat(timespec="seconds")
    for k in ("piezas", "descartadas"):
        mem[k] = {u: v for u, v in mem[k].items() if (v.get("cuando") or "") >= limite}
    dia_limite = (_ahora() - timedelta(days=DIAS_MEMORIA)).date().isoformat()
    mem["carruseles"] = {d: v for d, v in mem["carruseles"].items() if d >= dia_limite}
    mem["actualizado"] = _ahora().isoformat(timespec="seconds")
    MEMORIA.parent.mkdir(parents=True, exist_ok=True)
    MEMORIA.write_text(json.dumps(mem, ensure_ascii=False, indent=2), encoding="utf-8")


def _ok(red: dict) -> bool:
    return isinstance(red, dict) and red.get("estado") in ("ok", "sin_confirmar")


def de_hoy(mem: dict, dia: str) -> list:
    return [p for p in mem["piezas"].values() if p.get("dia") == dia]


# =============================================================================
# Elegir
# =============================================================================

def elegir(candidatas: list, mem: dict, cupo: int, ahora: datetime, extra: list = (), horas: float = 0) -> list:
    """Las candidatas que van en esta pasada: nuevas, sin descartar y de un tema no contado (en las
    últimas 24 h de la memoria, o en `extra`: lo de esta misma pasada)."""
    desde = (ahora - timedelta(hours=horas or HORAS_TEMA)).isoformat(timespec="seconds")
    hechas = [{"titulo": p.get("titular"), "tema": p.get("tema") or []}
              for p in mem["piezas"].values() if (p.get("cuando") or "") >= desde] + list(extra)
    salida = []
    for c in candidatas:
        if len(salida) >= cupo:
            break
        if c["url"] in mem["piezas"] or c["url"] in mem["descartadas"]:
            continue
        if F.ya_contado(c, hechas + [{"titulo": x["titulo"], "tema": x["tema"]} for x in salida]):
            continue
        salida.append(c)
    return salida


# =============================================================================
# Armar
# =============================================================================

def _semilla(url: str) -> int:
    return int(hashlib.sha1(url.encode("utf-8")).hexdigest()[:8], 16)


def foto_de_la_nota(nota: dict, destino: Path) -> dict:
    """La foto de la nota de Infobae, si se puede usar (decisión del editor, 07/10: la original,
    SALVO las de agencia). Devuelve {archivo, url, credito} o {motivo} si va la placa propia."""
    from reels.flujo import FOTO_MIN_LADO_MAYOR, FOTO_MIN_LADO_MENOR, _bajar_foto, _tamanio
    url = nota.get("imagen") or ""
    if not url:
        return {"motivo": "la nota no trae foto"}
    epigrafe, leido = IB.credito_foto(nota["url"])
    credito = " ".join(f"{nota.get('credito_feed') or ''} {epigrafe}".split())
    if not leido:
        return {"motivo": "no se pudo leer de quién es la foto", "url": url}
    agencia = IB.es_de_agencia(credito)
    if agencia:
        return {"motivo": f"foto de agencia ({agencia})", "url": url, "credito": credito}
    if not _bajar_foto(url, Path(destino)):
        return {"motivo": "la foto no se pudo bajar", "url": url, "credito": credito}
    t = _tamanio(Path(destino))
    if not t or max(t) < FOTO_MIN_LADO_MAYOR or min(t) < FOTO_MIN_LADO_MENOR:
        Path(destino).unlink(missing_ok=True)
        return {"motivo": f"la foto es muy chica ({t})", "url": url, "credito": credito}
    return {"archivo": str(destino), "url": url, "credito": credito}


def armar(nota: dict, carpeta: Path, redactar=None, leer_pagina=None, solo_web: bool = False) -> dict:
    """Guion + Short + placa de Facebook + imagen de la web. Lanza si la IA no contesta.

    Se lee la página de la nota para el VIDEO y la FOTO originales (la variedad desde el 18/10/2026, las
    generales desde esa misma noche, que también van a Instagram). Con video → REEL con ese video; sin
    video → CARRUSEL explicativo con la foto original; un VIRAL sin su video no sale (ni se gasta la IA)."""
    leer = leer_pagina or CAT.leer_pagina
    try:
        medios = dict(leer(nota["url"]) or {})
    except Exception:                                # noqa: BLE001 — sin la página, la pieza sale igual
        medios = {}
    if not nota.get("imagen") and medios.get("imagen"):
        nota = dict(nota, imagen=medios["imagen"])
    # Los portales cuyo RSS trae solo el titular (Ámbito, Clarín, Olé, ESPN…): el texto de la página.
    if len(medios.get("texto") or "") > len(nota.get("cuerpo") or "") and len(nota.get("cuerpo") or "") < 1500:
        nota = dict(nota, cuerpo=medios["texto"])
    if solo_web:
        return _armar_web(nota, carpeta, redactar)
    # Las generales de lunes a viernes, reel SOLO con la foto (21/10/2026): el video de la nota no se usa.
    if AG.reel_con_foto(nota.get("subgeneral") or ""):
        medios["video"] = ""
    # Sin video en esta nota: el mismo tema en otro portal puede traer el suyo (18/10/2026).
    for otra in ([] if medios.get("video") or AG.reel_con_foto(nota.get("subgeneral") or "")
                 else (nota.get("otras_urls") or [])[:3]):
        try:
            m_otra = leer(otra) or {}
        except Exception:                        # noqa: BLE001 — una página que no anda no frena
            m_otra = {}
        if m_otra.get("video"):
            medios["video"], medios["video_de"] = m_otra["video"], otra
            medios["video_nombre"] = m_otra.get("video_nombre") or ""
            break
    # Virales e internacionales salen SOLO como reel con el video de la nota (19/10/2026): sin video, ni
    # se gasta la IA. Las generales de lunes a viernes (20/10/2026, noche): reel siempre, con video si lo
    # hay y si no con la foto (AG.reel_con_foto).
    con_foto = AG.reel_con_foto(nota.get("subgeneral") or "")
    solo_reel = AG.solo_reel(nota.get("subgeneral") or nota.get("categoria") or "") and not con_foto
    if solo_reel and not medios.get("video"):
        return {"nota": nota, "url_original": nota["url"],
                "guion": {"apta": False, "motivo": f"{nota.get('categoria')} sin el video original en la nota"}}
    # SIN IMAGEN REAL NO SALE (pedido del editor, 18/10/2026: «no quiero fotos hechas con IA ni carruseles
    # sin fotos; si no podés usar fotos por copyright, directamente no saques la nota»). La foto se mira
    # ANTES de la IA: una nota sin foto usable ni video propio no gasta el guion. Ya no hay placa propia.
    semilla = _semilla(nota["url"])
    carpeta.mkdir(parents=True, exist_ok=True)
    info_foto = foto_de_la_nota(nota, carpeta / f"{semilla:08x}_foto.jpg")
    if not info_foto.get("archivo") and not medios.get("video"):
        return {"nota": nota, "url_original": nota["url"], "foto": info_foto,
                "guion": {"apta": False, "motivo": f"sin imagen que se pueda usar ({info_foto.get('motivo')})"}}
    g = NG.generar(nota, redactar)
    pieza = {"nota": nota, "guion": g, "url_original": nota["url"],
             "web": {"titulo": g["titulo_web"], "cuerpo": g["nota_web"]}}
    if not g["apta"]:
        return pieza
    base = carpeta / WEB.slugify(g["titular"], 50)
    from reels import reel_bot as R
    pieza["foto"] = info_foto
    foto = info_foto.get("archivo")
    clip = None
    # Una nota de LISTA (las cinco películas…) sale como carrusel, una lámina por elemento, aunque traiga
    # video: el video del portal no dice cuáles son (18/10/2026, el posteo de Netflix).
    lista = g.get("lista") or []
    es_lista = len(lista) >= 3 and not solo_reel and not con_foto
    if medios.get("video") and (not es_lista or not foto):
        from reels.flujo import _bajar_video
        clip = _bajar_video(medios["video"], base.with_name(base.name + "_original.mp4"))
        if clip:
            # ¿El video es de ESTA nota? (14/11/2026, reels/control_video.py): la página trae también los de
            # otras notas, y así salió el bebé rescatado con el médico de la Selección.
            from reels import control_video as CV
            control = CV.controlar(clip, nota.get("titulo") or g["titular"], g.get("bajada") or "",
                                   nota.get("cuerpo") or nota.get("resumen") or "", medios.get("video_nombre") or "",
                                   carpeta=carpeta)
            pieza["video_control"] = control
            if not control["ok"]:
                print(f"  video descartado: «{g['titular'][:60]}»: {control['motivo']}", flush=True)
                pieza["video_descartado"] = medios["video"]
                clip = None
        if clip:
            pieza["video_original"] = medios["video"]
            pieza["video_medio"] = PO.fuente_de({"url": medios["video_de"]}) if medios.get("video_de") else ""
            # 10/12/2026: sin la placa de cierre del medio (la de Clarín, sobre todo): reels/placa_medio.py.
            from reels import placa_medio as PM
            pieza["placa_medio"] = PM.quitar(clip, PO.fuente_de({"url": medios.get("video_de") or nota["url"]}),
                                             nota.get("titulo") or g["titular"])
            if pieza["placa_medio"].get("cortado"):
                print(f"  sin la placa del medio: «{g['titular'][:60]}» "
                      f"(-{pieza['placa_medio'].get('placa_seg')} s)", flush=True)
    if clip and not foto:
        # Sin foto usable: la imagen fija (tapa del carrusel, placa de Facebook, portada) es un cuadro del
        # mismo video de la nota.
        foto = R.cuadro_de_video(Path(clip), base.with_name(base.name + "_cuadro.jpg"), 2.0)
        foto = str(foto) if foto else None
    if es_lista:
        clip = None                                   # la lista va en carrusel; el video solo dio la tapa
    if solo_reel and not clip:
        g.update(apta=False, motivo=f"{nota.get('categoria')}: " + (
            (pieza.get("video_control") or {}).get("motivo") or "el video original no se pudo bajar"))
        return pieza
    if not clip and not foto:
        g.update(apta=False, motivo=f"sin imagen que se pueda usar ({info_foto.get('motivo') or 'el video no anduvo'})")
        return pieza
    imagen = foto
    guion_reel = {"volanta": g["volanta"], "titular": g["titular"], "bajada": g["bajada"],
                  "portada": g.get("portada") or ""}
    # Bloque blanco o grafito si sale 4:5, alternado con el reel anterior (12/10/2026).
    tema = R.proximo_tema()
    try:
        pieza["video"] = R.armar(guion_reel, base.with_suffix(".mp4"), foto=None if clip else imagen,
                                 clip=clip, tema=tema, foto_tapa=imagen)
    except R.ReelError:
        if not clip or not imagen or solo_reel:
            raise
        clip = None                                   # el video no anduvo: la pieza sigue con la foto
        pieza["video"] = R.armar(guion_reel, base.with_suffix(".mp4"), foto=imagen, tema=tema)
    R.anotar_tema(pieza["video"].get("tema", ""))
    pieza["placa"] = pieza["video"].get("placa")
    # Instagram: todas desde el 18/10/2026
    pieza["formato"] = "reel" if clip or con_foto else "carrusel"
    if not clip and not con_foto:
        laminas = g.get("laminas") or []
        if es_lista:
            laminas = [{"titulo": x["nombre"], "texto": x.get("detalle") or x["nombre"]} for x in lista][:9]
        total = 1 + len(laminas)
        if total >= 3:
            pieza["slides"] = [str(P.slide_carrusel(
                g["seccion"], g["volanta"], g["titular"], g.get("bajada") or "",
                base.with_name(base.name + "_c01.jpg"), sitio=WEB.SITIO, idx=1, total=total,
                semilla=semilla, foto=foto))]
            for i, l in enumerate(laminas, 2):
                pieza["slides"].append(str(P.lamina_texto(
                    g["seccion"], l["titulo"], l["texto"], base.with_name(base.name + f"_c{i:02d}.jpg"),
                    idx=i, total=total, foto=foto, sitio=WEB.SITIO, semilla=semilla)))
        else:
            pieza["formato"] = "imagen"           # la IA no escribió láminas: una sola placa
    # La placa del posteo de Facebook: la misma del carrusel (estilo portal en grafito, 12/10),
    # sin número ni flecha porque es un posteo suelto.
    pieza["slide"] = str(P.slide_carrusel(g["seccion"], g["volanta"], g["titular"], g.get("bajada") or "",
                                          base.with_name(base.name + "_facebook.jpg"), sitio=WEB.SITIO,
                                          semilla=semilla, foto=foto))
    pieza["portada_web"] = str(P.portada_web(g["seccion"], g["volanta"], g["titular"],
                                             base.with_name(base.name + "_web.jpg"), semilla=semilla))
    # Para revisar después qué se publicó y con qué texto (va al artefacto de la corrida).
    guardable = {k: v for k, v in pieza.items() if k != "nota"}
    guardable["nota"] = {k: nota.get(k) for k in ("url", "titulo", "puntos", "nivel", "cobertura", "motivos", "otras")}
    base.with_suffix(".json").write_text(json.dumps(guardable, ensure_ascii=False, indent=2), encoding="utf-8")
    return pieza


def _armar_web(nota: dict, carpeta: Path, redactar=None) -> dict:
    """SOLO LA NOTA DE LA WEB (agenda v8, 24/10/2026): guion + foto + portada de la web; sin video, sin
    reel ni placas de redes. Sin una foto real que se pueda usar, no sale (como en las redes)."""
    semilla = _semilla(nota["url"])
    carpeta.mkdir(parents=True, exist_ok=True)
    info_foto = foto_de_la_nota(nota, carpeta / f"{semilla:08x}_foto.jpg")
    if not info_foto.get("archivo"):
        return {"nota": nota, "url_original": nota["url"], "foto": info_foto,
                "guion": {"apta": False, "motivo": f"sin foto que se pueda usar ({info_foto.get('motivo')})"}}
    g = NG.generar(nota, redactar)
    pieza = {"nota": nota, "guion": g, "url_original": nota["url"], "foto": info_foto, "formato": "web",
             "web": {"titulo": g["titulo_web"], "cuerpo": g["nota_web"]}}
    if not g["apta"]:
        return pieza
    base = carpeta / WEB.slugify(g["titular"], 50)
    pieza["portada_web"] = str(P.portada_web(g["seccion"], g["volanta"], g["titular"],
                                             base.with_name(base.name + "_web.jpg"), semilla=semilla))
    guardable = {k: v for k, v in pieza.items() if k != "nota"}
    guardable["nota"] = {k: nota.get(k) for k in ("url", "titulo", "puntos", "nivel", "cobertura", "motivos", "otras")}
    base.with_suffix(".json").write_text(json.dumps(guardable, ensure_ascii=False, indent=2), encoding="utf-8")
    return pieza


# =============================================================================
# Publicar
# =============================================================================

def url_web_prevista(pieza: dict) -> str:
    """El link de la nota ANTES de crearla: el slug es fijo (título + marca de la URL original).
    Así el Short ya sale con el link a su nota."""
    return WEB.link(WEB.slug_de(pieza))


def meta_youtube(pieza: dict, url_web: str) -> dict:
    g = pieza["guion"]
    titulo = PUB._sin_angulos(g["titular"])
    if len(titulo) > 100:
        titulo = titulo[:99].rstrip() + "…"
    desc = PUB._sin_angulos(NG.texto_posteo(g, url_web, WEB.SITIO))
    if "#shorts" not in desc.lower():
        desc += "\n\n#Shorts"
    etiquetas = []
    for t in [h.lstrip("#") for h in g.get("hashtags") or []] + [g.get("seccion") or "", "Noticias nacionales",
                                                                 "Argentina", "Buenos Aires"]:
        if t and t.lower() not in {e.lower() for e in etiquetas}:
            etiquetas.append(t)
    return {"snippet": {"title": titulo, "description": desc[:5000], "tags": etiquetas[:12],
                        "categoryId": PUB.YT_CATEGORIA, "defaultLanguage": "es", "defaultAudioLanguage": "es"},
            "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False, "embeddable": True,
                       "containsSyntheticMedia": False}}


def _yt_cambiar_descripcion(video_id: str, meta: dict):
    """Si la nota de la web no salió, el Short no puede quedar con un link roto: va el de la sección."""
    acceso = PUB._yt_sesion()
    r = PUB._pedir("PUT", f"{PUB.YT_API}/videos", acceso, params={"part": "snippet"},
                   json={"id": video_id, "snippet": meta["snippet"]})
    if r.status_code >= 400:
        raise PUB.FalloRed(PUB._yt_error(r, "YouTube (cambiar la descripción)"))


def texto_facebook(pieza: dict, url_web: str) -> str:
    """Una oración para el título y otra para el enlace (como los enlaces de los Shorts, 03/10)."""
    titular = " ".join(pieza["guion"]["titular"].split()).rstrip(" .")
    return f"{titular}.\n\n📲 Leé la nota completa: {url_web}"


def publicar_foto_facebook(jpg: Path, mensaje: str) -> dict:
    pid = os.environ.get("FACEBOOK_PAGE_ID", "")
    tok = os.environ.get("FACEBOOK_PAGE_ACCESS_TOKEN", "")
    try:
        r = PUB._pedir("POST", f"{PUB.GRAPH}/{pid}/photos", tok, data={"message": mensaje, "published": "true"},
                       files={"source": (Path(jpg).name, Path(jpg).read_bytes(), "image/jpeg")})
    except PUB._Cortado as e:
        raise PUB.SinConfirmar(f"Facebook (posteo con la placa): {e}")    # pudo haber salido: no se reintenta
    if r.status_code >= 400:
        raise PUB.FalloRed(PUB._error(r, "Facebook (posteo con la placa)"))
    d = r.json() or {}
    return {"id": str(d.get("post_id") or d.get("id") or "")}


def _resultado(fn, *args) -> dict:
    cuando = _ahora().isoformat(timespec="seconds")
    try:
        return dict(fn(*args) or {}, estado="ok", cuando=cuando)
    except PUB.SinConfirmar as e:
        return {"estado": "sin_confirmar", "error": PUB._tapar(e), "cuando": cuando}
    except PUB.SinCupoYouTube as e:                  # no es una falla: el cupo del día de Google
        return {"estado": "cupo", "error": PUB._tapar(e), "cuando": cuando}
    except PUB.LargoParaShort as e:                  # más largo que un Short: no va a YouTube (19/10)
        return {"estado": "omitida", "detalle": str(e), "cuando": cuando}
    except Exception as e:                           # noqa: BLE001 — se anota y se sigue
        return {"estado": "fallo", "error": PUB._tapar(f"{type(e).__name__}: {e}")[:400], "cuando": cuando}


def caption_instagram(g: dict) -> str:
    """El texto de Instagram (reel o carrusel): SIN el link de la nota, con el de la web y nada más
    (pedido del editor, 18/10/2026: «sacá el link a la nota en Instagram y poné el link de mi página
    web»; en Instagram los links del texto no se pueden tocar)."""
    return NG.texto_posteo(g, "", WEB.SITIO)[:PUB.MAX_CAPTION_IG]


def _lugar_ig():
    """(libres, usados, total) del cupo de 100 posteos de 24 h de la cuenta (lo comparte con policiales y
    el bot del diario), o None si no se pudo leer."""
    return PUB._lugar_en_instagram()


def _shorts_hoy(mem: dict, dia: str) -> int:
    """Shorts de hoy entre nacionales y policiales (el tope YT_SHORTS_POR_DIA es de los dos)."""
    try:
        policiales = PUB._youtube_de_hoy(PUB.cargar_ledger())
    except Exception:                                # noqa: BLE001
        policiales = 0
    return policiales + sum(1 for p in de_hoy(mem, dia) if _ok(p.get("youtube")))


# REEL DE PRUEBA DE LAS VIRALES (pedido del editor, 10/11/2026: «subilos también como reels de prueba en mi
# instagram; tiene 11 de tope, así que 5 y 5»): las virales con Short de la corrida de las 4 salen además como
# reel de PRUEBA en Instagram (lo ven primero los que no siguen la cuenta; si anda, pasa solo al feed). Hasta
# NAC_IG_PRUEBA_VIRALES por día (5); los otros 5 son de policiales (reels/publicador.py, IG_PRUEBA_POLICIALES).
# 0 lo apaga.
# A LAS 19 (pedido del editor, 10/11/2026: «que las virales salgan a las 19hs»): la corrida de las 4 sube el
# video y la portada al Release de GitHub (duran 24 h) y deja el reel «pendiente» en la memoria; la corrida
# `--ig-prueba` (cron-job.org a las 19:00, respaldo 19:20 en nacionales.yml) los publica. NAC_IG_PRUEBA_HORA
# cambia la hora.
# FILA ÚNICA (pedido del editor, 12/11/2026: «solo reels con video, si es con foto descartalo; de los 11 que
# permite por día, 1 cada media hora desde las 17, prioridad a los virales»): virales Y policiales esperan en
# una sola fila y `--ig-prueba` (cada 15 minutos de 17 a 22:45 en nacionales.yml) publica UNO por turno de
# 30 minutos: 17:00, 17:30… 22:00 = 11. Primero las virales del día; después los policiales (los deja la
# pasada de reels/publicador.py en estado/publicados.json). Solo reels hechos con VIDEO.
# DOS FRANJAS (pedido del editor, 14/11/2026: «que los virales salgan entre las 18 a 20hs y los policiales entre
# 20 a 22»): virales a las 18:00, 18:30, 19:00 y 19:30; policiales a las 20:00, 20:30, 21:00, 21:30 y 22:00. Cada
# franja publica solo lo suyo: una viral que sobra no pasa a la de los policiales ni al revés. Las dispara
# cron-job.org a horario exacto (el `schedule:` de GitHub cada 15 minutos casi nunca corría: el 12 y el 13/11
# hubo UNA corrida por noche, y por eso salía un reel por día).
IG_PRUEBA_VIRALES_DEFAULT = 11        # cuántas virales del día van a la fila, como mucho
IG_PRUEBA_HORA_DEFAULT = "18:00"      # el primer turno de las virales
IG_PRUEBA_VIRALES_FIN_DEFAULT = "19:30"   # el último turno de las virales
IG_PRUEBA_POL_HORA_DEFAULT = "20:00"  # el primer turno de los policiales (y el fin de la franja de las virales)
IG_PRUEBA_FIN_DEFAULT = "22:00"       # el último turno de los policiales
IG_PRUEBA_CADA_MIN = 30               # un reel de prueba por turno
IG_PRUEBA_POR_DIA_DEFAULT = 11        # lo que acepta Instagram por la API
IG_PRUEBA_SEPARACION_MIN = 20         # nunca dos más pegados que esto (una corrida atrasada que se pone al día)
IG_PRUEBA_TARDE_MIN = 15              # después del último turno, todavía se recupera un turno perdido
IG_PRUEBA_VIGENCIA_H = 20             # el video del Release se borra a las 24 h


def ig_prueba_virales() -> int:
    try:
        return max(0, int((os.environ.get("NAC_IG_PRUEBA_VIRALES") or "").strip() or IG_PRUEBA_VIRALES_DEFAULT))
    except ValueError:
        return IG_PRUEBA_VIRALES_DEFAULT


def _ig_prueba_hoy(mem: dict, dia: str) -> int:
    """Reels de prueba de virales de hoy: publicados o esperando la hora."""
    return sum(1 for p in de_hoy(mem, dia)
               if _ok(p.get("ig_prueba")) or (p.get("ig_prueba") or {}).get("estado") == "pendiente")


def _hora_var(nombre: str, fabrica: str) -> str:
    h = (os.environ.get(nombre) or "").strip() or fabrica
    try:
        datetime.strptime(h, "%H:%M")
        return h
    except ValueError:
        return fabrica


def ig_prueba_hora() -> str:
    """El primer turno de las virales (NAC_IG_PRUEBA_HORA, 18:00)."""
    return _hora_var("NAC_IG_PRUEBA_HORA", IG_PRUEBA_HORA_DEFAULT)


def ig_prueba_virales_fin() -> str:
    """El último turno de las virales (NAC_IG_PRUEBA_VIRALES_FIN, 19:30)."""
    return _hora_var("NAC_IG_PRUEBA_VIRALES_FIN", IG_PRUEBA_VIRALES_FIN_DEFAULT)


def ig_prueba_pol_hora() -> str:
    """El primer turno de los policiales (NAC_IG_PRUEBA_POL_HORA, 20:00)."""
    return _hora_var("NAC_IG_PRUEBA_POL_HORA", IG_PRUEBA_POL_HORA_DEFAULT)


def ig_prueba_fin() -> str:
    """El último turno de los policiales (NAC_IG_PRUEBA_FIN, 22:00)."""
    return _hora_var("NAC_IG_PRUEBA_FIN", IG_PRUEBA_FIN_DEFAULT)


def ig_prueba_por_dia() -> int:
    try:
        return max(0, int((os.environ.get("IG_PRUEBA_POR_DIA") or "").strip() or IG_PRUEBA_POR_DIA_DEFAULT))
    except ValueError:
        return IG_PRUEBA_POR_DIA_DEFAULT


def _hora_ar(texto):
    """La hora de un «cuando» en hora argentina. Policiales anota la hora del servidor sin zona (UTC en la
    nube); nacionales, con zona."""
    try:
        d = datetime.fromisoformat(texto) if texto else None
    except (TypeError, ValueError):
        return None
    if d is None:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.astimezone(TZ_AR)


def fila_ig_prueba(mem: dict, ledger: dict, ahora: datetime) -> tuple:
    """(los reels de prueba publicados HOY [(hora, origen)], la fila en orden). La fila: [(origen, clave, datos)],
    primero las virales del día y después los policiales, cada grupo por orden de llegada. Lo vencido
    (el Release lo borra a las 24 h) va aparte, para anotarlo."""
    dia, limite = ahora.date(), ahora - timedelta(hours=IG_PRUEBA_VIGENCIA_H)
    hechos, virales, policiales, vencidos = [], [], [], []
    for origen, piezas in (("viral", mem.get("piezas") or {}), ("policial", ledger)):
        for clave, p in piezas.items():
            r = p.get("ig_prueba") or {}
            c = _hora_ar(r.get("cuando"))
            if r.get("estado") in ("ok", "sin_confirmar"):
                if c and c.date() == dia:
                    hechos.append((c, origen))
            elif r.get("estado") == "pendiente" and r.get("video_url"):
                if not c or c < limite or (origen == "viral" and p.get("dia") != dia.isoformat()):
                    vencidos.append((origen, clave, r))
                else:
                    (virales if origen == "viral" else policiales).append((c, origen, clave, r))
    fila = [x[1:] for x in sorted(virales, key=lambda x: x[0])] + \
           [x[1:] for x in sorted(policiales, key=lambda x: x[0])]
    return sorted(hechos), fila, vencidos


def franja_ig_prueba(ahora: datetime) -> str:
    """De quién es el turno a esta hora: "viral" antes de las 20:00, "policial" desde las 20:00."""
    pol = datetime.combine(ahora.date(), datetime.strptime(ig_prueba_pol_hora(), "%H:%M").time(), TZ_AR)
    return "viral" if ahora < pol else "policial"


def turno_ig_prueba(ahora: datetime, hechos: list) -> str:
    """"" si en este momento sale un reel de prueba; si no, por qué no. `hechos`: [(hora, origen)] de hoy (una
    hora suelta, sin origen, cuenta como de la franja de ahora)."""
    def a_las(h):
        return datetime.combine(ahora.date(), datetime.strptime(h, "%H:%M").time(), TZ_AR)
    hechos = sorted((h if isinstance(h, tuple) else (h, None) for h in hechos), key=lambda x: x[0])
    grupo = franja_ig_prueba(ahora)
    inicio, fin = ((a_las(ig_prueba_hora()), a_las(ig_prueba_virales_fin())) if grupo == "viral"
                   else (a_las(ig_prueba_pol_hora()), a_las(ig_prueba_fin())))
    tope = ig_prueba_por_dia()
    if ahora < a_las(ig_prueba_hora()):
        return f"todavía no son las {ig_prueba_hora()}"
    if ahora > a_las(ig_prueba_fin()) + timedelta(minutes=IG_PRUEBA_TARDE_MIN):
        return f"ya pasó el último turno ({ig_prueba_fin()})"
    if len(hechos) >= tope:
        return f"ya salieron {len(hechos)} hoy (tope {tope})"
    del_grupo = [c for c, o in hechos if o in (grupo, None)]
    turnos = int((min(ahora, fin) - inicio).total_seconds() // (IG_PRUEBA_CADA_MIN * 60)) + 1
    if len(del_grupo) >= turnos:
        turno = inicio + timedelta(minutes=IG_PRUEBA_CADA_MIN * (turnos - 1))
        return f"el turno de las {turno:%H:%M} ya tiene su reel"
    if hechos and (ahora - hechos[-1][0]) < timedelta(minutes=IG_PRUEBA_SEPARACION_MIN):
        return f"el último salió hace {(ahora - hechos[-1][0]).total_seconds() / 60:.0f} minutos"
    return ""


def dejar_reel_prueba(mp4: Path, caption: str, marca: str, portada: str = "") -> dict:
    """El video (y su portada) al Release de GitHub, para publicarlo como reel de prueba a la hora."""
    salida = {"video_url": PUB.subir_a_release(mp4, f"prueba_{marca}_{mp4.name}"), "caption": caption}
    if portada and Path(portada).is_file():
        try:
            salida["portada_url"] = PUB.subir_a_release(Path(portada), f"prueba_{marca}_portada.jpg")
        except Exception as e:                       # noqa: BLE001 — sin portada, la elige Instagram
            salida["aviso"] = f"la portada no se pudo subir: {PUB._tapar(e)[:160]}"
    return salida


def publicar_reel_prueba_url(video_url: str, caption: str, portada_url: str = "", ubicacion: str = "") -> dict:
    """El reel de PRUEBA desde la URL del Release (la corrida de la fila). Sin colab. `ubicacion`: el
    location_id del hecho (policiales)."""
    from reels import instagram as IG
    uid = os.environ.get("INSTAGRAM_USER_ID", "")
    tok = os.environ.get("INSTAGRAM_ACCESS_TOKEN", "")
    params = IG.contenedor_reel(video_url, caption, prueba=True, portada=portada_url, ubicacion=ubicacion)
    for _ in range(3):
        try:
            cid = PUB._contenedor_listo(uid, tok, params)
            break
        except PUB.FalloRed as e:
            if "location_id" in params and "location" in str(e).lower():
                params.pop("location_id")            # una ubicación rechazada no cuesta el reel
            elif "cover_url" in params:
                params.pop("cover_url")              # una portada rechazada tampoco
            else:
                raise
    else:
        raise PUB.FalloRed("Instagram rechazó el reel de prueba")
    media_id = PUB._publicar_contenedor(uid, tok, cid, caption) or None
    return {"id": media_id, "prueba": json.loads(params["trial_params"]), "portada": "cover_url" in params,
            "ubicacion": params.get("location_id")}


def corrida_ig_prueba(publicar: bool) -> dict:
    """UN TURNO DE LA FILA (12/11/2026): si toca (turno_ig_prueba), publica UN reel de prueba de la franja de
    ahora (14/11/2026: virales de 18 a 20, policiales de 20 a 22), el que espera hace más. Si el primero falla,
    prueba con el siguiente: el turno no se pierde. Lo vencido se anota y no se intenta."""
    informe = {"modo": "ig_prueba", "piezas": [], "fallas": [], "descartadas": []}
    mem = cargar()
    ledger = PUB.cargar_ledger()
    ahora = _ahora()
    hechos, fila, vencidos = fila_ig_prueba(mem, ledger, ahora)
    informe["pendientes"] = len(fila)
    informe["hechos_hoy"] = len(hechos)
    if publicar and vencidos:
        for origen, clave, r in vencidos:
            _anotar_prueba(mem, ledger, origen, clave, dict(r, estado="vencido",
                                                             detalle="el video del Release ya no está"))
        _guardar_prueba(mem, ledger, {o for o, _, _ in vencidos})
    motivo = turno_ig_prueba(ahora, hechos)
    grupo = franja_ig_prueba(ahora)
    informe["turno"] = motivo or "sale"
    informe["franja"] = grupo
    print(f"Reels de prueba: {len(hechos)} hoy, {len(fila)} en la fila "
          f"({sum(1 for f in fila if f[0] == 'viral')} virales). Turno de los {grupo}es. "
          f"{motivo or 'Sale uno.'}", flush=True)
    fila = [f for f in fila if f[0] == grupo]        # cada franja publica solo lo suyo (14/11/2026)
    if motivo or not fila:
        return informe
    if publicar and (lugar := _lugar_ig()) and lugar[0] <= 0:
        informe["turno"] = (f"la cuenta ya usó {lugar[1]} de sus {lugar[2]} posteos de 24 h; los últimos quedan "
                            f"para el bot del diario")
        print(f"  {informe['turno']}")
        return informe
    for origen, clave, pend in fila:
        titulo = ((mem["piezas"].get(clave) if origen == "viral" else ledger.get(clave)) or {}).get("titular") or ""
        if not publicar:
            res = {"estado": "simulado", "formato": "reel de prueba"}
        else:
            res = _resultado(publicar_reel_prueba_url, pend["video_url"], pend.get("caption") or "",
                             pend.get("portada_url") or "", pend.get("ubicacion") or "")
            if res.get("estado") == "fallo" and PUB._es_tope_de_prueba(res.get("error")):
                # El tope de Instagram: queda en la fila (el policial, para mañana) y no se insiste hoy.
                informe["turno"] = "Instagram no acepta más reels de prueba por hoy (tope de la API)"
                print(f"  {informe['turno']}")
                return informe
        res["formato"] = "reel de prueba"
        informe["piezas"].append({"titular": titulo, "origen": origen, "ig_prueba": res})
        print(f"  [{origen}] {titulo[:70]}: {res.get('estado')} {res.get('id') or res.get('error') or ''}", flush=True)
        if publicar:
            _anotar_prueba(mem, ledger, origen, clave, dict(pend, **res))
            _guardar_prueba(mem, ledger, {origen})
        if res.get("estado") == "fallo":
            informe["fallas"].append(f"ig_prueba ({origen}): «{titulo[:50]}»: {res.get('error')}")
            continue                                  # el turno no se pierde: va el siguiente de la fila
        break
    return informe


def _anotar_prueba(mem: dict, ledger: dict, origen: str, clave: str, r: dict):
    if origen == "viral":
        mem["piezas"][clave]["ig_prueba"] = r
        return
    # Policiales anota la hora del servidor sin zona (reels/publicador.py): igual acá, para que su memoria
    # (tools/guardar_estado.py) compare como siempre.
    r = dict(r, cuando=_ahora().astimezone(timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds"))
    e = ledger[clave]
    e["ig_prueba"] = r
    e["ultimo"] = max(e.get("ultimo") or "", r["cuando"])


def _guardar_prueba(mem: dict, ledger: dict, origenes: set):
    if "viral" in origenes:
        guardar(mem)
    if "policial" in origenes:
        PUB.guardar_ledger(ledger)


def publicar_pieza(pieza: dict, a_facebook: bool, publicar: bool, con_youtube: bool = True,
                   instagram: bool = True, ig_prueba: bool = False) -> dict:
    """YouTube → web → Facebook → Instagram. Devuelve {red: resultado}. instagram=False: sin Instagram (las
    virales con Short de la corrida de las 4, que van solo a YouTube y a la web). ig_prueba=True: además, el
    reel como reel de PRUEBA en Instagram (10/11/2026)."""
    ig = instagram and instagram_activo()
    mp4 = Path(pieza["video"]["archivo"])
    cat = pieza["nota"].get("categoria") or ""        # deportes, espectáculos… (17/10/2026)
    url_prev = url_web_prevista(pieza)
    meta = meta_youtube(pieza, url_prev)
    res = {}
    if not publicar:
        res["youtube"] = {"estado": "simulado", "titulo": meta["snippet"]["title"]}
        res["web"] = {"estado": "simulado", "url": url_prev}
        if a_facebook:
            res["facebook"] = {"estado": "simulado", "texto": texto_facebook(pieza, url_prev)}
        if ig:
            res["instagram"] = {"estado": "simulado", "formato": pieza.get("formato"),
                                "laminas": len(pieza.get("slides") or []), "texto": caption_instagram(pieza["guion"])}
        if ig_prueba:
            res["ig_prueba"] = {"estado": "simulado", "formato": "reel de prueba", "para": "fila de las 18",
                                "texto": caption_instagram(pieza["guion"])}
        return res

    largo = PUB.largo_para_short(pieza)
    res["youtube"] = ({"estado": "omitida", "detalle": largo} if largo else
                      _resultado(PUB.publicar_youtube, pieza, mp4, meta) if con_youtube else
                      {"estado": "cupo", "detalle": f"ya van {PUB.tope_youtube()} Shorts hoy entre nacionales y policiales"})
    yt_id = res["youtube"].get("id") if _ok(res["youtube"]) else ""

    res["web"] = _resultado(publicar_web, pieza, yt_id or "") if WEB.activa() else {"estado": "apagada"}
    url_web = res["web"].get("url") if _ok(res["web"]) else ""
    if yt_id and not url_web:
        meta_sec = meta_youtube(pieza, SECCION_WEB)
        res["youtube"]["descripcion"] = _resultado(_yt_cambiar_descripcion, yt_id, meta_sec)["estado"]

    if a_facebook:
        # Sin nota en la web no hay a dónde mandar a la gente: el posteo lleva la sección.
        res["facebook"] = _resultado(publicar_foto_facebook, Path(pieza["slide"]),
                                     texto_facebook(pieza, url_web or SECCION_WEB))
    # Instagram (18/10/2026): TODAS salen en el feed — REEL con el video original, o CARRUSEL explicativo
    # con la foto original. El texto, sin el link de la nota (caption_instagram).
    lugar = _lugar_ig() if ig else None
    if ig and lugar and lugar[0] <= 0:
        res["instagram"] = {"estado": "cupo", "detalle": f"la cuenta ya usó {lugar[1]} de sus {lugar[2]} posteos "
                                                         f"de 24 h; los últimos quedan para el bot del diario"}
    elif ig:
        caption = caption_instagram(pieza["guion"])
        marca = hashlib.sha1(pieza["url_original"].encode()).hexdigest()[:10]
        if pieza.get("formato") == "reel":
            res["instagram"] = dict(_resultado(publicar_reel_instagram, mp4, caption, marca,
                                               (pieza.get("video") or {}).get("portada") or ""), formato="reel")
        elif pieza.get("formato") == "carrusel":
            res["instagram"] = dict(_resultado(publicar_carrusel, pieza["slides"], caption, f"var_{marca}"),
                                    formato="carrusel")
        else:
            res["instagram"] = dict(_resultado(publicar_imagen_instagram, Path(pieza["slide"]), caption, marca),
                                    formato="imagen")
    if ig_prueba:
        # Lo publica la fila (corrida_ig_prueba, desde las 18): acá solo se deja el video listo en el Release.
        marca = hashlib.sha1(pieza["url_original"].encode()).hexdigest()[:10]
        r = _resultado(dejar_reel_prueba, mp4, caption_instagram(pieza["guion"]), marca,
                       (pieza.get("video") or {}).get("portada") or "")
        if r.get("estado") == "ok":
            r.update(estado="pendiente", para="fila de las 18")
        res["ig_prueba"] = dict(r, formato="reel de prueba")
    return res


def seccion_local(pieza: dict) -> str:
    """Si el título nombra a Chivilcoy, la sección visible que le toca (Locales, o Policiales si es un hecho
    policial); si no, vacío: la nota queda sin sección a la vista."""
    g = pieza.get("guion") or {}
    titulo = " ".join(str(x or "") for x in (g.get("titulo_web"), g.get("titular"))).lower()
    if "chivilco" not in titulo:
        return ""
    return WEB.POLICIALES_ID if ES_POLICIAL.search(titulo) else WEB.LOCALES_ID


def publicar_web(pieza: dict, yt_id: str = "") -> dict:
    """La nota en la web (Wix), en la sección de su categoría y en «Nacionales (auto)». Desde el 28/12/2026 esas
    secciones no se ven en la web (la nota sí); si es de Chivilcoy va a la que corresponda de las que quedan."""
    cat = pieza["nota"].get("categoria") or ""
    nombre = f"nacional_{hashlib.sha1(pieza['url_original'].encode()).hexdigest()[:10]}_web.jpg"
    placa_web = lambda: PUB.subir_a_release(Path(pieza["portada_web"]), nombre)   # noqa: E731
    foto = (pieza.get("foto") or {})
    # La foto de la nota (Wix la importa de Infobae); la placa propia si no hay foto usable o
    # si Wix no la deja importar.
    pieza["imagen_url"] = foto.get("url") if foto.get("archivo") else placa_web()
    return WEB.publicar(lambda m, u, **kw: PUB._pedir(m, u, "", **kw), pieza, yt_id or "",
                        placa_web if foto.get("archivo") else "",
                        categorias=[seccion_local(pieza) or (CAT.seccion_web(cat) if cat else WEB.NACIONALES_ID),
                                    WEB.NACIONALES_AUTO_ID])


def publicar_solo_web(pieza: dict, publicar: bool) -> dict:
    """Agenda v8: la pieza va SOLO a la web (ni Short, ni Facebook, ni Instagram, ni TikTok/X)."""
    if not publicar:
        return {"web": {"estado": "simulado", "url": url_web_prevista(pieza)}}
    return {"web": _resultado(publicar_web, pieza) if WEB.activa() else {"estado": "apagada"}}


def instagram_activo() -> bool:
    """NAC_INSTAGRAM=0 apaga el Instagram de la variedad (el carrusel de las 22 sigue)."""
    return (os.environ.get("NAC_INSTAGRAM") or "1").strip() != "0"


def publicar_reel_instagram(mp4: Path, caption: str, marca: str, portada: str = "", prueba: bool = False) -> dict:
    """El reel con su PORTADA de miniatura (reels/portada.py, 18/10/2026); si Instagram no la toma,
    sale con la que elige él. prueba=True: reel de PRUEBA (trial_params), sin colab."""
    from reels import instagram as IG
    uid = os.environ.get("INSTAGRAM_USER_ID", "")
    tok = os.environ.get("INSTAGRAM_ACCESS_TOKEN", "")
    from reels import colab_agro as CA
    url = PUB.subir_a_release(mp4, f"variedad_{marca}_{mp4.name}")
    # Lo del campo, también en @diarioyradioagro como colaboración (reels/colab_agro.py, 27/10/2026).
    params = IG.contenedor_reel(url, caption, prueba=prueba)
    (cid, con_portada), colab = CA.contenedor(
        lambda p: PUB.contenedor_con_portada(uid, tok, p, portada, f"variedad_{marca}_portada.jpg"),
        params, "" if prueba else CA.colaborador_para(caption, uid))
    media_id = PUB._publicar_contenedor(uid, tok, cid, caption) or None
    salida = {"id": media_id, "portada": con_portada, "colab": CA.aceptar(media_id) if colab and media_id else None}
    if prueba:
        salida["prueba"] = json.loads(params["trial_params"])
    return salida


def publicar_imagen_instagram(jpg: Path, caption: str, marca: str) -> dict:
    uid = os.environ.get("INSTAGRAM_USER_ID", "")
    tok = os.environ.get("INSTAGRAM_ACCESS_TOKEN", "")
    from reels import colab_agro as CA
    url = PUB.subir_a_release(jpg, f"variedad_{marca}.jpg")
    cid, colab = CA.contenedor(lambda p: PUB._contenedor_listo(uid, tok, p), {"image_url": url, "caption": caption},
                               CA.colaborador_para(caption, uid))
    media_id = PUB._publicar_contenedor(uid, tok, cid, caption) or None
    return {"id": media_id, "colab": CA.aceptar(media_id) if colab and media_id else None}


# =============================================================================
# Carrusel de Instagram (22 h)
# =============================================================================

def para_el_carrusel(mem: dict) -> list:
    """Lo publicado desde el último carrusel (con su nota en la web), de lo más viral a lo menos."""
    ya = {u for c in mem["carruseles"].values() if _ok(c) for u in c.get("piezas") or []}
    # Las categorías nuevas (deportes, espectáculos…) no van al carrusel «Noticias nacionales de hoy».
    listas = [(u, p) for u, p in mem["piezas"].items() if u not in ya and _ok(p.get("web"))
              and not p.get("categoria")]
    listas.sort(key=lambda x: (-(x[1].get("viral") or 0), -(x[1].get("puntos") or 0), x[1].get("cuando") or ""))
    return listas[:CARRUSEL_MAX]


def caption_carrusel(titulares: list, cuando: datetime) -> str:
    numeros = ("1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟")
    lista = "\n".join(f"{numeros[i]} {t.rstrip(' .')}" for i, t in enumerate(titulares[:10]))
    texto = (f"Noticias nacionales de hoy, {P.fecha_larga(cuando)} de {cuando.year}: lo más importante "
             f"de la Argentina y de la provincia de Buenos Aires en un solo resumen.\n\n{lista}\n\n"
             f"📲 Más noticias en {WEB.SITIO}\n\n"
             "#NoticiasNacionales #NoticiasDeHoy #ResumenDeNoticias #Argentina #ProvinciaDeBuenosAires #Chivilcoy")
    return texto[:PUB.MAX_CAPTION_IG]


def publicar_carrusel(jpgs: list, caption: str, marca: str, colab: bool = True) -> dict:
    """`colab=False`: el resumen de varias notas juntas no invita a @diarioyradioagro."""
    from reels import colab_agro as CA
    uid = os.environ.get("INSTAGRAM_USER_ID", "")
    tok = os.environ.get("INSTAGRAM_ACCESS_TOKEN", "")
    hijos = []
    for i, j in enumerate(jpgs):
        url = PUB.subir_a_release(Path(j), f"nacionales_{marca}_{i:02d}.jpg")
        hijos.append(PUB._contenedor_listo(uid, tok, {"image_url": url, "is_carousel_item": "true"}))
    padre, colab_ = CA.contenedor(lambda p: PUB._contenedor_listo(uid, tok, p),
                                  {"media_type": "CAROUSEL", "children": ",".join(hijos), "caption": caption},
                                  CA.colaborador_para(caption, uid) if colab else "")
    media_id = PUB._publicar_contenedor(uid, tok, padre, caption) or None
    return {"id": media_id, "diapositivas": len(jpgs), "colab": CA.aceptar(media_id) if colab_ and media_id else None}


def texto_album_facebook(titulares: list, cuando: datetime) -> str:
    """El mismo texto del carrusel, con el link a la sección (en Facebook los links se tocan)."""
    return caption_carrusel(titulares, cuando).replace(f"Más noticias en {WEB.SITIO}", f"Más noticias en {SECCION_WEB}")


def publicar_album_facebook(jpgs: list, mensaje: str) -> dict:
    """Un posteo de Facebook con varias fotos (lo que en Instagram es el carrusel): cada foto se sube sin
    publicar y después va un solo posteo que las junta."""
    pid = os.environ.get("FACEBOOK_PAGE_ID", "")
    tok = os.environ.get("FACEBOOK_PAGE_ACCESS_TOKEN", "")
    ids = []
    for j in jpgs:
        r = PUB._pedir("POST", f"{PUB.GRAPH}/{pid}/photos", tok, data={"published": "false"},
                       files={"source": (Path(j).name, Path(j).read_bytes(), "image/jpeg")})
        if r.status_code >= 400:
            raise PUB.FalloRed(PUB._error(r, "Facebook (foto del álbum)"))
        ids.append(str((r.json() or {}).get("id") or ""))
    data = {"message": mensaje}
    for i, fid in enumerate(ids):
        data[f"attached_media[{i}]"] = json.dumps({"media_fbid": fid})
    try:
        r = PUB._pedir("POST", f"{PUB.GRAPH}/{pid}/feed", tok, data=data)
    except PUB._Cortado as e:
        raise PUB.SinConfirmar(f"Facebook (álbum): {e}")
    if r.status_code >= 400:
        raise PUB.FalloRed(PUB._error(r, "Facebook (álbum)"))
    return {"id": str((r.json() or {}).get("id") or ""), "fotos": len(ids)}


def fb_resumen() -> str:
    """28/11/2026 (el editor: «sacá carruseles y dejá foto con link o reel con link»). Cómo sale el resumen en
    Facebook: «foto» (de fábrica: la primera diapositiva con el texto y el link a la sección), «reel» (el
    video del resumen con link) o «album» (lo de antes, el carrusel de fotos)."""
    v = (os.environ.get("NAC_FB_RESUMEN") or "foto").strip().lower()
    return v if v in ("foto", "reel", "album") else "foto"


def carrusel_facebook() -> bool:
    """NAC_CARRUSEL_FB=0: el carrusel de las 22 sale solo en Instagram."""
    return (os.environ.get("NAC_CARRUSEL_FB") or "1").strip() != "0"


def resumen_formato() -> str:
    return "reel" if (os.environ.get("NAC_RESUMEN_FORMATO") or "").strip().lower() == "reel" else "carrusel"


def placa_vertical(jpg: Path, destino: Path, cuando: datetime) -> Path:
    """La placa 4:5 del resumen en un cuadro 9:16 (1080x1920): arriba «NOTICIAS NACIONALES» y la fecha,
    abajo el sitio, sobre el grafito de las placas."""
    from PIL import Image, ImageDraw
    lienzo = Image.new("RGB", (1080, 1920), P.GRAFITO_OSCURO)
    placa = Image.open(jpg).convert("RGB").resize((1080, 1350))
    lienzo.paste(placa, (0, 285))
    d = ImageDraw.Draw(lienzo)
    f1, f2, f3 = P.fuente(64, 800), P.fuente(40, 500), P.fuente(38, 600)
    for texto, f, y, color in (("NOTICIAS NACIONALES", f1, 120, P.NARANJA),
                               (f"{P.fecha_larga(cuando)} de {cuando.year}".capitalize(), f2, 205, P.GRIS),
                               (WEB.SITIO, f3, 1720, P.BLANCO)):
        ancho = d.textlength(texto, font=f)
        d.text(((1080 - ancho) / 2, y), texto, font=f, fill=color)
    Path(destino).parent.mkdir(parents=True, exist_ok=True)
    lienzo.save(destino, quality=92)
    return Path(destino)


def video_del_resumen(jpgs: list, destino: Path, cuando: datetime, seg: float = SEG_POR_PLACA_RESUMEN) -> tuple:
    """(mp4 9:16 con las placas una detrás de otra, portada). `seg` segundos cada una, pista muda."""
    import subprocess
    import imageio_ffmpeg
    destino = Path(destino)
    verticales = [placa_vertical(j, destino.with_name(f"{destino.stem}_v{i:02d}.jpg"), cuando)
                  for i, j in enumerate(jpgs, 1)]
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-y"]
    for v in verticales:
        cmd += ["-loop", "1", "-framerate", "30", "-t", f"{seg}", "-i", str(v)]
    n = len(verticales)
    cmd += ["-f", "lavfi", "-t", f"{seg * n}", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100"]
    filtro = "".join(f"[{i}:v]scale=1080:1920,setsar=1,format=yuv420p[v{i}];" for i in range(n))
    filtro += "".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0[v]"
    cmd += ["-filter_complex", filtro, "-map", "[v]", "-map", f"{n}:a", "-c:v", "libx264", "-preset", "medium",
            "-crf", "23", "-r", "30", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "64k", "-shortest",
            "-movflags", "+faststart", str(destino)]
    subprocess.run(cmd, check=True, capture_output=True)
    return destino, verticales[0]


def _esperar_hasta(hora: tuple):
    objetivo = _ahora().replace(hour=hora[0], minute=hora[1], second=0, microsecond=0)
    falta = (objetivo - _ahora()).total_seconds()
    if 0 < falta <= 3 * 3600:
        print(f"  El resumen sale a las {hora[0]:02d}:{hora[1]:02d}: espero {falta / 60:.0f} min…", flush=True)
        _dormir(falta)


def publicar_resumen_reel(mp4: Path, portada: Path, caption: str, texto_fb: str, marca: str) -> dict:
    res = _resultado(publicar_reel_instagram, mp4, caption, marca, str(portada))
    if carrusel_facebook():
        pieza_fb = {"descripcion_tiktok": texto_fb, "video": {"duracion": SEG_POR_PLACA_RESUMEN * 10, "alto": 1920}}
        res["facebook"] = _resultado(PUB.publicar_facebook, pieza_fb, mp4)
    return res


def carrusel_activo() -> bool:
    """10/12/2026 (el editor: «desactivá carruseles nacionales en Instagram y Facebook»): el carrusel/resumen de
    nacionales no sale en ninguna red. NAC_CARRUSEL=1 lo vuelve."""
    return (os.environ.get("NAC_CARRUSEL") or "0").strip() == "1"


def carrusel(mem: dict, publicar: bool, carpeta: Path, ahora: datetime, elegidas: list = None,
             esperar: bool = False) -> dict:
    """El carrusel de Instagram (y, desde el 24/10/2026, el álbum de Facebook): una diapositiva por nota.
    `elegidas` [(url, registro)] (corrida_carrusel); sin eso, lo publicado desde el carrusel anterior."""
    if not carrusel_activo():
        return {"estado": "apagado", "motivo": "carruseles de nacionales apagados (NAC_CARRUSEL=1 los vuelve)"}
    dia = ahora.date().isoformat()
    if _ok(mem["carruseles"].get(dia)):
        return {"estado": "ya_estaba"}
    elegidas = list(elegidas)[:CARRUSEL_MAX] if elegidas is not None else para_el_carrusel(mem)
    if len(elegidas) < CARRUSEL_MIN:
        return {"estado": "omitido", "motivo": f"hay {len(elegidas)} nota(s) para el carrusel"}
    total = len(elegidas)
    from reels.flujo import _bajar_foto
    carpeta.mkdir(parents=True, exist_ok=True)
    fotos = []
    for i, (u, p) in enumerate(elegidas, 1):
        foto = None
        if p.get("foto_url"):                        # la misma que salió en su pieza
            foto = _bajar_foto(p["foto_url"], carpeta / f"carrusel_{i:02d}_foto.jpg")
        fotos.append(foto)
    estilos = P.estilos_carrusel(fotos)
    jpgs = []
    for i, ((u, p), foto, estilo) in enumerate(zip(elegidas, fotos, estilos), 1):
        jpgs.append(P.slide_carrusel(p.get("seccion") or "Nacionales", p.get("volanta") or "", p["titular"],
                                     p.get("bajada") or "", carpeta / f"carrusel_{i:02d}.jpg", sitio=WEB.SITIO,
                                     idx=i, total=total, semilla=_semilla(u), foto=foto, estilo=estilo))
    titulares = [p["titular"] for _, p in elegidas]
    caption = caption_carrusel(titulares, ahora)
    if resumen_formato() == "reel":
        mp4, portada = video_del_resumen(jpgs, carpeta / f"resumen_{ahora:%Y%m%d}.mp4", ahora)
        if not publicar:
            return {"estado": "simulado", "formato": "reel", "diapositivas": len(jpgs), "caption": caption,
                    "archivo": str(mp4), "portada": str(portada)}
        if esperar:
            _esperar_hasta(HORA_RESUMEN_REEL)
        res = publicar_resumen_reel(mp4, portada, caption, texto_album_facebook(titulares, ahora),
                                    ahora.strftime("%Y%m%d"))
        res.update(formato="reel", diapositivas=len(jpgs), piezas=[u for u, _ in elegidas])
        mem["carruseles"][dia] = res
        return res
    if not publicar:
        return {"estado": "simulado", "diapositivas": len(jpgs), "caption": caption,
                "archivos": [str(j) for j in jpgs]}
    if esperar:                                      # la corrida de las 22 publica a las 23 (24-25/10/2026)
        _esperar_hasta(HORA_RESUMEN_REEL)
    res = _resultado(publicar_carrusel, jpgs, caption, ahora.strftime("%Y%m%d"), False)
    res["piezas"] = [u for u, _ in elegidas]
    if carrusel_facebook():
        texto_fb = texto_album_facebook(titulares, ahora)
        if fb_resumen() == "album":
            res["facebook"] = _resultado(publicar_album_facebook, jpgs, texto_fb)
        elif fb_resumen() == "reel":
            mp4, _portada = video_del_resumen(jpgs, carpeta / f"resumen_{ahora:%Y%m%d}.mp4", ahora)
            pieza_fb = {"descripcion_tiktok": texto_fb, "video": {"duracion": SEG_POR_PLACA_RESUMEN * 10, "alto": 1920}}
            res["facebook"] = _resultado(PUB.publicar_facebook, pieza_fb, mp4)
        else:
            res["facebook"] = _resultado(publicar_foto_facebook, Path(jpgs[0]), texto_fb)
    mem["carruseles"][dia] = res
    return res


# =============================================================================
# La pasada
# =============================================================================

def _hora_del_carrusel(esperar: str = "") -> datetime:
    hh, mm = (int(x) for x in esperar.split(":")) if esperar else HORA_CARRUSEL
    return _ahora().replace(hour=hh, minute=mm, second=0, microsecond=0)


def colas_de_variedad(notas_var: list, ahora: datetime, senales: dict = None, ranking: dict = None) -> dict:
    """{categoría: candidatas de más a menos IMPACTO} (nacionales/categorias.py). `ranking`, si viene, se
    llena con las 3 mejores de cada categoría (para el informe)."""
    if not notas_var:
        return {}
    por_cat = CAT.candidatas(notas_var, ahora.timestamp(), senales)
    if ranking is not None:
        for c, lista in por_cat.items():
            ranking[c] = [{"impacto": x["impacto"], "titulo": x["titulo"], "fuentes": x.get("fuentes") or [],
                           "razones": x.get("impacto_razones") or [], "url": x["url"]} for x in lista[:3]]
    return {c: list(l) for c, l in por_cat.items() if l}


def topes_de_la_pasada(mem: dict, dia: str) -> dict:
    """{categoría: cuántas piezas puede sumar en esta pasada} («» = nacionales generales): el tope por
    pasada, sin pasarse del tope del día."""
    hoy = {}
    for p in de_hoy(mem, dia):
        hoy[p.get("categoria") or ""] = hoy.get(p.get("categoria") or "", 0) + 1
    topes = {"": max(0, min(_entero("NAC_POR_PASADA", POR_PASADA), _entero("NAC_POR_DIA", POR_DIA) - hoy.get("", 0)))}
    for c in CAT.CATEGORIAS:
        topes[c] = max(0, min(CAT.tope_pasada(c), CAT.cupo_dia(c) - hoy.get(c, 0)))
    return topes


# Mundo: lo que se viraliza son los VIDEOS (pedido del editor, 18/10/2026). Entre los temas fuertes, va
# primero el que trae su video original, si no está más de VIDEO_MARGEN puntos abajo del primero.
CON_VIDEO_PRIMERO = {"internacionales"}
VIDEO_MARGEN = 10


def adelantar_con_video(cola: list, sirve, leer, mirar: int = 4) -> bool:
    """Pone primero en `cola` al primer tema (de los `mirar` primeros que sirven) cuya nota, o la de otro
    portal del mismo tema, trae video, si su impacto está a VIDEO_MARGEN o menos del primero. True si
    cambió el orden."""
    utiles = [c for c in cola if sirve(c)][:mirar]
    if not utiles:
        return False
    tope = (utiles[0].get("impacto") or 0) - VIDEO_MARGEN
    for c in utiles:
        if (c.get("impacto") or 0) < tope:
            break
        urls = [c["url"]] + list(c.get("otras_urls") or [])[:2]
        if any((leer(u) or {}).get("video") for u in urls):
            if c is not cola[0]:
                cola.remove(c)
                cola.insert(0, c)
                return True
            return False
    return False


def formato_probable(c: dict, cat: str, leer) -> str:
    """«reel» si la nota (o la de otro portal del mismo tema) trae video; si no, «carrusel»."""
    if AG.solo_reel(cat):
        return "reel"
    urls = [c["url"]] + list(c.get("otras_urls") or [])[:2]
    return "reel" if any((leer(u) or {}).get("video") for u in urls) else "carrusel"


def adelantar_formato(cola: list, quiero: str, cat: str, sirve, leer, mirar: int = 3) -> bool:
    """Pone primero, de las `mirar` mejores que sirven, la primera que saldría en el formato `quiero`
    (intercalar reel y carrusel, pedido del 19/10/2026). True si cambió el orden."""
    for c in [x for x in cola if sirve(x)][:mirar]:
        if formato_probable(c, cat, leer) == quiero:
            if c is not cola[0]:
                cola.remove(c)
                cola.insert(0, c)
                return True
            return False
    return False


def formato_buscado(cat: str, formatos: dict, ultimo: str) -> str:
    """Qué formato conviene para la próxima de `cat`: el otro del que ya salió en esa categoría (1 reel y 1
    carrusel); si todavía no salió ninguna, el otro del último posteo. "" si da igual."""
    if AG.solo_reel(cat):
        return ""
    ya = formatos.get(cat) or []
    base = ya[-1] if ya else ultimo
    return {"reel": "carrusel", "carrusel": "reel", "imagen": "reel"}.get(base or "", "")


def proxima_categoria(colas: dict, topes: dict, hechas: dict, ultima=None, permitir_igual: bool = False):
    """La categoría del próximo turno: la de la mejor candidata que queda (impacto en la variedad,
    puntos en las generales) menos PENALIDAD_CATEGORIA por pieza que ya salió en la pasada. Nunca la
    del turno anterior, salvo `permitir_igual` (no queda otra). None si no queda nada."""
    def peso(c):
        x = colas[c][0]
        return (((x.get("puntos") if c in AG.GENERALES_TODAS else x.get("impacto")) or 0)
                - PENALIDAD_CATEGORIA * hechas.get(c, 0))
    opciones = [c for c, l in colas.items() if l and hechas.get(c, 0) < topes.get(c, 0)
                and (permitir_igual or c != ultima)]
    return max(opciones, key=lambda c: (peso(c), c == ""), default=None)


def pasada(publicar: bool, cuantos: int = 0, solo_carrusel: bool = False, esperar_carrusel: str = "",
           con_carrusel: bool = False, redactar=None, notas=None, notas_variedad=None,
           leer_pagina=None, senales=None, fila=None, agenda: bool = False) -> dict:
    """`agenda=True` (19/10/2026): la corrida propia de nacionales (11, 12, 16, 18 o 21; nacionales/agenda.py),
    con sus categorías del día, 2 de cada una, un posteo cada 30 min (15 el finde), intercaladas en
    categoría y formato. Sin `agenda`, la pasada de antes (en la fila de 15 minutos de policiales)."""
    notas_inyectadas = notas
    mem = cargar()
    ahora = _ahora()
    inicio = AG.corrida(ahora) if agenda else None
    modo = AG.modo(inicio) if agenda else ""
    dia = ahora.date().isoformat()
    carpeta = SALIDA / ahora.strftime("%Y-%m-%d_%H%M")
    informe = {"cuando": ahora.isoformat(timespec="seconds"), "publicar": publicar, "piezas": [],
               "descartadas": [], "fallas": []}

    if agenda:
        informe["corrida"] = {"inicio": inicio.isoformat(timespec="minutes"), "topes": AG.topes(inicio),
                              "modo": modo}
        if not informe["corrida"]["topes"]:
            informe["estado"] = "nada"
            return informe
        # 29/12/2026: un aviso de madrugada (el de las 4 de antes) cae en la corrida de las 22, que está apagada:
        # el carrusel solo sale si lo disparan a su hora.
        if modo == "carrusel" and ahora - inicio > timedelta(hours=2):
            informe["estado"] = "fuera_de_hora"
            return informe
        # Una sola corrida por horario: la de cron-job.org o la de respaldo de GitHub, la primera que llega.
        if publicar and os.environ.get("GITHUB_ACTIONS") == "true":
            guardia = TURNOS.Fila(AG.corrida_id(inicio))
            if not guardia.tomar(0, "nacionales", "corrida"):
                informe["estado"] = "ya_corrio"
                return informe

    if publicar:
        # Los Shorts de pasadas anteriores: ¿YouTube los terminó de procesar? (17/10/2026)
        for aviso in PUB.verificar_shorts(mem["piezas"]):
            informe.setdefault("avisos", []).append(aviso)

    if not solo_carrusel:
        if notas is None:
            notas, fallas = IB.bajar()
            # Una sección caída es un aviso, no una falla: las otras alcanzan.
            informe.setdefault("avisos", []).extend(f"Infobae {f}" for f in fallas)
            if not notas:
                raise RuntimeError("Infobae no devolvió ninguna nota: " + "; ".join(fallas))
        cands = F.candidatas(notas, ahora.timestamp())
        informe["candidatas"] = len(cands)
        # Señales de impacto (18/10/2026): más leídas, búsquedas de Google, Google News y YouTube. Una
        # sola vez por pasada; en las pruebas, solo lo que se le pasa.
        if senales is None:
            senales = SE.juntar() if notas_inyectadas is None else SE.vacias()
            informe.setdefault("avisos", []).extend(f"señal {f}" for f in senales.get("fallas") or [])
        informe["senales"] = {k: len(senales.get(k) or []) for k in ("mas_leidas", "tendencias", "google_news",
                                                                      "youtube", "videos_medios")}
        if notas_inyectadas is None:
            # Nacionales generales: Ámbito, El Cronista, La Nación y Clarín dan la cobertura del tema.
            otras, fallas_otras, _ = PO.bajar(PO.FUENTES_NACIONALES)
            informe["avisos"].extend(f"nacionales {f}" for f in fallas_otras)
            cands = IM.realzar_generales(cands, otras, senales, ahora.timestamp())
        if leer_pagina is None and notas_inyectadas is not None:
            leer_pagina = lambda url: {}             # noqa: E731 — en las pruebas, nunca la red
        # Variedad (deportes, espectáculos, mundo, virales, cine y series, IA): todos los portales del PDF.
        if notas_variedad is None:
            notas_variedad = []
            # 28/12/2026: si la corrida no lleva ninguna categoría de variedad (la web de las 4 con 10 notas), ni se
            # bajan esos portales ni se le pide a la IA que marque los virales.
            con_variedad = not agenda or any(c in CAT.CATEGORIAS or c == AG.VIRALES_SHORT for c in AG.topes(inicio))
            if notas_inyectadas is None and con_variedad:      # en las pruebas, solo lo que se le pasa
                notas_variedad, fallas_var, conteo = CAT.bajar()
                informe.setdefault("avisos", []).extend(f"portal {f}" for f in fallas_var)
                informe["fuentes_variedad"] = conteo
        informe["ranking_variedad"] = {}
        colas = {"": list(cands)}
        colas.update(colas_de_variedad(notas_variedad, ahora, senales, informe["ranking_variedad"]))
        topes = topes_de_la_pasada(mem, dia)
        if agenda:
            # Cada corrida tiene sus 2 por categoría, y punto: que no corra dos veces lo cuida la guardia
            # de la corrida. (Hasta el 19/10 se restaba lo publicado en el día, y lo de la madrugada —de la
            # última pasada de la noche anterior— dejó en cero las generales de las 16.)
            topes = dict(AG.topes(inicio))
            # Lunes a viernes, las generales en 3 filas: política, economía y sociedad (20/10/2026, noche).
            generales = colas.get("", [])
            if any(s in topes for s in AG.SUBGENERALES):
                for c in colas.pop("", []):
                    s = AG.subgeneral(c, solo_nacional=modo != "web")
                    if s:                            # lo local, de la región o de la provincia, no
                        colas.setdefault(s, []).append(dict(c, subgeneral=s))
            # La web de las 4 suma las generales de más puntos para Chivilcoy (v11, 25/10/2026: las que
            # subía la corrida de las 22). Van después de política, economía y sociedad: lo que ya salió
            # ahí no se repite (elegir) y entran las siguientes.
            if modo == "web" and topes.get(AG.GENERALES):
                colas[AG.GENERALES] = sorted(generales, key=lambda c: -(c.get("puntos") or 0))
            # v12 (25/10/2026, noche): 5 virales más, como Short + web, de la misma fila de virales.
            if modo == "web" and topes.get(AG.VIRALES_SHORT):
                colas[AG.VIRALES_SHORT] = list(colas.get("virales") or [])
            # v14 (30/10/2026): ANSES, jubilaciones y dólar, las primeras de la web, con firma al pie.
            if modo == "web" and topes.get(AG.SERVICIOS):
                colas[AG.SERVICIOS] = cola_servicios(generales, notas, ahora.timestamp())
            colas = {c: l for c, l in colas.items() if topes.get(c)}
            # «Mundo» (20/10/2026): solo internacionales con algo policial o de violencia/conflicto.
            if "internacionales" in colas and modo != "web":
                colas["internacionales"] = [c for c in colas["internacionales"] if AG.es_mundo(c)]
        informe["topes"] = topes
        # Agenda v8 (24/10/2026): la de las 4 es solo web y la de las 22, el carrusel. Sin fila ni turnos.
        if modo == "web":
            corrida_web(colas, topes, mem, publicar, carpeta, ahora, dia, redactar, leer_pagina, informe)
            return _cierre(informe, mem, publicar, carpeta)
        if modo == "carrusel":
            corrida_carrusel(colas.get("", []), topes.get("", 0), mem, publicar, carpeta, ahora, dia, redactar,
                             leer_pagina, informe)
            return _cierre(informe, mem, publicar, carpeta)

        # LA FILA (18/10/2026, noche; reels/turnos.py): un posteo cada 15 minutos entre policiales y
        # nacionales, nunca dos de la misma categoría seguidos. Policiales reserva los suyos; esta pasada
        # toma de a uno los que quedan libres. Fuera de GitHub (simulaciones, pruebas) la fila es local.
        if agenda:
            # La corrida propia: sus turnos (cada 30 min, 15 el finde) en una fila local, sin policiales.
            pid = AG.corrida_id(inicio)
            fila = fila or TURNOS.Fila(pid, token="")
            # Cuántos pueden salir de verdad (no más que las candidatas de cada categoría): de eso depende
            # cuánto se achica el espaciado para terminar antes de la corrida siguiente.
            posibles = sum(min(n, len(colas.get(c) or [])) for c, n in topes.items())
            # El finde, las 6 más virales (1 por categoría) de las 7 categorías.
            if AG.maximo(inicio):
                posibles = min(posibles, AG.maximo(inicio))
            turnos = AG.turnos(inicio, posibles, holgura=posibles, ahora=ahora)
            cuantos = cuantos or posibles
        else:
            pid = TURNOS.pasada_actual(ahora)
            if fila is None:
                remota = publicar and TURNOS.activa() and os.environ.get("GITHUB_ACTIONS") == "true"
                fila = TURNOS.Fila(pid, token=None if remota else "")
            turnos = TURNOS.grilla(pid)
        informe["fila"] = {"pasada": pid, "turnos": [t.strftime("%H:%M") for t in turnos], "ajenos": []}
        if publicar:
            fila.barrer(ahora)
        hechas = {}                                  # piezas de esta pasada por categoría
        formatos = {}                                # categoría → formatos que ya salieron
        ultimo_formato = [""]
        contadas = []                                # los temas de esta pasada (también simulando)
        usadas = set()

        def sirve(c: dict) -> bool:
            if c["url"] in usadas:
                return False
            return bool(elegir([c], mem, 1, ahora, contadas))

        paginas = {}                                 # url → ficha: cada página se lee una sola vez

        def leer_una(url):
            if url not in paginas:
                paginas[url] = dict((leer_pagina or CAT.leer_pagina)(url) or {})
            return paginas[url]

        def preparar(ultima):
            """La próxima pieza: la categoría con el tema más fuerte que no sea la del turno anterior."""
            for _intento in range(120):              # solo reel: muchas se caen por no traer video
                cat = (proxima_categoria(colas, topes, hechas, ultima)
                       or proxima_categoria(colas, topes, hechas, ultima, permitir_igual=True))
                if cat is None:
                    return None
                if cat in CON_VIDEO_PRIMERO or (agenda and AG.solo_reel(cat) and not AG.reel_con_foto(cat)):
                    adelantar_con_video(colas[cat], sirve, leer_una)
                if agenda:
                    quiero = formato_buscado(cat, formatos, ultimo_formato[0])
                    if quiero:
                        adelantar_formato(colas[cat], quiero, cat, sirve, leer_una)
                c = colas[cat].pop(0)
                if not sirve(c):
                    continue
                usadas.add(c["url"])
                try:
                    pieza = armar(c, carpeta, redactar, leer_una)
                except Exception as e:               # noqa: BLE001 — la IA o el motor: se sigue con otra
                    if bloqueada_por_ia(e):
                        _descartar_bloqueada(c, mem, publicar, ahora, informe, e)
                    else:
                        informe["fallas"].append(
                            f"no se pudo armar «{c['titulo'][:60]}»: {type(e).__name__}: {e}"[:300])
                    continue
                if not pieza["guion"]["apta"]:
                    informe["descartadas"].append({"titulo": c["titulo"], "motivo": pieza["guion"]["motivo"],
                                                   "categoria": c.get("categoria") or ""})
                    if publicar:
                        mem["descartadas"][c["url"]] = {"motivo": pieza["guion"]["motivo"],
                                                        "cuando": ahora.isoformat(timespec="seconds")}
                    continue
                hechas[cat] = hechas.get(cat, 0) + 1
                formatos.setdefault(cat, []).append(pieza.get("formato") or "")
                ultimo_formato[0] = pieza.get("formato") or ""
                return pieza
            return None

        fb_dia = sum(1 for p in de_hoy(mem, dia) if _ok(p.get("facebook")))
        fb_pasada = 0
        shorts = _shorts_hoy(mem, dia) if publicar else 0
        maximo = cuantos or len(turnos)
        pieza = preparar(None)
        for k, turno in enumerate(turnos):
            if pieza is None or len(informe["piezas"]) >= maximo:
                break
            if publicar:
                if turno < _ahora() - TURNOS.TOLERANCIA_ATRASO:
                    continue                         # ese turno ya pasó (la pasada arrancó tarde)
                falta = (turno - _ahora()).total_seconds()
                if falta > 0:
                    _dormir(falta)
            ocupados = fila.ocupados()
            if k in ocupados:                        # un policial (o una corrida repetida)
                informe["fila"]["ajenos"].append(f"{turno:%H:%M} {ocupados[k].get('categoria')}")
                continue
            cat = pieza["nota"].get("categoria") or ""
            # Nunca dos de la misma categoría seguidos (en la fila con policiales). En la agenda propia ya
            # lo cuida proxima_categoria, y una corrida de una sola categoría (generales) no pierde turnos.
            if not agenda and (ocupados.get(k - 1) or {}).get("categoria") == (cat or "general"):
                continue
            if not fila.tomar(k, "nacionales", cat or "general", pieza["guion"]["titular"]):
                continue
            # Con el carrusel prendido (ya no lo está), sale a su hora con lo publicado hasta ahí.
            if con_carrusel and "carrusel" not in informe and _ahora() >= _hora_del_carrusel(esperar_carrusel):
                informe["carrusel"] = carrusel(mem, publicar, carpeta, _ahora())
            a_fb = ((pieza["guion"].get("viral") or 0) >= FB_VIRAL_MINIMO
                    and fb_pasada < _entero("NAC_FB_POR_PASADA", FB_POR_PASADA)
                    and fb_dia + fb_pasada < _entero("NAC_FB_POR_DIA", FB_POR_DIA))
            fb_pasada += a_fb
            con_youtube = shorts < PUB.tope_youtube()
            nota, g = pieza["nota"], pieza["guion"]
            res = publicar_pieza(pieza, a_fb, publicar, con_youtube)
            shorts += _ok(res.get("youtube"))
            # TikTok por Buffer (17/10/2026, etapa 6): el video va al buzón del distribuidor, que lo
            # intercala con el resto. Solo si salió la nota (a X llega como nota de la web).
            if publicar and _ok(res.get("web")):
                yt = res.get("youtube") or {}
                mp4 = Path(pieza["video"]["archivo"])
                nombre = f"nacional_{hashlib.sha1(nota['url'].encode()).hexdigest()[:10]}_{mp4.name}"
                ev_id = DIST.dejar_nacional(pieza, mp4, res["web"].get("url") or "",
                                            yt.get("url") or "" if _ok(yt) else "",
                                            PUB.subir_a_release, nombre)
                res["tiktok_buzon"] = ({"estado": "ok", "id": ev_id} if ev_id else
                                       {"estado": "omitida", "detalle": "no se pudo dejar en el buzón"})
            registro = _registro(pieza, res, dia, f"{turno:%H:%M}")
            informe["piezas"].append(registro)
            for red, r in res.items():
                if r.get("estado") == "fallo":
                    informe["fallas"].append(f"{red}: «{g['titular'][:50]}»: {r.get('error')}")
            contadas.append({"titulo": g["titular"], "tema": nota.get("tema") or []})
            if publicar:
                mem["piezas"][nota["url"]] = registro
                guardar(mem)                         # tras cada pieza: un corte no borra lo hecho
            pieza = preparar(nota.get("subgeneral") or cat)

    return _cierre(informe, mem, publicar, carpeta, con_carrusel or solo_carrusel, solo_carrusel, esperar_carrusel)


def _registro(pieza: dict, res: dict, dia: str, turno: str) -> dict:
    """Lo que queda en la memoria (y en el informe) de una pieza publicada."""
    nota, g = pieza["nota"], pieza["guion"]
    return {"titulo_original": nota["titulo"], "titular": g["titular"], "volanta": g["volanta"],
            "categoria": nota.get("categoria") or "", "formato": pieza.get("formato") or "",
            "subgeneral": nota.get("subgeneral") or "",
            "medio_origen": PO.fuente_de(nota) if nota.get("categoria") else (nota.get("medio") or ""),
            "video_original": pieza.get("video_original") or "",
            "impacto": nota.get("impacto"), "impacto_razones": nota.get("impacto_razones") or [],
            "fuentes": nota.get("fuentes") or [],
            "bajada": g.get("bajada") or "", "seccion": g["seccion"], "tema": nota.get("tema") or [], "viral": g["viral"],
            "puntos": nota.get("puntos"), "nivel": nota.get("nivel"), "cobertura": nota.get("cobertura"),
            "dia": dia, "cuando": _ahora().isoformat(timespec="seconds"), "via": g.get("via"),
            "turno": turno,
            "copia": (g.get("copia") or {}).get("racha"),
            # La foto, para el carrusel de las 22 (otra corrida: se vuelve a bajar).
            "foto_url": (pieza.get("foto") or {}).get("url") if (pieza.get("foto") or {}).get("archivo") else "",
            "foto": (pieza.get("foto") or {}).get("credito") or (pieza.get("foto") or {}).get("motivo"),
            **res}


NOMBRE_CATEGORIA = {"": "generales", AG.VIRALES_SHORT: "virales con Short",
                    AG.SERVICIOS: "servicio (ANSES, jubilaciones, dólar)"}     # para el informe


def bloqueada_por_ia(e: Exception) -> bool:
    """¿Gemini se negó a redactar la nota (contenido bloqueado)? Eso es un descarte de la nota, no una falla
    de la corrida (26/10/2026: una sola así dejó en rojo la de las 4, que había subido 29 notas)."""
    return ia_no_pudo(e) or any(x in str(e) for x in ("PROHIBITED_CONTENT", "blockReason", "SAFETY"))


def ia_no_pudo(e) -> bool:
    """¿La IA contestó, pero su JSON no se pudo leer en ningún intento (reels/ia.py, «JSON cortado»)? Pasó
    con la misma nota dos noches seguidas (29 y 30/10/2026, «Denunciaron a un influencer…»): la de las 4
    quedaba en rojo y, como no quedaba anotada, la volvía a intentar al día siguiente. También es un
    descarte de esa nota, no una falla de la corrida."""
    return e is not None and "JSON cortado" in str(e)


def _descartar_bloqueada(c: dict, mem: dict, publicar: bool, ahora: datetime, informe: dict, e=None):
    motivo = ("la IA no devolvió la nota completa (JSON roto en todos los intentos)" if ia_no_pudo(e)
              else "la IA no quiso redactarla (contenido bloqueado por Gemini)")
    informe["descartadas"].append({"titulo": c["titulo"], "motivo": motivo,
                                   "categoria": c.get("subgeneral") or c.get("categoria") or ""})
    if publicar:
        mem["descartadas"][c["url"]] = {"motivo": motivo, "cuando": ahora.isoformat(timespec="seconds")}


INTENTOS_POR_NOTA = 3       # candidatas que se prueban, como mucho, por cada nota que se busca


def cola_servicios(generales: list, notas: list, ahora_ts: float) -> list:
    """Las candidatas de servicio (v14): las generales que hablan de ANSES, jubilaciones o dólar y, además,
    las de Infobae que el filtro de Chivilcoy deja afuera por ser «de todos los días» («ANSES: quiénes cobran
    hoy», «El dólar bajó en el mercado local»: medido el 30/10/2026, 3 candidatas contra 7 en bruto), que son
    justo las que Google lleva a Discover. Una por tema; primero las de más puntos y después las más nuevas.
    Nunca la sección policiales de Infobae."""
    salida = [c for c in generales if AG.es_servicio(c)]
    urls = {c["url"] for c in salida}
    sueltas = [dict(n, puntos_base=0, nivel="nacional", motivos=["servicio"])
               for n in notas or []
               if AG.es_servicio(n) and n.get("url") not in urls and "/policiales/" not in (n.get("url") or "")
               and ahora_ts - (n.get("fecha") or 0) <= F.HORAS_VENTANA * 3600]
    for grupo in F.agrupar(sueltas):
        mejor = max(grupo, key=lambda x: x.get("fecha") or 0)
        salida.append(dict(mejor, puntos=0, cobertura=len(grupo), tema=sorted(F.palabras_tema(mejor)), otras=[]))
    return sorted(salida, key=lambda c: (-(c.get("puntos") or 0), -(c.get("fecha") or 0)))


FIRMANTES_SERVICIO = ("Matías Zucchi", "Eduardo Beltramo")


def firma_personal() -> bool:
    """10/12/2026 (pedido del usuario): las notas de la web ya no llevan el nombre de Matías ni de Eduardo; firma
    «Redacción» (diario_web, src/lib/autores.js). NAC_FIRMA_SERVICIO=1 vuelve a la firma intercalada."""
    return os.environ.get("NAC_FIRMA_SERVICIO", "0").strip() == "1"


def _firma_servicio(mem: dict, publicar: bool) -> str:
    """El que firma la próxima nota de servicio: uno y otro, intercalados (v14, 30/10/2026). El último que
    firmó queda en la memoria, así se alterna también de un día al otro."""
    ultimo = mem.get("firma_servicio") or FIRMANTES_SERVICIO[-1]
    i = FIRMANTES_SERVICIO.index(ultimo) if ultimo in FIRMANTES_SERVICIO else -1
    siguiente = FIRMANTES_SERVICIO[(i + 1) % len(FIRMANTES_SERVICIO)]
    if publicar:
        mem["firma_servicio"] = siguiente
    return siguiente


def firmar(pieza: dict, nombre: str) -> None:
    """La firma al pie del cuerpo de la web: «Por Matías Zucchi.». diario_web (src/lib/autores.js) la lee y
    pone al autor arriba, con su página, en el NewsArticle y en la meta author."""
    web = pieza.setdefault("web", {})
    web["cuerpo"] = (web.get("cuerpo") or "").rstrip() + f"\n\nPor {nombre}."
    pieza["firma"] = nombre


def _una_pieza_web(c: dict, mem: dict, publicar: bool, carpeta: Path, ahora: datetime, dia: str, redactar, leer,
                   informe: dict, contadas: list, con_short: bool = False, con_firma: bool = False):
    """Arma y publica (solo en la web) una candidata. Devuelve el registro, o None si no salió.
    con_short (v12): además, el Short de YouTube con su video (la nota de la web lo lleva adentro); sin video
    no sale, y queda para las virales solo web. con_firma (v14): la nota de servicio lleva la firma
    intercalada de Matías Zucchi o Eduardo Beltramo."""
    try:
        pieza = armar(c, carpeta, redactar, leer, solo_web=not con_short)
    except Exception as e:                           # noqa: BLE001 — la IA: se sigue con otra
        if bloqueada_por_ia(e):
            _descartar_bloqueada(c, mem, publicar, ahora, informe, e)
        else:
            informe["fallas"].append(f"no se pudo armar «{c['titulo'][:60]}»: {type(e).__name__}: {e}"[:300])
        return None
    if not pieza["guion"]["apta"]:
        informe["descartadas"].append({"titulo": c["titulo"], "motivo": pieza["guion"]["motivo"],
                                       "categoria": c.get("subgeneral") or c.get("categoria") or ""})
        if publicar and not con_short:               # la que no sirve para Short puede ir solo a la web
            mem["descartadas"][c["url"]] = {"motivo": pieza["guion"]["motivo"],
                                            "cuando": ahora.isoformat(timespec="seconds")}
        return None
    if con_firma and firma_personal():
        firmar(pieza, _firma_servicio(mem, publicar))
    if con_short:
        con_youtube = _shorts_hoy(mem, dia) < PUB.tope_youtube() if publicar else True
        # El reel de PRUEBA en Instagram (10/11/2026), hasta NAC_IG_PRUEBA_VIRALES por día, y solo si el
        # reel salió con el VIDEO de la nota (12/11/2026: con foto, no).
        hechas = (_ig_prueba_hoy(mem, dia) if publicar else
                  sum(1 for x in informe["piezas"] if (x.get("ig_prueba") or {}).get("estado") == "simulado"))
        prueba = hechas < ig_prueba_virales() and bool((pieza.get("video") or {}).get("con_video"))
        res = publicar_pieza(pieza, False, publicar, con_youtube, instagram=False, ig_prueba=prueba)
    else:
        res = publicar_solo_web(pieza, publicar)
    registro = _registro(pieza, res, dia, _ahora().strftime("%H:%M"))
    if pieza.get("firma"):
        registro["firma"] = pieza["firma"]
    informe["piezas"].append(registro)
    for red, r in res.items():
        if r.get("estado") == "fallo":
            informe["fallas"].append(f"{red}: «{pieza['guion']['titular'][:50]}»: {r.get('error')}")
    contadas.append({"titulo": pieza["guion"]["titular"], "tema": c.get("tema") or []})
    if publicar:
        mem["piezas"][c["url"]] = registro
        guardar(mem)                                 # tras cada pieza: un corte no borra lo hecho
    return registro if (_ok(res["web"]) or not publicar) else None


def corrida_web(colas: dict, topes: dict, mem: dict, publicar: bool, carpeta: Path, ahora: datetime, dia: str,
                redactar, leer, informe: dict):
    """La corrida de las 4 (agenda v8): hasta topes[cat] notas de cada categoría, SOLO en la web, una detrás
    de otra (en la web no hace falta espaciarlas)."""
    contadas = []
    paginas = {}
    total, subidas = AG.web_total(), 0               # 28/12/2026: 10 notas entre todas

    def leer_una(url):
        if url not in paginas:
            paginas[url] = dict((leer or CAT.leer_pagina)(url) or {})
        return paginas[url]

    # Las de servicio primero (v14: son las que Google lleva a Discover) y después las virales con Short,
    # antes que las solo web.
    primero = (AG.SERVICIOS, AG.VIRALES_SHORT)
    for cat in ([c for c in primero + tuple(AG.WEB) if c in topes]
                + [c for c in topes if c not in AG.WEB and c not in primero]):
        hechas = intentos = 0
        for c in colas.get(cat) or []:
            if hechas >= topes[cat] or intentos >= topes[cat] * INTENTOS_POR_NOTA or (total and subidas >= total):
                break
            if AG.vencida(c, ahora):                     # «quiénes cobran hoy» de ayer (29/12/2026)
                informe.setdefault("avisos", []).append(f"nota de un día que ya pasó: {c['titulo'][:90]}")
                continue
            # «ANSES: quiénes cobran hoy» se llama igual todos los días: la de ayer no puede frenar la de hoy.
            horas = max(.1, (ahora - ahora.replace(hour=0, minute=0, second=0)).total_seconds() / 3600)
            if not elegir([c], mem, 1, ahora, contadas, horas=horas if AG.de_un_dia(c) else 0):
                continue
            intentos += 1
            if _una_pieza_web(c, mem, publicar, carpeta, ahora, dia, redactar, leer_una, informe, contadas,
                              con_short=cat == AG.VIRALES_SHORT, con_firma=cat == AG.SERVICIOS):
                hechas += 1
                subidas += 1
        informe.setdefault("por_categoria", {})[cat] = hechas


def corrida_carrusel(cola: list, n: int, mem: dict, publicar: bool, carpeta: Path, ahora: datetime, dia: str,
                     redactar, leer, informe: dict):
    """La corrida de las 22 (agenda v8): las `n` generales MÁS IMPORTANTES DEL DÍA para Chivilcoy (los
    «puntos» de filtro.py) entre lo que ya salió hoy en la web (la corrida de las 4) y lo nuevo de la noche;
    lo nuevo que entra también queda como nota en la web. Después, el carrusel con esas `n`."""
    ya = {u for c in mem["carruseles"].values() if _ok(c) for u in c.get("piezas") or []}
    previas = [(p.get("puntos") or 0, 1, u, p) for u, p in mem["piezas"].items()
               if p.get("dia") == dia and not p.get("categoria") and _ok(p.get("web")) and u not in ya]
    nuevas = [(c.get("puntos") or 0, 0, c["url"], c) for c in cola if c["url"] not in mem["piezas"]]
    contadas, elegidas, intentos = [], [], 0
    paginas = {}

    def leer_una(url):
        if url not in paginas:
            paginas[url] = dict((leer or CAT.leer_pagina)(url) or {})
        return paginas[url]

    for _puntos, previa, url, x in sorted(previas + nuevas, key=lambda t: (-t[0], -t[1])):
        if len(elegidas) >= n:
            break
        if previa:
            elegidas.append((url, x))
            continue
        if intentos >= n * INTENTOS_POR_NOTA or not elegir([x], mem, 1, ahora, contadas):
            continue
        intentos += 1
        reg = _una_pieza_web(x, mem, publicar, carpeta, ahora, dia, redactar, leer_una, informe, contadas)
        if reg:
            elegidas.append((url, reg))
    de_antes = {u for _p, _x, u, _r in previas}
    informe["elegidas_carrusel"] = [{"titular": p.get("titular"), "puntos": p.get("puntos"),
                                     "de": "web de hoy" if u in de_antes else "nueva"} for u, p in elegidas]
    informe["carrusel"] = carrusel(mem, publicar, carpeta, _ahora(), elegidas=elegidas, esperar=True)
    if informe["carrusel"].get("estado") == "fallo":
        informe["fallas"].append(f"carrusel: {informe['carrusel'].get('error')}")
    if (informe["carrusel"].get("facebook") or {}).get("estado") == "fallo":
        informe["fallas"].append(f"carrusel en Facebook: {informe['carrusel']['facebook'].get('error')}")


def _cierre(informe: dict, mem: dict, publicar: bool, carpeta: Path, con_carrusel: bool = False, solo_carrusel: bool = False,
            esperar_carrusel: str = "") -> dict:
    if con_carrusel and "carrusel" not in informe:
        objetivo = _ahora().replace(hour=HORA_CARRUSEL[0], minute=HORA_CARRUSEL[1], second=0, microsecond=0)
        if esperar_carrusel:
            hh, mm = (int(x) for x in esperar_carrusel.split(":"))
            objetivo = _ahora().replace(hour=hh, minute=mm, second=0, microsecond=0)
            falta = (objetivo - _ahora()).total_seconds()
            if 0 < falta <= MAX_ESPERA_CARRUSEL * 60:
                print(f"Esperando hasta las {esperar_carrusel} para el carrusel ({falta / 60:.0f} min)…")
                if publicar:
                    _dormir(falta)
        if solo_carrusel or _ahora() >= objetivo:
            informe["carrusel"] = carrusel(mem, publicar, carpeta, _ahora())
            if informe["carrusel"].get("estado") == "fallo":
                informe["fallas"].append(f"carrusel: {informe['carrusel'].get('error')}")
    if publicar:
        guardar(mem)
        if informe["piezas"] or informe["descartadas"]:
            from reels import auditoria as AU
            AU.anotar("nacionales", {
                "candidatas": informe.get("candidatas"),
                "piezas": [{"titular": p.get("titular"), "categoria": p.get("categoria") or "general",
                            "seccion": p.get("seccion"), "viral": p.get("viral"),
                            "destinos": {r: (p.get(r) or {}).get("estado")
                                         for r in ("youtube", "web", "facebook", "tiktok_buzon") if p.get(r)}}
                           for p in informe["piezas"]],
                "descartadas": [{"titulo": d.get("titulo"), "motivo": d.get("motivo"),
                                 "categoria": d.get("categoria") or "general"} for d in informe["descartadas"]],
            })
    return informe


def resumen(inf: dict) -> str:
    l = [f"### Nacionales ({'PUBLICADO' if inf['publicar'] else 'simulación'}) — {inf['cuando']}", ""]
    if inf.get("corrida"):
        modo = {"web": " (solo web)", "carrusel": " (carrusel del día)"}.get(inf["corrida"].get("modo") or "", "")
        l.append(f"Corrida de las {inf['corrida']['inicio'][11:16]}{modo} · categorías: "
                 + ", ".join(f"{c or 'generales'} {n}" for c, n in inf["corrida"]["topes"].items()))
        if inf.get("por_categoria"):
            l.append("Notas en la web por categoría: "
                     + ", ".join(f"{NOMBRE_CATEGORIA.get(c, c)} {n}" for c, n in inf["por_categoria"].items()))
        if inf.get("elegidas_carrusel"):
            l.append("Carrusel: " + " · ".join(f"{i}. {e['titular']} ({e['de']}, {e['puntos']} pts)"
                                               for i, e in enumerate(inf["elegidas_carrusel"], 1)))
        l.append("")
    if inf.get("estado"):
        l.append({"fuera_de_hora": "Un aviso fuera de horario: no se hace nada.",
                  "ya_corrio": "Esta corrida ya la hizo otra (cron-job.org o el respaldo): no se hace nada.",
                  "nada": "En este horario no sale ninguna categoría."}.get(inf["estado"], inf["estado"]))
        l.append("")
    if "candidatas" in inf:
        l.append(f"Candidatas de Infobae: {inf['candidatas']} · piezas: {len(inf['piezas'])} · "
                 f"descartadas por la IA: {len(inf['descartadas'])}")
        l.append("")
    if inf.get("fila"):
        f = inf["fila"]
        l.append(f"Fila de la pasada {f['pasada']}: un posteo cada {TURNOS.MINUTOS} min, turnos "
                 f"{', '.join(f['turnos'])}" + (f"; de policiales: {', '.join(f['ajenos'])}" if f.get("ajenos") else ""))
        l.append("")
    for p in inf["piezas"]:
        redes = " · ".join(f"{k} {v.get('estado')}" for k, v in p.items()
                           if isinstance(v, dict) and "estado" in v)
        l.append(f"- {p.get('turno') or ''} **{p['titular']}** ({p.get('categoria') or 'general'} · {p['seccion']}, "
                 f"viral {p['viral']}, {p.get('formato') or ''}) — {redes}")
    for d in inf["descartadas"]:
        l.append(f"- ~~{d['titulo'][:90]}~~ — {d['motivo']}")
    if inf.get("ranking_variedad"):
        l.append("\n**Ranking de impacto (variedad):**")
        for cat, lista in inf["ranking_variedad"].items():
            for x in lista:
                l.append(f"- {cat} · **{x['impacto']}** · {x['titulo'][:80]} — {'; '.join(x['razones'][:4])}")
    if inf.get("senales"):
        l.append(f"\nSeñales: {inf['senales']}; notas por portal: {inf.get('fuentes_variedad') or {}}")
    if inf.get("carrusel"):
        c = inf["carrusel"]
        l.append(f"\nCarrusel de Instagram: {c.get('estado')} {c.get('motivo') or ''}"
                 f"{' (' + str(c.get('diapositivas')) + ' diapositivas)' if c.get('diapositivas') else ''}")
    for a in inf.get("avisos") or []:
        l.append(f"- (aviso) {a}")
    if inf["fallas"]:
        l.append("\n**Fallas:**")
        l += [f"- {f}" for f in inf["fallas"]]
    return "\n".join(l)


def main():
    entorno.consola_utf8()
    entorno.cargar()
    ap = argparse.ArgumentParser(description="Noticias nacionales: Infobae → web, Shorts, Facebook y carrusel.")
    ap.add_argument("--publicar", action="store_true", help="publicar de verdad (sin esto, simula)")
    ap.add_argument("--cuantos", type=int, default=0, help="piezas en esta pasada (0 = NAC_POR_PASADA)")
    ap.add_argument("--solo-carrusel", action="store_true", help="solo el carrusel (aunque no sean las 22)")
    ap.add_argument("--sin-carrusel", action="store_true", help="(el carrusel ya viene apagado: 18/10/2026)")
    ap.add_argument("--con-carrusel", action="store_true", help="volver a sacar el carrusel de las 22")
    ap.add_argument("--esperar-carrusel", default="", help="HH:MM: esperar hasta esa hora para el carrusel")
    ap.add_argument("--agenda", action="store_true",
                    help="la corrida propia de las 10, 18 o 21 (nacionales/agenda.py, 19/10/2026)")
    ap.add_argument("--ig-prueba", action="store_true",
                    help="un turno de la fila de reels de prueba (virales y policiales, de 17 a 22)")
    a = ap.parse_args()
    if a.ig_prueba:
        inf = corrida_ig_prueba(a.publicar)
        salio = sum(1 for x in inf["piezas"] if _ok(x["ig_prueba"]))
        print(f"Reels de prueba: {inf['pendientes']} en la fila, {inf.get('hechos_hoy', 0) + salio} hoy, "
              f"{salio} en este turno, {len(inf['fallas'])} con falla. ({inf.get('turno')})")
        # Falla (y avisa) solo si no salió ninguno porque todos fallaron.
        return 1 if inf["fallas"] and not salio and a.publicar else 0
    inf = pasada(a.publicar, a.cuantos, a.solo_carrusel, a.esperar_carrusel, a.con_carrusel and not a.sin_carrusel,
                 agenda=a.agenda)
    texto = resumen(inf)
    print(texto)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(texto + "\n")
    # Falla la corrida (y llega el mail de GitHub) solo si algo NO salió: no por una nota descartada.
    return 1 if inf["fallas"] and a.publicar else 0


if __name__ == "__main__":
    sys.exit(main())
