# -*- coding: utf-8 -*-
"""LAS CORRIDAS PROPIAS DE REELS DE PRUEBA EN INSTAGRAM (14/11/2026, pedido del editor).

«¿Qué medios scrappeás para los reels virales y policiales de prueba? No están saliendo 5 y 5 por día: hacé
2 corridas, una a las 18 para reels virales y una a las 20 para reels de prueba policiales.»

Hasta acá la fila de prueba vivía de lo que SOBRABA de otras corridas: las virales con Short de la de las 4
(entre 1 y 4 por día con el video de la nota) y los policiales con video de la de las 18:30, que casi nunca hay
porque los medios locales suben fotos. Ahora cada grupo tiene su corrida, que busca en ese momento:

- VIRALES (la dispara cron-job.org a las 17:35): los portales de variedad de siempre (Infobae, La Nación,
  Clarín, TN, Ámbito, El Cronista… con los virales que marca Gemini, nacionales/categorias.py). Primero la
  categoría virales y, si no alcanza, Mundo sin violencia. Turnos 18:00, 18:25, 18:50, 19:15 y 19:40.
- POLICIALES (cron-job.org a las 19:45): las secciones de policiales de los portales nacionales que SÍ suben
  video (TN, Infobae, Clarín, La Nación y, desde el 16/12/2026, Crónica; A24 suma el hecho, ver SIN_VIDEO:
  FUENTES_POLICIALES), con prioridad a los hechos de la zona de
  Chivilcoy y después a los de la provincia de Buenos Aires. Turnos 20:00, 20:25, 20:50, 21:15 y 21:40.

Cada pieza: solo si la nota (o la misma noticia en otro portal) trae VIDEO y el video pasa el control de que
es de esa nota (reels/control_video.py, adentro de pasada.armar). La IA se gasta solo en las que tienen video.
Se publica como REEL DE PRUEBA (sin link, sin colab), de a una por turno; la corrida espera entre turnos. Si
arranca tarde, los turnos se corren (10 minutos como mínimo entre uno y otro) sin pasarse del fin de la franja.
Lo publicado queda en la memoria de nacionales (estado/nacionales.json), con «prueba»: el grupo; así no se
repite ni en estas corridas ni en las de nacionales.

25/11/2026: los VIRALES quedan en 0 (rendían 0,03) y se suma la corrida TARDE (cron-job.org a las 15:35):
policiales nacionales con video, turnos 16:00, 16:25 y 16:50.

10/12/2026: cada reel de prueba sale además como SHORT de YouTube, programado para la noche (desde las 21, cada 20
min; meta_short arma título, descripción y etiquetas para el buscador); los de las 20 vuelven a la página de Facebook
(NAC_PRUEBA_FB_NOCHE), y la corrida de las 20 suma 3 policiales virales más, TN primero, solo para YouTube y Facebook
(NAC_PRUEBA_NOCHE_EXTRA). El video va sin la placa de cierre del medio (reels/placa_medio.py).

31/12/2026: APAGADAS las corridas de las 16 y de las 20: la reemplaza una sola, a las 20, que publica los 11 de 21:00 a
02:00, uno cada 30 minutos (nacionales/noche.py). NAC_PRUEBA_NOCHE_UNICA=0 vuelve a lo de acá.

`python -m nacionales.prueba --grupo virales|policiales|tarde [--publicar]`. NAC_PRUEBA_CUANTOS (5),
NAC_PRUEBA_PASO_MIN (25), NAC_PRUEBA_VIRALES_HORA (18:00), NAC_PRUEBA_POLICIALES_HORA (20:00).
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from aprendiz import decidir as APR
from nacionales import agenda as AG
from nacionales import categorias as CAT
from nacionales import filtro as F
from nacionales import pasada as PA
from nacionales import portales as PO
from reels import credito_video as CREDITO
from reels import fuente as FUENTE
from reels import publicador as PUB

TZ_AR = PA.TZ_AR
GRUPOS = {
    # grupo: (variable del primer turno, primer turno de fábrica, fin de la franja)
    "virales": ("NAC_PRUEBA_VIRALES_HORA", "18:00", "19:55"),
    "policiales": ("NAC_PRUEBA_POLICIALES_HORA", "20:00", "21:55"),
    # 25/11/2026: policiales a la tarde (los virales se apagaron). En la memoria quedan como «policiales» (así el
    # informe de métricas los suma a «Reels de prueba · policiales») con «prueba_franja»: «tarde».
    "tarde": ("NAC_PRUEBA_TARDE_HORA", "16:00", "16:55"),
}
CUANTOS_DEFAULT = 5
# 17/11/2026 (pedido del editor: «agregá el que falta del que encuentre»): 11 por día entre los dos grupos. Los
# policiales van después de los virales y completan lo que falta (5 base, hasta 3 más). NAC_PRUEBA_TOTAL=0 apaga.
TOTAL_DIA_DEFAULT = 11
# 10/12/2026: los 6 policiales de la zona de las 23 también salen como reel de prueba (reels/publicador.pol_ig_prueba)
# y van primero en el cupo de ~11 de Instagram: los nacionales de prueba quedan en 5 por día (3 a las 16 y 2 a las
# 20, que completan si a la tarde faltó alguno). NAC_PRUEBA_TOTAL y NAC_PRUEBA_POLICIALES_CUANTOS los cambian.
TOTAL_CON_ZONA = 5
POLICIALES_CON_ZONA = 2
EXTRA_MAX = 3                 # 24/11/2026: con 3 virales, los policiales llegan a 8
PASO_MIN_DEFAULT = 25
PASO_MIN_TARDE = 10           # si la corrida arrancó tarde, lo mínimo entre dos reels
INTENTOS_MAX = 40             # notas que se miran como mucho (cada una lee su página; la IA, solo con video)
HORAS_POLICIALES = 18         # qué tan nuevo tiene que ser un policial
# 20/11/2026: el respaldo de GitHub de las 19:45 llegaba con 5 h de atraso (00:45 del día siguiente), tomaba la
# guardia de ESE día, esperaba 19 h al turno de las 20:00 y moría a los 310 min; a la noche la de cron-job.org
# encontraba la guardia tomada («ya_corrio») y no salía ningún policial. Una corrida que llega más de esto antes
# del primer turno termina sin tocar nada (NAC_PRUEBA_ANTICIPO_MIN).
ANTICIPO_MIN_DEFAULT = 90

FUENTES_POLICIALES = (
    ("policiales", "TN", "rss", PO.TN.format("policiales"), {}),
    ("policiales", "Infobae", "rss", PO.INFOBAE("sociedad/policiales"), {}),
    ("policiales", "Clarín", "rss", PO.CLARIN.format("policiales"), {}),
    ("policiales", "La Nación", "rss", PO.LANACION("seguridad"), {}),
    # 16/12/2026 (el editor: «agregá medios como A24 y Crónica, de sus webs, para los reels de prueba de policiales»).
    # Crónica no tiene RSS: se lee su sección. Sus videos propios salen de su reproductor (portales.elegir_cronica).
    ("policiales", "A24", "rss", PO.A24.format("policiales"), {}),
    ("policiales", "Crónica", "lista", "https://www.cronica.com.ar/policiales/",
     {"links": r'href="((?:https://www\.cronica\.com\.ar)?/policiales/[a-z0-9-]{12,}/?)"', "max": 20}),
)
# A24 aloja sus videos en Dailymotion, que en su robots.txt no permite que un programa pida la dirección del video
# (/player/metadata/video/): no se bajan. La nota de A24 cuenta como un portal más que habla del hecho (sube el puntaje)
# y el video se busca en los otros. Lo que cuenta SOLO A24 no entra: no habría video y gastaría uno de los intentos.
SIN_VIDEO = {"A24"}
# Los de Crónica vienen sin logo ni placa, pero a veces en baja definición (270p a 720p, como los subió): a igual
# noticia va antes el de otro medio.
# A igual noticia, de qué portal se toma la nota. Hasta el 10/12/2026, el que más seguido traía su propio video
# (TN > Infobae > Clarín > La Nación). Desde el 10/12, el que mejor RINDIÓ (ver MEDIO_RINDE): si la nota elegida no
# trae video, `_tiene_video` y `pasada.armar` lo buscan igual en las otras del mismo hecho.
ORDEN_VIDEO = {"Clarín": 4, "La Nación": 3, "TN": 2, "Infobae": 1, "Crónica": 0, "A24": -1}
# 10/12/2026 (el editor: «hacé un análisis de los mejores reels de prueba que sumaron más seguidores y priorizá ese
# tipo de videos y los medios que mejores resultados dieron»). Meta no da los seguidores por reel; se estimaron con
# los seguidores nuevos de cada día contra las vistas de los reels de prueba de ese día (15/11 al 9/12, 190 reels):
# unos 55 por día de base y ~0,5 más por cada 1.000 vistas. Los seguidores los traen los reels que explotan: el de
# «los príncipes del corte» (Clarín, 2,5 millones de vistas) sumó ~1.800 en dos días; «doce falsos operarios» (La
# Nación, 172.000) ~130. Por medio, la mediana y cuántos pasaron las 10.000 vistas:
#   Clarín 1.791 (5 de 24, 21 %) · La Nación 1.358 (3 de 35, 9 %) · TN 1.319 (3 de 33, 9 %) · Infobae 1.316 (4 de 98, 4 %)
# Infobae era la mitad de lo publicado y el que menos pegó: ahora va último. El empujón es chico a propósito: un hecho
# de la zona sigue yendo antes que uno de la provincia aunque venga de Clarín.
# Crónica y A24 (16/12/2026) arrancan sin empujón: no hay ningún reel medido; los va midiendo el aprendiz.
MEDIO_RINDE = {"Clarín": 6, "La Nación": 4, "TN": 2, "Infobae": 0}


def _zona_cerca():
    # 10/12/2026: solo las ciudades elegidas (reels/geografia.partidos_permitidos), sin San Andrés de Giles.
    from reels import geografia as GEO
    from scraper.localidades import NOMBRES
    permitidos = GEO.partidos_permitidos()
    return F.rx(sorted(k for k, v in NOMBRES.items() if not permitidos or GEO._plano(v) in permitidos))


PROVINCIA = F.rx(["provincia de buenos aires", "bonaerense", "bonaerenses", "conurbano", "gran buenos aires",
                  "la plata", "mar del plata", "bahia blanca", "quilmes", "lomas de zamora", "la matanza",
                  "moreno", "merlo", "moron", "tigre", "pilar", "san isidro", "lanus", "avellaneda",
                  "florencio varela", "berazategui", "almirante brown", "esteban echeverria", "ezeiza",
                  "jose c. paz", "malvinas argentinas", "san martin", "tres de febrero", "hurlingham",
                  "ituzaingo", "escobar", "zarate", "campana", "olavarria", "tandil", "azul", "pergamino",
                  "san nicolas", "necochea", "san miguel", "vicente lopez", "san fernando", "berisso",
                  "ensenada", "general rodriguez", "marcos paz", "canuelas", "lobos", "navarro", "rosario"])


def _entero(nombre: str, defecto: int) -> int:
    try:
        return max(0, int((os.environ.get(nombre) or "").strip() or defecto))
    except ValueError:
        return defecto


def cuantos() -> int:
    return _entero("NAC_PRUEBA_CUANTOS", CUANTOS_DEFAULT)


def _zona_de_prueba() -> bool:
    return (os.environ.get("POL_IG_PRUEBA") or "0").strip() == "1"


def total_dia() -> int:
    return _entero("NAC_PRUEBA_TOTAL", TOTAL_CON_ZONA if _zona_de_prueba() else TOTAL_DIA_DEFAULT)


# 24/11/2026 (el editor: «fijate cuáles fueron los 5 mejores reels de prueba y replicá reels similares para conseguir
# más seguidores»). Medido en 56 reels de prueba (15 al 23/11): policiales mediana 1.329 vistas, virales 382 y los
# internacionales unas 120 (Trump, Bukele, universidades de Perú). Los 5 mejores fueron policiales:
#   1. 170.925 vistas, 228 compartidos — «Detuvieron a doce falsos operarios que robaban cables subterráneos» (LN)
#   2.  17.420 — «Discutió en la calle, le disparó a un ciclista y pagará una millonaria indemnización» (Infobae)
#   3.  14.204, 102 compartidos — «Bragado: audios y un video permitieron hallar el cuerpo mutilado de un joven» (Clarín)
#   4.   2.910, el que más se miró entero (29 s) — «Llamaron al 911 para exigir la liberación del hijo de un narco»
#   5.   2.644 — «Detuvieron a adolescentes por un robo piraña en una heladería de Quilmes» (TN)
# Lo que comparten: el hecho filmado (cámara de seguridad, el momento), una modalidad llamativa (falsos operarios,
# robo piraña), acción (disparo, ataque) o la zona (Bragado). Lo que no anduvo: la causa judicial (alegatos,
# condenas, peritajes), averías (fugas de gas) y lo internacional. Por eso: los virales pasan de 5 a 3 por día y sin
# internacionales, los policiales completan el total (hasta 8), y su puntaje suma esos ganchos y resta lo procesal.
VIRALES_DEFAULT = 0
# 25/11/2026 (informe de métricas del 16 al 22/11): los virales de prueba fueron lo peor de la cuenta, unas 117 vistas y
# 0 me gusta (rendimiento 0,03); los 5 peores de la semana fueron todos de esa corrida. El editor: «apagá los virales y
# poné una corrida de reels de prueba a las 16 h, sin internacionales, con lo que sabés que funciona, más tirando a
# policiales». Los virales quedan en 0 (NAC_PRUEBA_VIRALES_CUANTOS los vuelve) y sale la corrida «tarde»: policiales
# nacionales con video y los mismos ganchos, 3 turnos (16:00, 16:25, 16:50). Las 20:00 completan hasta 8: 11 por día.
TARDE_DEFAULT = 3
# 10/12/2026 (informe del 30/11 al 6/12: a las 16 la mediana fue 1.842 vistas y ninguno quedó en cero; de 20 a 22,
# 1.300 y 7 casi en cero). El editor: «aumentá reels de prueba nacionales en mejores horarios o probá mitad y
# mitad»: con los policiales de la zona de vuelta en el feed, los 11 del día son nacionales, 6 a la tarde (16:00 a
# 18:05, cada 25 min) y 5 a las 20.
TARDE_MITAD = 6


def cuantos_de(grupo: str, mem: dict, dia: str) -> int:
    """Cuántos le tocan hoy al grupo: los policiales completan el total del día con lo que no encontraron los virales."""
    if grupo == "virales":
        return _entero("NAC_PRUEBA_VIRALES_CUANTOS", VIRALES_DEFAULT)
    if grupo == "tarde":
        return _entero("NAC_PRUEBA_TARDE_CUANTOS", TARDE_DEFAULT if _zona_de_prueba() else TARDE_MITAD)
    base = cuantos()
    if grupo == "policiales" and _zona_de_prueba():
        base = _entero("NAC_PRUEBA_POLICIALES_CUANTOS", POLICIALES_CON_ZONA)
    if grupo != "policiales" or not total_dia():
        return base
    otros = hechos_hoy(mem, "virales", dia) + hechos_hoy(mem, "tarde", dia)
    return max(base, min(base + EXTRA_MAX, total_dia() - otros))


def anticipo_min() -> int:
    return _entero("NAC_PRUEBA_ANTICIPO_MIN", ANTICIPO_MIN_DEFAULT)


def paso_min() -> int:
    return max(PASO_MIN_TARDE, _entero("NAC_PRUEBA_PASO_MIN", PASO_MIN_DEFAULT))


def _a_las(dia, hhmm: str) -> datetime:
    return datetime.combine(dia, datetime.strptime(hhmm, "%H:%M").time(), TZ_AR)


def franja(grupo: str, dia, total: int | None = None) -> tuple:
    """(primer turno, fin de la franja) de ese día. La franja se estira si al grupo le tocan más de los de fábrica."""
    var, fabrica, fin = GRUPOS[grupo]
    hhmm = (os.environ.get(var) or "").strip() or fabrica
    try:
        primero = _a_las(dia, hhmm)
    except ValueError:
        primero = _a_las(dia, fabrica)
    fin_t = max(_a_las(dia, fin), primero + timedelta(minutes=paso_min() * ((total or cuantos()) - 1) + 5))
    # 11/12/2026: con el aprendiz eligiendo las horas, la franja llega hasta el fin de su ventana (aprendiz/decidir.py).
    if APR.horas_activas() and APR.modelo("ig") and grupo in APR.VENTANAS_IG:
        fin_t = max(fin_t, _a_las(dia, APR.VENTANAS_IG[grupo][1]))
    return primero, fin_t


def turnos(grupo: str, ahora: datetime, n: int, total: int | None = None) -> list:
    """Los `n` turnos que todavía entran en la franja: cada `paso_min()` desde el primero; los que ya pasaron
    se corren a partir de ahora, con PASO_MIN_TARDE entre uno y otro."""
    # 11/12/2026: si el aprendiz ya sabe, él elige las horas dentro de la ventana de la corrida (muestreo de
    # Thompson: casi siempre las que mejor rinden, a veces una poco probada). APRENDIZ_HORAS=0 vuelve a lo de abajo.
    aprendidas = APR.horas_ig(grupo, ahora, n, paso_min())
    if aprendidas:
        return aprendidas
    primero, fin = franja(grupo, ahora.date(), total)
    salida, previo = [], None
    for k in range(n):
        t = primero + timedelta(minutes=paso_min() * k)
        if t < ahora:
            t = ahora
        if previo and t < previo + timedelta(minutes=PASO_MIN_TARDE):
            t = previo + timedelta(minutes=PASO_MIN_TARDE)
        if t > fin:
            break
        salida.append(t)
        previo = t
    return salida


# =============================================================================
# Las candidatas
# =============================================================================

def candidatas_virales(ahora: datetime, notas=None) -> tuple:
    """([candidatas, de más a menos impacto], avisos): los virales y, detrás, Mundo sin violencia."""
    avisos = []
    if notas is None:
        notas, fallas, _ = CAT.bajar()
        avisos += [f"portal {f}" for f in fallas]
    por_cat = CAT.candidatas(notas, ahora.timestamp())
    virales = [dict(c, categoria="virales") for c in por_cat.get("virales") or []]
    # 24/11/2026: lo internacional rindió unas 120 vistas por reel; queda afuera (NAC_PRUEBA_MUNDO=1 lo vuelve).
    if (os.environ.get("NAC_PRUEBA_MUNDO") or "0").strip() != "1":
        return virales, avisos
    mundo = [dict(c, categoria="internacionales") for c in por_cat.get("internacionales") or []
             if not AG.es_mundo(c)]
    return virales + mundo, avisos


def puntaje_policial(nota: dict, cobertura: int, ahora_ts: float) -> tuple:
    """(puntos, razones) de un policial: cuántos portales lo cuentan, si es de la zona o de la provincia y qué
    tan nuevo es."""
    texto = F.norm(f"{nota.get('titulo') or ''} {nota.get('resumen') or ''} {(nota.get('cuerpo') or '')[:800]}")
    puntos, razones = 10 * cobertura, [f"{cobertura} portal(es)"]
    if _zona_cerca().search(texto):
        puntos += 30
        razones.append("de la zona")
    elif PROVINCIA.search(texto):
        puntos += 15
        razones.append("de la provincia")
    horas = max(0.0, (ahora_ts - (nota.get("fecha") or 0)) / 3600)
    puntos += max(0, 10 - round(horas))
    # 24/11/2026: los ganchos de los reels de prueba que más rindieron (ver cuantos_de) y lo que no anduvo.
    # 11/12/2026: las reglas a mano pesan menos a medida que el aprendiz mide más reels (aprendiz.decidir.peso_reglas).
    peso = APR.peso_reglas()
    if (os.environ.get("NAC_PRUEBA_GANCHOS") or "1").strip() != "0":
        for rx, valor, razon in GANCHOS:
            if rx.search(texto):
                puntos += valor * peso
                razones.append(razon)
        # 10/12/2026: el medio del video, según lo que rindió (MEDIO_RINDE). NAC_PRUEBA_GANCHOS=0 también lo apaga.
        medio = PO.fuente_de(nota)
        if MEDIO_RINDE.get(medio):
            puntos += MEDIO_RINDE[medio] * peso
            razones.append(f"{medio} (de los medios que mejor rinden)")
    # 11/12/2026: lo que aprendió de los reels ya publicados (medio, tema, ámbito, ciudad), sorteado para explorar.
    extra, por_que = APR.bonus(nota, PO.fuente_de(nota), datetime.fromtimestamp(ahora_ts, TZ_AR).date().isoformat(), "")
    puntos += extra
    razones += por_que
    return round(puntos), razones


GANCHOS = (
    # 10/12/2026 (ver MEDIO_RINDE): por tema, los narcos y la droga tuvieron la mediana más alta, 3.710 vistas (el
    # doble que el resto) y 5 de 16 pasaron las 10.000; «cayó la banda / desarticulan / operativo», 7 de 45, entre
    # ellos los dos que más seguidores trajeron (los príncipes del corte, los falsos operarios).
    (F.rx(["narco", "narcos", "narcotrafico", "narcotraficante", "cocaina", "marihuana", "droga", "drogas",
           "kilos de", "cartel", "bunker", "cocina de droga"]), 20, "narcos o droga (lo que más rinde)"),
    (F.rx(["cayo la banda", "cayo una banda", "cayeron", "desarticularon", "desarticulan", "desbarataron",
           "desbaratan", "banda de", "red de", "megaoperativo", "allanamientos"]), 12, "cayó una banda"),
    (F.rx(["camara de seguridad", "camaras de seguridad", "quedo filmado", "quedo registrado", "quedo grabado",
           "fue filmado", "lo filmaron", "filmaron", "el video muestra", "se ve en el video", "las imagenes muestran",
           "el momento exacto", "el momento en que", "en vivo", "video viral"]), 20, "el hecho filmado"),
    (F.rx(["falsos", "falso operario", "se hacian pasar", "se hacia pasar", "haciendose pasar", "disfrazad",
           "pirana", "modalidad", "se disfrazaban", "disfrazados", "disfrazado", "insolito", "increible", "en segundos", "a plena luz del dia", "mecheras",
           "motochorros", "entradera", "salidera"]), 15, "modalidad llamativa"),
    (F.rx(["disparo", "disparos", "balazo", "balazos", "baleo", "le disparo", "ataco", "atacaron", "a golpes",
           "apunalo", "mutilado", "cuerpo", "persecucion", "secuestro"]), 10, "acción"),
    (F.rx(["alegatos", "juicio", "condenado", "condena", "condenaron", "peritajes", "peritaje", "causa penal",
           "nuevas revelaciones", "giro en", "imputado", "indagatoria", "procesado", "elevan a juicio", "debate oral"]),
     -20, "trámite judicial (rinde poco)"),
    (F.rx(["fuga de gas", "fugas de gas", "evacuan", "perimetro restringido"]), -15, "avería (rinde poco)"),
)


def candidatas_policiales(ahora: datetime, notas=None, horas: int = HORAS_POLICIALES) -> tuple:
    """([candidatas, de más a menos puntos], avisos): una por hecho (el mismo hecho en TN y en Infobae es UNA,
    y más fuerte), tomada del portal que más seguido trae video."""
    avisos = []
    if notas is None:
        notas, fallas, _ = PO.bajar(FUENTES_POLICIALES)
        avisos += [f"policiales {f}" for f in fallas]
    ts = ahora.timestamp()
    recientes = [n for n in notas if n.get("titulo") and ts - (n.get("fecha") or 0) <= horas * 3600]
    salida = []
    for grupo in F.agrupar(recientes):
        if all(PO.fuente_de(x) in SIN_VIDEO for x in grupo):
            continue
        mejor = max(grupo, key=lambda x: (ORDEN_VIDEO.get(PO.fuente_de(x), 0), bool(x.get("imagen")),
                                          len(x.get("cuerpo") or ""), x.get("fecha") or 0))
        puntos, razones = puntaje_policial(mejor, len(grupo), ts)
        otras = [x for x in grupo if x is not mejor]
        salida.append(dict(mejor, categoria="policiales", puntos=puntos, impacto=puntos, impacto_razones=razones,
                           cobertura=len(grupo), fuentes=list(dict.fromkeys(PO.fuente_de(x) for x in grupo)),
                           tema=sorted(F.palabras_tema(mejor)), otras=[x["titulo"] for x in otras][:4],
                           otras_urls=[x["url"] for x in otras][:4]))
    salida.sort(key=lambda c: (-c["puntos"], -(c.get("fecha") or 0)))
    return salida, avisos


# =============================================================================
# La corrida
# =============================================================================

def _tiene_video(c: dict, leer) -> bool:
    for u in [c["url"]] + list(c.get("otras_urls") or [])[:2]:
        try:
            if (leer(u) or {}).get("video"):
                return True
        except Exception:                            # noqa: BLE001 — una página que no anda no frena
            continue
    return False


def grupo_de(pieza: dict) -> str:
    """El grupo de una pieza de la memoria: los de la tarde y los extra de la noche se anotan como «policiales» con
    su franja."""
    return pieza["prueba_franja"] if pieza.get("prueba_franja") in ("tarde", "noche") else (pieza.get("prueba") or "")


def hechos_hoy(mem: dict, grupo: str, dia: str) -> int:
    return sum(1 for p in mem["piezas"].values()
               if grupo_de(p) == grupo and p.get("dia") == dia
               and (p.get("ig_prueba") or {}).get("estado") in ("ok", "sin_confirmar", "simulado"))


# =============================================================================
# YouTube y Facebook a la NOCHE (10/12/2026)
# =============================================================================
# El editor: «priorizá la carga de Shorts de policiales de TN virales para sumar seguidores en mi YouTube; si hace
# falta aumentá la cantidad y ponelo en el mejor horario, calculo que a la noche» y «alguna idea para sumar
# seguidores en Facebook: quizás más reels virales policiales en el mejor horario, también nocturno».
# Lo medido ese día:
# - YouTube (Radio del Centro, 371 Shorts del 12/11 al 10/12): lo publicado de 22 a 00 tuvo medianas de 256 a 508
#   vistas; de 13 a 17, de 4 a 21. El canal de referencia que pidió mirar el editor (8.470 suscriptores, solo se
#   leyeron sus números públicos): sus Shorts que explotan son momentos filmados, cortos (12 a 30 s), con un título que
#   cuenta la escena; los de policiales, ladrones filmados o atrapados por los vecinos.
# - Facebook (@diarioyradio, 490 reels en 30 días): de 21 a 23 h las medianas más altas (543, 408, 737); el día que más
#   seguidores sumó la página (146, el 30/11) vino detrás del reel nacional de «los príncipes del corte» (258.000
#   vistas, publicado a las 22).
# Por eso: (1) cada reel de prueba sale también como SHORT, programado para la noche (desde las 21, cada 20 min);
# (2) los de las 20 a 22 vuelven a la página de Facebook; (3) la corrida de las 20 suma NOCHE_EXTRA policiales
# virales más (TN primero, el hecho filmado) solo para YouTube y Facebook, que no tienen el tope de 11 de Instagram.
NOCHE_EXTRA_DEFAULT = 3
NOCHE_PASO_MIN = 15           # entre los extra de la noche
NOCHE_FIN = "22:58"           # los policiales de la zona arrancan en Facebook a las 23
YT_NOCHE_DESDE = "21:00"
YT_NOCHE_PASO_MIN = 20


def prueba_a_youtube() -> bool:
    """NAC_PRUEBA_YT=0 apaga los Shorts de los reels de prueba."""
    return (os.environ.get("NAC_PRUEBA_YT") or "1").strip() != "0"


def noche_extra() -> int:
    return _entero("NAC_PRUEBA_NOCHE_EXTRA", NOCHE_EXTRA_DEFAULT)


def shorts_de_prueba_hoy(mem: dict, dia: str) -> int:
    """Shorts de reels de prueba ya subidos (o programados) hoy: dan el lugar en la fila de la noche."""
    return sum(1 for p in mem["piezas"].values()
               if p.get("prueba") and p.get("dia") == dia and PA._ok(p.get("youtube")))


def hora_short(ahora: datetime, orden: int) -> datetime | None:
    """A qué hora sale el Short número `orden` (desde 0) del día: desde YT_NOCHE_DESDE, cada YT_NOCHE_PASO_MIN.
    None = ya es de noche, sale en el momento."""
    paso = _entero("NAC_PRUEBA_YT_PASO", YT_NOCHE_PASO_MIN)
    # 11/12/2026: si el aprendiz ya sabe, las horas de los Shorts del día salen de lo que mejor rindió en YouTube
    # (el mismo sorteo para todas las corridas del día, así el Short número k siempre tiene la misma hora).
    aprendidas = APR.horas_yt(ahora.date(), 12, paso)
    if aprendidas:
        t = (aprendidas[orden] if orden < len(aprendidas)
             else aprendidas[-1] + timedelta(minutes=paso * (orden - len(aprendidas) + 1)))
        return t if t > ahora + timedelta(minutes=15) else None
    hhmm = (os.environ.get("NAC_PRUEBA_YT_DESDE") or "").strip() or YT_NOCHE_DESDE
    try:
        base = _a_las(ahora.date(), hhmm)
    except ValueError:
        base = _a_las(ahora.date(), YT_NOCHE_DESDE)
    t = base + timedelta(minutes=paso * orden)
    return t if t > ahora + timedelta(minutes=15) else None


# Palabras que no sirven de etiqueta de lugar (la volanta a veces es el tema: «Robo insólito»).
_NO_LUGAR = F.rx(["robo", "insolito", "conmocion", "tragedia", "horror", "policiales", "video", "viral", "polemica",
                  "drama", "escandalo", "crimen", "inseguridad", "urgente", "impactante", "increible"])


def meta_short(pieza: dict, publicar_en: datetime | None = None) -> dict:
    """Título, descripción y etiquetas del Short pensados para el buscador de YouTube. El título es el titular (ya
    cuenta la escena, como los que explotan); la descripción arranca con la bajada (las palabras que se buscan),
    sigue con el texto, invita a suscribirse y cierra con pocos hashtags (más de 15 hacen que YouTube los ignore
    todos). Con `publicar_en`, el Short queda programado (privado hasta esa hora, como pide la API)."""
    g = pieza["guion"]
    titulo = " ".join(PUB._sin_angulos(g["titular"]).split()).rstrip(" .")
    if len(titulo) > 100:
        titulo = titulo[:99].rstrip() + "…"
    volanta = " ".join((g.get("volanta") or "").split())
    lugar = volanta if volanta and len(volanta) <= 30 and not _NO_LUGAR.search(F.norm(volanta)) else ""
    frases = [f for f in (g.get("descripcion") or "").split("\n") if f.strip()]
    partes = [g.get("bajada") or ""]
    partes += [f for f in frases if F.norm(f) != F.norm(g.get("bajada") or "")][:3]
    partes.append("🔔 Suscribite y activá la campanita para ver los videos policiales del día.")
    partes.append(f"📲 Más noticias en {PA.WEB.SITIO}")
    tags_hash = ["#Shorts", "#Policiales", "#NoticiasPoliciales"]
    if lugar:
        tags_hash.append("#" + re.sub(r"[^\w]", "", F.norm(lugar).title()))
    tags_hash += [h for h in (g.get("hashtags") or []) if h.lower() not in {x.lower() for x in tags_hash}][:3]
    tags_hash.append("#Argentina")
    partes.append(" ".join(dict.fromkeys(tags_hash)))
    desc = PUB._sin_angulos("\n\n".join(p.strip() for p in partes if p and p.strip()))[:4900]
    etiquetas = []
    for t in ([lugar] + [h.lstrip("#") for h in g.get("hashtags") or []]
              + ["policiales", "noticias policiales", "inseguridad", "video viral", "noticias de hoy",
                 "último momento", "Argentina"]):
        if t and t.lower() not in {e.lower() for e in etiquetas} and sum(len(e) + 1 for e in etiquetas) + len(t) < 450:
            etiquetas.append(t)
    status = {"privacyStatus": "public", "selfDeclaredMadeForKids": False, "embeddable": True,
              "containsSyntheticMedia": False}
    if publicar_en:
        status.update(privacyStatus="private",
                      publishAt=publicar_en.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z"))
    return {"snippet": {"title": titulo, "description": desc, "tags": etiquetas, "categoryId": PUB.YT_CATEGORIA,
                        "defaultLanguage": "es", "defaultAudioLanguage": "es"},
            "status": status}


def publicar_short(pieza: dict, ahora: datetime, orden: int, subir=None, ya: bool = False) -> dict:
    """El reel como Short de YouTube, programado para la noche (`ya`: en el momento). Respeta el tope del día."""
    largo = PUB.largo_para_short(pieza)
    if largo:
        return {"estado": "omitida", "detalle": largo}
    cuando = None if ya else hora_short(ahora, orden)
    meta = meta_short(pieza, cuando)
    res = PA._resultado(subir or PUB.publicar_youtube, pieza, Path(pieza["video"]["archivo"]), meta)
    res["titulo"] = meta["snippet"]["title"]
    res["sale"] = cuando.strftime("%H:%M") if cuando else "ya"
    return res


def publicar_prueba(pieza: dict, caption: str, grupo: str = "", orden_short: int | None = None,
                    ahora: datetime | None = None) -> dict:
    """Sube el video (y la portada) al Release y lo publica como reel de prueba. Además: el Short (programado para
    la noche) y, si corresponde al grupo, el reel en Facebook."""
    marca = hashlib.sha1(pieza["url_original"].encode()).hexdigest()[:10]
    video = pieza.get("video") or {}
    mp4_ig, caption_ig, credito = para_instagram(pieza, caption)
    subida = PA._resultado(PA.dejar_reel_prueba, mp4_ig, caption_ig, marca, video.get("portada") or "")
    if subida.get("estado") != "ok":
        return subida
    res = PA._resultado(PA.publicar_reel_prueba_url, subida["video_url"], caption_ig, subida.get("portada_url") or "")
    salida = dict(subida, **res, credito=credito)
    if prueba_a_facebook(grupo):
        salida["facebook"] = publicar_facebook(pieza, caption)
    if orden_short is not None and prueba_a_youtube():
        salida["youtube"] = publicar_short(pieza, ahora or PA._ahora(), orden_short)
    return salida


def prueba_a_facebook(grupo: str = "") -> bool:
    """17/11/2026 (pedido del editor: «los reels de prueba de Instagram, ¿se pueden compartir al mismo tiempo en
    Facebook?»): cada reel de prueba sale también en la página de Facebook. Ahí es un reel NORMAL (Facebook no
    tiene reels de prueba por la API): lo ven los seguidores de la página. NAC_PRUEBA_FB=0 lo apaga (el 25/11 quedó
    en 0 como variable del repo, para dejarle lugar a las notas de la mañana en reel).
    10/12/2026: los de la NOCHE (las 20 a 22 y los extra) van a Facebook con su propia llave, NAC_PRUEBA_FB_NOCHE
    (prendida de fábrica): la página suma más seguidores con reels policiales de noche, y desde ese día las notas de
    la mañana en Facebook volvieron a ser foto, así que hay lugar en el tope de 30 reels."""
    if grupo in ("policiales", "noche"):
        return (os.environ.get("NAC_PRUEBA_FB_NOCHE") or "1").strip() != "0"
    return (os.environ.get("NAC_PRUEBA_FB") or "1").strip() != "0"


def fb_como_foto() -> bool:
    """16/12/2026 (pedido del editor): en Facebook el policial de prueba sale como FOTO, con la misma portada con
    título que lleva el reel en Instagram y el texto debajo. En la página las fotos policiales tienen una mediana de
    1.360 vistas y estos reels, unas 400. NAC_PRUEBA_FB_FOTO=0 vuelve al reel."""
    return (os.environ.get("NAC_PRUEBA_FB_FOTO") or "1").strip() != "0"


def caption_prueba(pieza: dict) -> str:
    """El texto de Instagram de siempre con la fuente de la nota y del video (21/12/2026, reels/fuente.py): el
    reel de prueba va siempre con el video de la nota."""
    medio = PO.fuente_de(pieza.get("nota") or {})
    linea = FUENTE.linea(medio, "video", pieza.get("video_medio") or "")
    return FUENTE.poner(PA.caption_instagram(pieza["guion"]), linea)[:PUB.MAX_CAPTION_IG]


def para_instagram(pieza: dict, caption: str, poner_fn=None) -> tuple[Path, str, str]:
    """(video, texto, dónde va el crédito) del reel de prueba. 30/12/2026: el medio se nombra en el VIDEO y no en el
    texto (reels/credito_video.py). Si no se pudo estampar, el crédito vuelve al texto: siempre se nombra."""
    mp4 = Path(pieza["video"]["archivo"])
    if not CREDITO.activo() or not FUENTE.activa():
        return mp4, caption, "texto" if FUENTE.MARCA in caption else ""
    leyenda = CREDITO.texto(PO.fuente_de(pieza.get("nota") or {}), pieza.get("video_medio") or "")
    copia = (poner_fn or CREDITO.poner)(mp4, leyenda, mp4.with_name(mp4.stem + "_ig.mp4")) if leyenda else None
    if not copia:
        return mp4, caption, "texto" if FUENTE.MARCA in caption else ""
    return Path(copia), PA.caption_instagram(pieza["guion"])[:PUB.MAX_CAPTION_IG], "video"


def publicar_facebook(pieza: dict, caption: str, lugar=None, publicar_fn=None, foto_fn=None) -> dict:
    """El hecho en la página de Facebook, con el texto de Instagram: la foto con la portada del reel o, sin portada,
    el mismo reel. Solo el reel respeta el tope de reels de la página en 24 h (el mismo que usa el publicador).
    Una falla de Facebook no toca lo de Instagram."""
    video = Path((pieza.get("video") or {}).get("archivo") or "")
    pieza_foto = dict(pieza, descripcion_tiktok=caption, formato="reel")
    if fb_como_foto() and PUB.foto_para_facebook(pieza_foto, video):
        return PA._resultado(foto_fn or PUB.publicar_foto_facebook, pieza_foto, video, "")
    lugar = (lugar or PUB._lugar_en_facebook)()
    if lugar and lugar[0] >= lugar[1]:
        return {"estado": "cupo", "detalle": f"la página ya tiene {lugar[0]} reels en 24 h (tope {lugar[1]})"}
    mp4 = Path((pieza.get("video") or {}).get("archivo") or "")
    if not mp4.is_file():
        return {"estado": "fallo", "error": "no está el video"}
    pieza_fb = dict(pieza, descripcion_tiktok=caption, formato="reel")
    return PA._resultado(publicar_fn or PUB.publicar_facebook, pieza_fb, mp4, "")


def publicar_noche(pieza: dict, caption: str, ahora: datetime, orden_short: int | None) -> dict:
    """Un extra de la noche: Short (sale en el momento o programado) + reel en Facebook. Sin Instagram."""
    res = {}
    if prueba_a_youtube():
        res["youtube"] = (publicar_short(pieza, ahora, orden_short) if orden_short is not None else
                          {"estado": "cupo", "detalle": f"ya van {PUB.tope_youtube()} Shorts hoy"})
    if prueba_a_facebook("noche"):
        res["facebook"] = publicar_facebook(pieza, caption)
    return res


def orden_noche(cola: list) -> list:
    """Los extra de la noche: TN primero (sus videos son cortos, verticales y del momento, como los Shorts que
    explotan), después el hecho filmado, después los puntos."""
    return sorted(cola, key=lambda c: ("TN" not in (c.get("fuentes") or [PO.fuente_de(c)]),
                                       "el hecho filmado" not in (c.get("impacto_razones") or []),
                                       -(c.get("puntos") or 0)))


def _siguiente(cola: list, contadas: list, leer, carpeta, redactar, mem, publicar, ahora, informe, cuenta,
               intentos_max: int = INTENTOS_MAX) -> tuple:
    """(pieza armada, candidata) de la próxima nota de la cola que trae su video y pasa los controles, o (None, None)."""
    while cola and cuenta[0] < intentos_max:
        c = cola.pop(0)
        cuenta[0] += 1
        if F.ya_contado(c, contadas):
            continue
        if not _tiene_video(c, leer):
            informe["descartadas"].append({"titulo": c["titulo"], "motivo": "sin video propio"})
            continue
        try:
            p = PA.armar(c, carpeta, redactar, leer)
        except Exception as e:                       # noqa: BLE001 — la IA o el video: se sigue con otra
            if PA.bloqueada_por_ia(e):
                PA._descartar_bloqueada(c, mem, publicar, ahora, informe, e)
            else:
                informe["fallas"].append(f"no se pudo armar «{c['titulo'][:60]}»: {type(e).__name__}: {e}"[:300])
            continue
        motivo = ("" if p["guion"].get("apta") and p.get("formato") == "reel" and p.get("video_original")
                  else (p["guion"].get("motivo") or (p.get("video_control") or {}).get("motivo")
                        or "sin el video de la nota"))
        if motivo:
            informe["descartadas"].append({"titulo": c["titulo"], "motivo": motivo})
            if publicar:
                mem["descartadas"][c["url"]] = {"motivo": motivo, "cuando": ahora.isoformat(timespec="seconds")}
            continue
        return p, c
    return None, None


def corrida(grupo: str, publicar: bool, notas=None, leer_pagina=None, redactar=None, ahora_fn=None,
            dormir=None, publicar_fn=None, guardia=None, noche_fn=None) -> dict:
    ahora_fn = ahora_fn or PA._ahora
    dormir = dormir or PA._dormir
    ahora = ahora_fn()
    dia = ahora.date().isoformat()
    informe = {"modo": f"prueba_{grupo}", "cuando": ahora.isoformat(timespec="seconds"), "publicar": publicar,
               "piezas": [], "descartadas": [], "fallas": [], "avisos": []}
    mem = PA.cargar()
    def orden_short():
        """El lugar del próximo Short en la fila de la noche, o None si ya se llegó al tope de Shorts del día."""
        return shorts_de_prueba_hoy(mem, dia) if PA._shorts_hoy(mem, dia) < PUB.tope_youtube() else None

    if publicar_fn is None:
        def publicar_fn(p, cap):
            return publicar_prueba(p, cap, grupo, orden_short(), ahora_fn())
    noche_fn = noche_fn or (lambda p, cap: publicar_noche(p, cap, ahora_fn(), orden_short()))
    total = cuantos_de(grupo, mem, dia)
    faltan = total - hechos_hoy(mem, grupo, dia)
    plan = turnos(grupo, ahora, max(0, faltan), total)
    informe["turnos"] = [t.strftime("%H:%M") for t in plan]
    extra = (max(0, noche_extra() - hechos_noche(mem, dia)) if grupo == "policiales" else 0)
    if not plan and not extra:
        informe["estado"] = "nada" if faltan <= 0 else "fuera_de_hora"
        return informe
    # 11/12/2026: con horas aprendidas el primer turno puede ser tarde en la ventana; el chequeo de «llegó muy temprano»
    # mira el comienzo de la franja (si no, la corrida de las 15:35 con el primero a las 18:30 se iba sin hacer nada).
    primero = min(plan[0], franja(grupo, ahora.date(), total)[0]) if plan else franja(grupo, ahora.date(), total)[0]
    if primero - ahora > timedelta(minutes=anticipo_min()):
        informe["estado"] = "temprano"
        informe["avisos"].append(f"llegó {(primero - ahora).total_seconds() / 3600:.1f} h antes del primer turno "
                                 f"({primero:%H:%M}): no se hace nada")
        return informe
    # Una sola corrida por día y grupo: la de cron-job.org o la de respaldo de GitHub, la primera que llega.
    if guardia is None and publicar and os.environ.get("GITHUB_ACTIONS") == "true":
        from reels import turnos as TURNOS
        guardia = TURNOS.Fila(f"prueba-{grupo}-{ahora:%Y%m%d}")
    if guardia is not None and not guardia.tomar(0, "nacionales", f"prueba_{grupo}"):
        informe["estado"] = "ya_corrio"
        return informe

    cands, avisos = (candidatas_virales if grupo == "virales" else candidatas_policiales)(ahora, notas)
    informe["avisos"] += avisos
    informe["candidatas"] = len(cands)
    cola = PA.elegir(cands, mem, len(cands), ahora)
    print(f"Reels de prueba de {grupo}: {len(cands)} candidatas, {len(cola)} nuevas; turnos "
          f"{', '.join(informe['turnos'])}" + (f" y {extra} extra de la noche" if extra else ""), flush=True)
    paginas = {}

    def leer(url):
        if url not in paginas:
            paginas[url] = dict((leer_pagina or CAT.leer_pagina)(url) or {})
        return paginas[url]

    carpeta = PA.SALIDA / f"prueba_{grupo}_{ahora:%Y-%m-%d_%H%M}"
    contadas, cuenta, ultimo = [], [0], None

    def anotar(pieza, c, registro, res):
        nonlocal ultimo
        informe["piezas"].append(registro)
        contadas.append({"titulo": pieza["guion"]["titular"], "tema": c.get("tema") or []})
        ultimo = ahora_fn()
        fb, yt = res.get("facebook") or {}, registro.get("youtube") or {}
        print(f"  [{registro.get('prueba_franja') or grupo}] {registro['titular'][:70]}: {res.get('estado') or ''} "
              f"{res.get('id') or res.get('error') or ''}"
              + (f" · Facebook: {fb.get('estado')} {fb.get('id') or fb.get('error') or fb.get('detalle') or ''}" if fb else "")
              + (f" · YouTube: {yt.get('estado')} {yt.get('id') or yt.get('error') or yt.get('detalle') or ''}"
                 f" (sale {yt.get('sale', '')})" if yt else ""), flush=True)
        if publicar:
            mem["piezas"][c["url"]] = registro
            PA.guardar(mem)

    for turno in plan:
        pieza, c = _siguiente(cola, contadas, leer, carpeta, redactar, mem, publicar, ahora, informe, cuenta)
        if pieza is None:
            informe["avisos"].append(f"no hubo más notas con video: salieron {len(informe['piezas'])}")
            break
        # Esperar el turno (y nunca dos reels con menos de PASO_MIN_TARDE entre sí).
        objetivo = max(turno, ultimo + timedelta(minutes=PASO_MIN_TARDE)) if ultimo else turno
        espera = (objetivo - ahora_fn()).total_seconds()
        if espera > 0 and (publicar or dormir is not PA._dormir):     # simulando, no se espera de verdad
            print(f"  esperando {espera / 60:.1f} min al turno de las {objetivo:%H:%M}…", flush=True)
            dormir(espera)
        if publicar and ahora_fn() > franja(grupo, ahora.date(), total)[1]:
            informe["avisos"].append("se terminó la franja")
            break
        caption = caption_prueba(pieza)
        if not publicar:
            res = {"estado": "simulado", "texto": caption}
            if prueba_a_youtube():
                res["youtube"] = {"estado": "simulado", "titulo": meta_short(pieza)["snippet"]["title"],
                                  "sale": (hora_short(ahora_fn(), shorts_de_prueba_hoy(mem, dia)
                                                      + len(informe["piezas"])) or ahora_fn()).strftime("%H:%M")}
        elif (lugar := PA._lugar_ig()) and lugar[0] <= 0:
            informe["avisos"].append(f"la cuenta ya usó {lugar[1]} de sus {lugar[2]} posteos de 24 h")
            break
        else:
            res = publicar_fn(pieza, caption)
        res = dict(res, formato="reel de prueba", para=objetivo.strftime("%H:%M"),
                   cuando=res.get("cuando") or ahora_fn().isoformat(timespec="seconds"))
        yt = res.pop("youtube", None)
        registro = PA._registro(pieza, {"ig_prueba": res}, dia, objetivo.strftime("%H:%M"))
        if yt:
            registro["youtube"] = yt
        registro["prueba"] = "policiales" if grupo == "tarde" else grupo
        if grupo == "tarde":
            registro["prueba_franja"] = "tarde"
        anotar(pieza, c, registro, res)
        if publicar and res.get("estado") == "fallo" and PUB._es_tope_de_prueba(res.get("error")):
            informe["avisos"].append("Instagram no acepta más reels de prueba por hoy (tope de la API)")
            break

    # Los EXTRA de la noche (solo la corrida de las 20): YouTube + Facebook, sin Instagram.
    if extra and (prueba_a_youtube() or prueba_a_facebook("noche")):
        cola = orden_noche(cola)
        fin = _a_las(ahora.date(), (os.environ.get("NAC_PRUEBA_NOCHE_FIN") or "").strip() or NOCHE_FIN)
        for k in range(extra):
            pieza, c = _siguiente(cola, contadas, leer, carpeta, redactar, mem, publicar, ahora, informe, cuenta)
            if pieza is None:
                informe["avisos"].append(f"extra de la noche: no hubo más notas con video ({k} de {extra})")
                break
            objetivo = (ultimo + timedelta(minutes=NOCHE_PASO_MIN)) if ultimo else ahora_fn()
            # 14/12/2026: con Instagram hasta las 22:45 los extra pueden no entrar antes de la zona de las 23 en
            # Facebook. Esos salen igual, solo como Short (el Short va programado: no hace falta esperar).
            solo_short = max(objetivo, ahora_fn()) > fin
            if solo_short and not prueba_a_youtube():
                informe["avisos"].append(f"extra de la noche: se pasó de las {fin:%H:%M}")
                break
            espera = (objetivo - ahora_fn()).total_seconds()
            if not solo_short and espera > 0 and (publicar or dormir is not PA._dormir):
                print(f"  esperando {espera / 60:.1f} min al extra de las {objetivo:%H:%M}…", flush=True)
                dormir(espera)
            if publicar and not solo_short and ahora_fn() > fin:
                solo_short = True
                if not prueba_a_youtube():
                    informe["avisos"].append(f"extra de la noche: se pasó de las {fin:%H:%M}")
                    break
            caption = caption_prueba(pieza)
            if publicar and solo_short:
                orden = orden_short()
                res = {"youtube": (publicar_short(pieza, ahora_fn(), orden) if orden is not None else
                                   {"estado": "cupo", "detalle": f"ya van {PUB.tope_youtube()} Shorts hoy"})}
            elif publicar:
                res = noche_fn(pieza, caption)
            else:
                res = {"youtube": {"estado": "simulado", "titulo": meta_short(pieza)["snippet"]["title"]}}
                if not solo_short:
                    res["facebook"] = {"estado": "simulado", "texto": caption}
            registro = PA._registro(pieza, {k2: v for k2, v in res.items() if v}, dia, objetivo.strftime("%H:%M"))
            registro.update(prueba="policiales", prueba_franja="noche")
            anotar(pieza, c, registro, res)
    if publicar:
        PA.guardar(mem)
    ok = sum(1 for p in informe["piezas"]
             if (p.get("ig_prueba") or {}).get("estado") in ("ok", "sin_confirmar", "simulado")
             or (p.get("prueba_franja") == "noche" and (PA._ok(p.get("youtube")) or PA._ok(p.get("facebook"))
                                                       or (p.get("youtube") or {}).get("estado") == "simulado")))
    informe["estado"] = "ok" if ok else "sin_piezas"
    return informe


def hechos_noche(mem: dict, dia: str) -> int:
    """Los extra de la noche que ya salieron hoy (a YouTube o a Facebook)."""
    return sum(1 for p in mem["piezas"].values()
               if p.get("prueba_franja") == "noche" and p.get("dia") == dia
               and (PA._ok(p.get("youtube")) or PA._ok(p.get("facebook"))))


def resumen(inf: dict) -> str:
    renglones = [f"## Reels de prueba — {inf['modo'].replace('prueba_', '')} ({inf['cuando'][:16]})", "",
                 f"- Estado: {inf.get('estado')}", f"- Turnos: {', '.join(inf.get('turnos') or []) or '—'}",
                 f"- Candidatas: {inf.get('candidatas', '—')}"]
    for p in inf["piezas"]:
        r = p.get("ig_prueba") or {}
        renglones.append(f"- {r.get('para')} · {p.get('titular')} · {r.get('estado')} {r.get('id') or r.get('error') or ''}")
    if inf["descartadas"]:
        renglones += ["", f"Descartadas: {len(inf['descartadas'])}"]
        renglones += [f"- {d['titulo'][:80]}: {d['motivo'][:100]}" for d in inf["descartadas"][:15]]
    for t in ("avisos", "fallas"):
        if inf.get(t):
            renglones += ["", t.capitalize() + ":"] + [f"- {x}" for x in inf[t]]
    return "\n".join(renglones)


def main():
    ap = argparse.ArgumentParser(description="Corrida propia de reels de prueba en Instagram")
    ap.add_argument("--grupo", choices=sorted(GRUPOS), required=True)
    ap.add_argument("--publicar", action="store_true")
    ap.add_argument("--parte", type=int, choices=(1, 2), default=1)
    a = ap.parse_args()
    import entorno
    entorno.cargar()
    entorno.consola_utf8()
    # 31/12/2026: una sola corrida, la de las 20, con los 11 reels de 21:00 a 02:00 (nacionales/noche.py).
    from nacionales import noche as NOCHE
    if NOCHE.activa() and a.grupo == "tarde":
        print("La corrida de la tarde está apagada: los reels de prueba salen todos de 21:00 a 02:00.")
        return
    if NOCHE.activa() and a.grupo == "policiales":
        inf = NOCHE.corrida(a.parte, a.publicar)
    elif a.parte == 2:
        return                                       # las corridas de antes no tienen segunda parte
    else:
        inf = corrida(a.grupo, a.publicar)
    print(resumen(inf))


if __name__ == "__main__":
    main()
