# -*- coding: utf-8 -*-
"""Selección editorial (puntos 6 y 7 del documento): solo score ≥ AGRO_SCORE_MIN (75), hasta
AGRO_MAX_DIA por día, con la mezcla por subtema y sin repetir el mismo tema seguido.

ARRANQUE (decisión del editor, 13/10/2026): 3 reels por día en 3 pasadas, 1 por pasada, en los
mejores horarios: AGRO_MAX_DIA=3, AGRO_POR_PASADA=1, AGRO_PASADAS="07:00,12:30,20:30". El documento
hablaba de 8-12 por día: se sube de a poco cambiando esas tres variables, sin tocar código.

La mezcla (AGRO_MEZCLA, editable) fija un TOPE por subtema dentro del cupo del día:
30 % agro, 20 % mercados, 20 % AgTech, 10 % maquinaria, 10 % ganadería, 10 % empresas.
Si un subtema no tiene candidatas, su lugar lo puede ocupar otra solo si es muy buena
(score ≥ mínimo + REFUERZO): mejor publicar menos que rellenar.

17/10/2026 (documento «ideas agro»): 3 REELS + 3 CARRUSELES por día → AGRO_MAX_DIA = 6 noticias (las
historias son de datos y no cuentan). El orden ya no es solo el puntaje: una noticia URGENTE (alerta
meteorológica, problema sanitario, cambio normativo relevante) va primero, y los 10 temas fundamentales
del documento suman un poco según su prioridad (clima primero, reglas y agenda al final). Para el
carrusel pesa además si la noticia se puede EXPLICAR (potencial_carrusel).

19/10/2026: 6 corridas con 1 reel + 1 carrusel cada una → AGRO_MAX_DIA = 12.

20/10/2026: 6 corridas con 5 reels cada una, cada reel de un sitio distinto → AGRO_MAX_DIA = 36 (30 y
margen para las que fallan al publicar) y AGRO_SCORE_MIN = 60: con 75 había corridas sin ninguna y la
mejor de cada sitio rara vez llega.

06/11/2026: 9 noticias por día → AGRO_MAX_DIA = 12 (9 y margen). La mezcla y el empuje siguen lo que se vio en
397 posteos (mediana de vistas): clima 248, sanidad 144, ganadería 114, contra precios 64 y campaña 56; por
subtema, ganadería 134 y mercados 71.
"""
import math
import os

# 20/11/2026: recalibrada con 15 días de métricas de Instagram (167 posteos, alcance mediano): clima y temporales 383,
# sucesos del campo (incendios, muertes, robos, lo insólito) 1.187, contra maquinaria/AgTech/empresas 39 y
# mercados/precios 57. Con 12 por día los topes eran 2 por cada uno de esos cuatro (hasta 8 de los que menos llegan);
# ahora 1 cada uno, y el resto para el campo y la ganadería.
# 28/11/2026 (Chrome, 14-27/11, vistas medianas en IG): sucesos rurales 1.546, clima 448, zona 325, ganadería 178 (la que
# más interacción y seguimientos trae), granos/siembra 150 (36 posteos: lo que MÁS salía), mercados 132, tecnología 116.
# Menos granos, siembra y mercados; más sucesos, clima, zona y ganadería.
MEZCLA_DEFECTO = {"agro": 44, "ganaderia": 36, "maquinaria": 6, "mercados": 4, "agtech": 5, "empresas": 5}
REFUERZO = 10
MAX_MISMO_TEMA = 2          # por día: el mismo cultivo, empresa o tema
MAX_CLIMA = 4               # por día, salvo una urgente (06/11/2026: 3; 28/11/2026: 4, el clima rinde el triple que granos)
MAX_GRANOS = 2              # 28/11/2026: siembra/campaña y precios, juntos, como mucho 2 por día (salvo urgentes)
TEMAS_GRANOS = ("campana", "precios")


def _entero(nombre: str, defecto: int) -> int:
    try:
        return max(0, int((os.environ.get(nombre) or "").strip()))
    except ValueError:
        return defecto


def score_min() -> int:
    # 24/11/2026: de 60 a 50. Con 60 salían 2 o 3 noticias por día de las 12 de la grilla («sin notas que pasen el
    # mínimo» en casi todas las corridas); en las últimas 400 puntuadas, 49 llegaban a 60 y 94 a 50.
    return _entero("AGRO_SCORE_MIN", 50)


def max_dia() -> int:
    return _entero("AGRO_MAX_DIA", 16)                 # 20/11/2026: 12 noticias por día (y margen); antes 12


def por_pasada() -> int:
    return _entero("AGRO_POR_PASADA", 1) or 1


PASADAS_DEFECTO = "07:00,12:30,20:30"


def pasadas() -> list:
    """[(hora, minuto), …] de AGRO_PASADAS, ordenadas. Lo que no se entiende se saltea."""
    salida = []
    for parte in (os.environ.get("AGRO_PASADAS") or PASADAS_DEFECTO).split(","):
        h, _, m = parte.strip().partition(":")
        try:
            if 0 <= int(h) < 24 and 0 <= int(m or 0) < 60:
                salida.append((int(h), int(m or 0)))
        except ValueError:
            continue
    return sorted(set(salida)) or [(7, 0), (12, 30), (20, 30)]


# Lo que suma cada tema fundamental al ORDEN (no al puntaje), según las vistas reales (06/11/2026).
# 20/11/2026: recalibrado (ver MEZCLA_DEFECTO): clima empuja más; precios, campaña y mercados del mundo restan.
# 28/11/2026: clima 15→18, ganadería 5→10, sanidad 5→7; precios −4→−9, campaña −2→−9, internacional −3→−6.
EMPUJE_TEMA = {"clima": 18, "sanidad": 7, "ganaderia": 10, "tecnologia": 0, "costos": 0, "reglas": 0, "dolar": 0,
               "internacional": -6, "precios": -9, "campana": -9}
URGENTE_TOLERANCIA = 10     # una urgente entra aunque le falten hasta 10 puntos para el mínimo
BONO_ZONA = 14              # una nota de la zona sale antes (ordena; el mínimo se mira igual). 28/11/2026: 8→14


def bono_video() -> int:
    """Puntos de prioridad para la nota que trae un video corto propio (31/10/2026, pedido del editor:
    «priorizar notas con videos y poner videos en reels»). AGRO_BONO_VIDEO; 0 lo apaga."""
    return _entero("AGRO_BONO_VIDEO", 15)


# 24/11/2026 (el editor: «subilo a 12, 4 durante la mañana, 4 durante la tarde, 4 durante la noche; a la noche más
# estilo policiales, a la mañana más informativo, a la tarde más de análisis de algo»). La grilla ya tiene 12 lugares
# (07:00 a 11:30 mañana, 13:00 a 17:30 tarde, 18:00 a 22:30 noche); cada franja empuja su estilo. Ordena, no salva:
# el mínimo de puntaje es el mismo. La pasada pone FRANJA según el horario del turno. AGRO_FRANJAS=0 lo apaga.
FRANJA = ""
# 21/12/2026: lo aprendido del formato ({"reel": p, "carrusel": p}, aprendiz/agro.bono_formato). Lo pone la pasada.
APRENDIDO_FORMATO: dict = {}
BONO_FRANJA = 12
BONO_EMPRESA_AGRO = 12      # 24/11/2026: fábricas, empresas y pymes del agro con conflicto, cierre o premio
EXTRA_EMPRESAS = 2          # y hasta 2 más por día que el tope del subtema «empresas»
TEMAS_MANANA = ("clima", "precios", "dolar", "reglas", "campana", "sanidad")       # lo que hay que saber hoy
TEMAS_TARDE = ("costos", "internacional", "campana", "precios", "tecnologia")     # lo que se analiza


def franjas_activas() -> bool:
    return (os.environ.get("AGRO_FRANJAS") or "1").strip() != "0"


def franja_de(hora) -> str:
    """«manana» hasta las 12:29, «tarde» hasta las 17:59, «noche» desde las 18:00."""
    hm = (hora.hour, hora.minute)
    return "manana" if hm < (12, 30) else ("tarde" if hm < (18, 0) else "noche")


def bono_franja(s: dict, franja: str = None) -> int:
    franja = FRANJA if franja is None else franja
    if not franja or not franjas_activas():
        return 0
    if franja == "manana":                          # informativo: lo del día, precios, clima, normas, urgentes
        return BONO_FRANJA if (s.get("urgente") or s.get("tema_doc") in TEMAS_MANANA
                               or s.get("subtema") == "mercados") else 0
    if franja == "tarde":                           # análisis: lo que se explica (informes, tendencias, costos)
        return BONO_FRANJA if (s.get("potencial_carrusel", 5) >= 7 or s.get("tema_doc") in TEMAS_TARDE
                               or s.get("empresa_agro")) else 0
    # noche: estilo policiales, los sucesos del campo (delitos, incendios, accidentes rurales) y lo urgente
    if s.get("policial_rural"):
        return 2 * BONO_FRANJA
    return BONO_FRANJA if (s.get("suceso") or s.get("urgente")) else 0


def prioridad(s: dict, formato: str = "reel") -> tuple:
    """La clave de orden de una candidata: (urgente, puntaje + empuje del tema [+ carrusel] [+ video], comercial).
    El bono del video ordena, no salva: el mínimo de puntaje se sigue mirando sobre ai_score."""
    valor = s["ai_score"] + EMPUJE_TEMA.get(s.get("tema_doc") or "", 0) + bono_franja(s)
    if s.get("de_zona"):
        valor += BONO_ZONA
    # 24/11/2026: los policiales del campo se juntan a la noche (el estilo de esa franja); a la mañana y a la tarde no
    # suman, esperan como pendientes. Sin franja (o con AGRO_FRANJAS=0), como antes.
    # 10/12/2026: suman a CUALQUIER hora (un suceso que espera a la noche llega viejo); a la noche suma además el
    # bono de la franja (bono_franja).
    if s.get("policial_rural"):
        valor += BONO_POLICIAL_RURAL
    elif s.get("suceso"):
        valor += BONO_SUCESO
    if s.get("empresa_agro"):                       # 24/11/2026: empresas del agro con un hecho (conflicto, cierre, premio)
        valor += BONO_EMPRESA_AGRO
    # 21/12/2026: lo aprendido de las vistas (tema, medio y lugar de la nota; y el formato). Ordena, no salva.
    valor += s.get("aprendido", 0) + APRENDIDO_FORMATO.get(formato, 0)
    if formato == "carrusel":
        valor += 2 * (s.get("potencial_carrusel", 5) - 5)
        if s.get("con_video") and not s.get("urgente") and (os.environ.get("AGRO_GRILLA") or "1").strip() != "0":
            valor -= RESERVA_VIDEO                     # 16/11/2026: la que trae video espera el turno de reel
    elif s.get("con_video"):
        valor += bono_video()
        if s.get("policial_rural"):
            valor += BONO_POLICIAL_VIDEO               # 17/11/2026: un policial con video por turno de reel
    return (bool(s.get("urgente")), valor, s.get("commercial_score", 0))


# 17/11/2026 (pedido del editor: «tratá de subir un policial con video por corrida normal para el feed»): en un turno
# de reel, el policial del campo que trae video va primero (salvo una alerta urgente) y entra con
# AGRO_POLICIAL_VIDEO_TOLERANCIA puntos menos que el mínimo (en vez de AGRO_VIDEO_TOLERANCIA).
BONO_POLICIAL_VIDEO = 40


def policial_video_tolerancia() -> int:
    try:
        return max(0, int(os.environ.get("AGRO_POLICIAL_VIDEO_TOLERANCIA") or 20))
    except ValueError:
        return 20


# 16/11/2026 (pedido del editor: «priorizá encontrar noticias con videos para armar reels»). En la grilla intercalada
# (agro/agenda.py) los turnos de carrusel dejan para el reel siguiente la nota que trae video, y en un turno de reel
# una nota con video entra con hasta VIDEO_TOLERANCIA puntos menos que el mínimo.
RESERVA_VIDEO = 40


def video_tolerancia() -> int:
    try:
        return max(0, int(os.environ.get("AGRO_VIDEO_TOLERANCIA") or 10))
    except ValueError:
        return 10


def minimo_de(s: dict, minimo: int, formato: str) -> int:
    """El puntaje mínimo de ESA candidata: más bajo si trae video y el turno es de reel."""
    if formato == "reel" and s.get("con_video"):
        return minimo - max(video_tolerancia(), policial_video_tolerancia() if s.get("policial_rural") else 0)
    if s.get("policial_rural") or s.get("suceso"):          # 10/12/2026
        return minimo - SUCESO_TOLERANCIA
    return minimo


# 16/11/2026 (pedido del editor: «priorizá videos de policiales en el campo» y «contenido variado en el feed, también
# innovaciones tecnológicas»):
# - un policial del campo (agro/fuentes.es_policial_rural: abigeato, robos en campos, incendios rurales) va antes;
# - si en el día todavía no salió nada de tecnología o maquinaria, desde el tercer posteo una de esas entra con
#   INNOVACION_TOLERANCIA puntos menos y va adelante (el puntaje de la IA no premia la innovación: sin esto casi
#   nunca llegaba al mínimo);
# - el mismo subtema que el último posteo va un poco atrás (VARIEDAD), para que el feed no repita.
BONO_POLICIAL_RURAL = 36    # 20/11/2026: de 12 a 20; 28/11/2026: 26; 10/12/2026: 36 (análisis de @diarioyradioagro del 14/11 al 8/12, 573 posteos): los sucesos
#                             rurales rinden 1.526 vistas medianas (6 veces lo normal) y trajeron 10 de los 13 seguidores
#                             que Instagram atribuye a un posteo. Desde el 10/12 suman a cualquier hora (ver prioridad).
BONO_SUCESO = 12            # 10/12/2026: lo insólito o trágico del campo que no es delito (suceso), también arriba
SUCESO_TOLERANCIA = 10      # 10/12/2026: un suceso del campo entra con estos puntos menos que el mínimo
INNOVACION = ("agtech", "maquinaria")
BONO_INNOVACION = 15
VARIEDAD = 8


def innovacion_tolerancia() -> int:
    return _entero("AGRO_INNOVACION_TOLERANCIA", 15) if (os.environ.get("AGRO_INNOVACION_TOLERANCIA") or "").strip() != "0" else 0


def falta_innovacion(de_hoy: list) -> bool:
    return len(de_hoy) >= 2 and innovacion_tolerancia() > 0 and not any(
        (p.get("score") or {}).get("subtema") in INNOVACION for p in de_hoy)


def mezcla() -> dict:
    """AGRO_MEZCLA="agro:30,mercados:20,…" o la del documento."""
    crudo = (os.environ.get("AGRO_MEZCLA") or "").strip()
    if not crudo:
        return dict(MEZCLA_DEFECTO)
    m = {}
    for parte in crudo.split(","):
        k, _, v = parte.partition(":")
        try:
            m[k.strip().lower()] = max(0, int(v))
        except ValueError:
            continue
    return m or dict(MEZCLA_DEFECTO)


def topes(cupo_dia: int, m: dict = None) -> dict:
    m = m or mezcla()
    total = sum(m.values()) or 1
    # Hacia arriba (17/10/2026): con 6 por día, «20 % mercados» daba 1 y una tarde de pendientes de
    # mercados y ganadería dejó el carrusel de las 13:00 sin nada.
    return {k: max(1, math.ceil(cupo_dia * v / total)) for k, v in m.items()}


# 20/11/2026 (pedido del editor: «fijate qué formato es más óptimo según la temática y adaptá la temática al formato
# más adecuado»). El turno ya no es reel o carrusel por alternancia fija: lo decide la mejor nota disponible.
#   REEL: lo que se MIRA (necesita video propio): clima y temporales (lo que más rinde en la cuenta), ganadería,
#         maquinaria y tecnología en acción, policiales del campo, lo que no se explica en láminas.
#   CARRUSEL: lo que se EXPLICA y se GUARDA: precios, dólar, costos, leyes e impuestos, avance de campaña, mercados
#         del mundo, sanidad (cómo prevenir), guías; y toda nota sin video propio.
# Para que el feed siga intercalado, nunca más de DOS seguidos del mismo formato si el otro tiene una nota que
# vale al menos el 80 % de la mejor. AGRO_FORMATO_TEMA=0 vuelve a la alternancia fija.
TEMAS_REEL = ("clima", "ganaderia", "tecnologia")
SUBTEMAS_REEL = ("ganaderia", "maquinaria", "agtech")
TEMAS_CARRUSEL = ("precios", "dolar", "costos", "reglas", "campana", "internacional", "sanidad")
SEGUIDOS_MAX = 2


def formato_tema() -> bool:
    return (os.environ.get("AGRO_FORMATO_TEMA") or "1").strip() != "0"


# 26/12/2026 (análisis del 24/11 al 24/12, 587 posteos; el usuario: «Sí, los cuatro»): por PERSONAS ALCANZADAS la noticia
# en carrusel llega a 91 (n=236), el reel con la foto original a 222 (n=135) y el reel con video propio a 2.165 (n=6); a
# igual tema también gana el reel (clima 327 contra 143, granos 175 contra 60). Las vistas engañaban: el carrusel suma una
# por lámina. Ahora la noticia sale en REEL, con su video o con su foto original, y quedan hasta AGRO_CARRUSELES_DIA (2)
# carruseles por día para lo que de verdad se explica (TEMAS_CARRUSEL con potencial 7 o más), nunca dos seguidos.
# AGRO_NOTICIA_REEL=0 vuelve a lo de antes (sin video propio, carrusel).
POTENCIAL_CARRUSEL_MIN = 7


def noticia_reel() -> bool:
    return (os.environ.get("AGRO_NOTICIA_REEL") or "1").strip() != "0"


def carruseles_dia() -> int:
    return _entero("AGRO_CARRUSELES_DIA", 2)


def formato_ideal(s: dict) -> str:
    """«reel» o «carrusel» según el tema de la nota (y si trae video propio)."""
    if noticia_reel():
        return ("carrusel" if s.get("tema_doc") in TEMAS_CARRUSEL and not s.get("con_video")
                and s.get("potencial_carrusel", 5) >= POTENCIAL_CARRUSEL_MIN else "reel")
    if s.get("con_video"):
        if (s.get("tema_doc") in TEMAS_REEL or s.get("subtema") in SUBTEMAS_REEL or s.get("policial_rural")
                or s.get("urgente") or s.get("potencial_carrusel", 5) < 6):
            return "reel"
        if s.get("tema_doc") in TEMAS_CARRUSEL:
            return "carrusel"
        return "reel"
    return "carrusel"


def formato_turno(candidatos: list, nominal: str, ultimos: list, minimo: int = None) -> tuple:
    """(formato, motivo) del turno. `candidatos`: [{"score": {...}}]; `ultimos`: los formatos del feed de hoy, del
    más viejo al más nuevo. Sin candidatas que pasen el mínimo, el nominal de la agenda."""
    if not formato_tema():
        return nominal, "alternancia fija"
    minimo = score_min() if minimo is None else minimo
    mejor = {}
    for c in candidatos:
        sc = c.get("score") or {}
        f = formato_ideal(sc)
        if sc.get("ai_score", 0) < minimo_de(sc, minimo, f) and not (sc.get("urgente") and sc.get("ai_score", 0)
                                                                     >= minimo - URGENTE_TOLERANCIA):
            continue
        v = prioridad(sc, f)
        if noticia_reel():                              # con la misma vara: el carrusel no arranca con ventaja
            v = prioridad(sc, "reel")
        if f not in mejor or v > mejor[f][0]:
            mejor[f] = (v, (sc.get("titulo") or c.get("id") or "")[:50])
    if noticia_reel():
        if "carrusel" not in mejor or ("reel" in mejor and mejor["reel"][0] >= mejor["carrusel"][0]):
            return "reel", "las noticias van en reel"
        if ultimos.count("carrusel") >= carruseles_dia():
            return "reel", f"ya salieron {ultimos.count('carrusel')} carruseles hoy"
        if ultimos and ultimos[-1] == "carrusel":
            return "reel", "el último ya fue carrusel"
        return "carrusel", "la mejor nota es para explicar en láminas"
    if not mejor:
        return nominal, "sin notas que pasen el mínimo"
    # 24/11/2026: la tarde (análisis) se inclina al carrusel y la noche (sucesos) al reel.
    gusto = {"tarde": "carrusel", "noche": "reel"}.get(FRANJA) if franjas_activas() else None
    if gusto and gusto in mejor and len(mejor) == 2:
        otro_f = "reel" if gusto == "carrusel" else "carrusel"
        if mejor[gusto][0][1] + 8 >= mejor[otro_f][0][1]:
            return gusto, f"la franja de la {FRANJA} prefiere {gusto}"
    elegido = max(mejor, key=lambda f: mejor[f][0])
    otro = "carrusel" if elegido == "reel" else "reel"
    seguidos = len(ultimos) >= SEGUIDOS_MAX and all(u == elegido for u in ultimos[-SEGUIDOS_MAX:])
    if seguidos and otro in mejor and mejor[otro][0][1] >= 0.8 * mejor[elegido][0][1]:
        return otro, f"{SEGUIDOS_MAX} {elegido}s seguidos: va {otro}"
    return elegido, f"la mejor nota es para {elegido}"


def elegir(candidatos: list, de_hoy: list, cupo_dia: int = None, minimo: int = None, formato: str = "reel",
           relajar: bool = False) -> tuple:
    """`relajar`: el horario se quedaría vacío → la reserva (tope del subtema lleno) entra con el mínimo,
    sin el refuerzo. La agenda pide 3 reels y 3 carruseles: mejor repetir subtema que no publicar."""
    """(elegidos, descartados_con_motivo). `candidatos`: [{"id", "score": {...}}, …] (un
    representante por grupo). `de_hoy`: lo ya elegido hoy (cuenta para cupo, mezcla y temas)."""
    cupo_dia = max_dia() if cupo_dia is None else cupo_dia
    minimo = score_min() if minimo is None else minimo
    tope = topes(cupo_dia)
    usados = {}
    temas = {}
    clima = granos = 0
    for p in de_hoy:
        s = p.get("score") or {}
        usados[s.get("subtema")] = usados.get(s.get("subtema"), 0) + 1
        clima += s.get("tema_doc") == "clima"
        granos += s.get("tema_doc") in TEMAS_GRANOS
        if s.get("tema"):
            temas[s["tema"]] = temas.get(s["tema"], 0) + 1
    lugar = cupo_dia - len(de_hoy)
    innovar = falta_innovacion(de_hoy)
    ultimo_sub = ((de_hoy[-1].get("score") or {}).get("subtema") if de_hoy else None)

    def clave(c):
        urg, valor, com = prioridad(c["score"], formato)
        sub = c["score"].get("subtema")
        if innovar and sub in INNOVACION:
            valor += BONO_INNOVACION
        if ultimo_sub and sub == ultimo_sub:
            valor -= VARIEDAD
        return urg, valor, com
    orden = sorted(candidatos, key=clave, reverse=True)
    elegidos, descartados, reserva = [], [], []
    for c in orden:
        s = c["score"]
        propio = minimo_de(s, minimo, formato) - (innovacion_tolerancia() if innovar and s.get("subtema") in INNOVACION else 0)
        if s["ai_score"] < propio and not (s.get("urgente") and s["ai_score"] >= propio - URGENTE_TOLERANCIA):
            descartados.append((c, f"score {s['ai_score']} < {propio}"))
            continue
        if s.get("tema") and temas.get(s["tema"], 0) >= MAX_MISMO_TEMA:
            descartados.append((c, f"ya hay {MAX_MISMO_TEMA} del tema «{s['tema']}» hoy"))
            continue
        # Una urgente puede pasarse por una: la IA marca como urgente más de lo que es.
        if s.get("tema_doc") == "clima" and clima >= MAX_CLIMA + bool(s.get("urgente")):
            descartados.append((c, f"ya hay {clima} de clima hoy"))
            continue
        if s.get("tema_doc") in TEMAS_GRANOS and not s.get("urgente") and granos >= MAX_GRANOS:
            descartados.append((c, f"ya hay {granos} de siembra/precios hoy"))
            continue
        if lugar <= 0:
            descartados.append((c, f"cupo del día lleno ({cupo_dia})"))
            continue
        if usados.get(s["subtema"], 0) >= tope.get(s["subtema"], 1) + (EXTRA_EMPRESAS if s.get("empresa_agro") else 0):
            reserva.append(c)
            continue
        elegidos.append(c)
        lugar -= 1
        usados[s["subtema"]] = usados.get(s["subtema"], 0) + 1
        clima += s.get("tema_doc") == "clima"
        granos += s.get("tema_doc") in TEMAS_GRANOS
        if s.get("tema"):
            temas[s["tema"]] = temas.get(s["tema"], 0) + 1
    for c in reserva:
        s = c["score"]
        # Relajado, nunca el mismo tema que algo de hoy (la misma noticia contada por otro medio).
        if lugar > 0 and s["ai_score"] >= minimo + (0 if relajar else REFUERZO)                 and temas.get(s.get("tema"), 0) < (1 if relajar else MAX_MISMO_TEMA):
            elegidos.append(c)
            lugar -= 1
            if s.get("tema"):
                temas[s["tema"]] = temas.get(s["tema"], 0) + 1
        else:
            descartados.append((c, f"tope de {s['subtema']} del día ({tope.get(s['subtema'], 1)}) "
                                   "y no llega al refuerzo"))
    return ordenar_variado(elegidos, de_hoy), descartados


def ordenar_variado(elegidos: list, de_hoy: list) -> list:
    """El orden de salida: nunca dos del mismo subtema seguidos si se puede evitar."""
    ultimo = (de_hoy[-1].get("score") or {}).get("subtema") if de_hoy else None
    pendientes, salida = list(elegidos), []
    while pendientes:
        # Una urgente no espera a que cambie el subtema: sale primero.
        k = next((i for i, c in enumerate(pendientes) if c["score"].get("urgente")), None)
        if k is None:
            k = next((i for i, c in enumerate(pendientes) if c["score"]["subtema"] != ultimo), 0)
        c = pendientes.pop(k)
        salida.append(c)
        ultimo = c["score"]["subtema"]
    return salida
