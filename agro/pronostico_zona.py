# -*- coding: utf-8 -*-
"""EL PRONÓSTICO DE CHIVILCOY Y LA ZONA (con Mercedes), en @diarioyradioagro (10/12/2026).

Pedido del editor: «informes de pronósticos de lluvias/clima de Chivilcoy y la zona también, fijate que me piden
bastante Mercedes» y «ubicalos en el mejor horario posible en el mejor formato posible».

Por qué así (los números de la cuenta, del 14/11 al 8/12):
  - FORMATO: el reel animado del tiempo local es lo que más rinde de @diarioyradioagro: «¿Cuándo llueve en Chivilcoy
    y la zona?» hizo 14.195, 3.018, 2.797 y 2.655 vistas y «¿A qué hora llueve?» 705 a 2.366, contra 250 de mediana.
    Los carruseles de clima de otros medios, 275. Va REEL 4:5 con placas propias (sin videos ilustrativos: el
    pronóstico se muestra, no se ilustra) y, como todo reel de agro, también como historia y en Facebook.
  - HORARIO: las 11 es la mejor hora de la cuenta (431 vistas de mediana, la siguiente 317; sin contar los reels del
    tiempo, 386 contra 284). SÁBADOS Y DOMINGOS a las 18:05 (el editor, 10/12: «los fines de semana ponelo a las 18»;
    el reel de clima que más rindió, 14.195, salió un domingo a las 18): AGRO_PRONOSTICO_VENTANA_FINDE (18:00-20:00).
    De lunes a viernes sale a las 11:05, con
    la vigía del tiempo (agro/reel_tiempo.py, cron-job.org a los :05), en la ventana AGRO_PRONOSTICO_VENTANA
    (11:00-13:00: GitHub a veces se atrasa; más tarde no sale).
  - QUE NO CANSE: el «¿cuándo llueve?» tres días seguidos cayó a 306. El título cambia con lo que trae el tiempo
    (lluvia, tormenta, calor, frío, el fin de semana) y el mapa de lluvia va solo cuando llueve. El reel del mapa
    de las 11:25 (agro/reel_zona.py, tema «lluvia») y el de la tarde (agro/reel_clima.py) ya no salen: este lo trae.

Las piezas: Chivilcoy 4 días (hoy y los 3 que siguen: cielo, máxima, mínima, milímetros, viento fuerte), la tabla
de la zona ciudad por ciudad con MERCEDES primera (lo piden; el editor, 10/12: «Mercedes ponelo en la zona ciudad por
ciudad, siempre priorizá Chivilcoy»: el título y la primera placa son de Chivilcoy), el mapa de lluvia de 72 h si en
la zona se esperan LLUVIA_MAPA_MM o más, y el cierre con el WhatsApp. Sin IA: los números son de MET Norway (modelo ECMWF, CC BY 4.0).

    python -m agro.reel_tiempo --forzar pronostico   # lo arma ahora (simulando)

AGRO_PRONOSTICO=0 lo apaga.
"""
from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

from PIL import Image, ImageDraw

from agro import diseno as D

TZ_AR = timezone(timedelta(hours=-3))
CHIVILCOY = ("Chivilcoy", -34.897, -60.019)
# La zona (los partidos vecinos, los mismos de policiales) con sus centroides de georef (agro/mapa_lluvia.LOCALIDADES).
ZONA = (("Mercedes", -34.651, -59.431), ("Suipacha", -34.769, -59.687), ("Bragado", -35.116, -60.490),
        ("Alberti", -35.032, -60.280),
        ("Chacabuco", -34.642, -60.471), ("Navarro", -35.006, -59.278), ("25 de Mayo", -35.434, -60.173),
        ("Carmen de Areco", -34.377, -59.823), ("Salto", -34.292, -60.255))
LUGARES = (CHIVILCOY,) + ZONA
DIAS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")
LLUVIA_MAPA_MM = 3.0          # en algún lugar de la zona, en 72 h, para sumar el mapa
LLUVIA_GANCHO_MM = 5.0        # en Chivilcoy, en 72 h, para que el título sea la lluvia
CALOR, FRIO, VIENTO = 33, 3, 40
AMARILLO = (255, 214, 64)
AZUL = (88, 160, 250)
NUBE = (176, 182, 192)
FUENTE = "Pronóstico: MET Norway (modelo ECMWF), CC BY 4.0. Puede cambiar."
WHATSAPP = "2346-533450"


def activo() -> bool:
    return (os.environ.get("AGRO_PRONOSTICO") or "1").strip() != "0"


def es_finde(ahora: datetime) -> bool:
    return ahora.astimezone(TZ_AR).weekday() >= 5


def ventana(ahora: datetime = None) -> tuple:
    """((h, m), (h, m)): de lunes a viernes AGRO_PRONOSTICO_VENTANA (11:00-13:00); sábado y domingo
    AGRO_PRONOSTICO_VENTANA_FINDE (18:00-20:00)."""
    finde = ahora is not None and es_finde(ahora)
    defecto = "18:00-20:00" if finde else "11:00-13:00"
    crudo = (os.environ.get("AGRO_PRONOSTICO_VENTANA_FINDE" if finde else "AGRO_PRONOSTICO_VENTANA") or defecto).strip()
    try:
        a, b = crudo.split("-")
        return tuple(int(x) for x in a.split(":")), tuple(int(x) for x in b.split(":"))
    except ValueError:
        a, b = defecto.split("-")
        return tuple(int(x) for x in a.split(":")), tuple(int(x) for x in b.split(":"))


def en_ventana(ahora: datetime) -> bool:
    a, b = ventana(ahora)
    t = ahora.astimezone(TZ_AR)
    return a <= (t.hour, t.minute) < b


# ─────────────────────────────────────────────────────────────────────────────────────────────
# Los datos: día por día
# ─────────────────────────────────────────────────────────────────────────────────────────────
def _simbolos(p: dict) -> str:
    d = p.get("data") or {}
    return " ".join(((d.get(k) or {}).get("summary") or {}).get("symbol_code") or ""
                    for k in ("next_1_hours", "next_6_hours", "next_12_hours"))


def dias_de(serie: list, ahora: datetime, cuantos: int = 4) -> list:
    """[{fecha, max, min, mm, tormenta, cielo, viento}] de hoy y los días que siguen, con la serie de MET Norway
    (hora por hora los primeros ~2,5 días, después de a 6 horas). cielo: sol, parcial, nublado, lluvia, tormenta."""
    from agro import mapa_lluvia as ML
    hoy = ahora.astimezone(TZ_AR).date()
    desde = ahora.astimezone(timezone.utc).replace(minute=0, second=0, microsecond=0)
    _total, mm_dia = ML.sumar(serie, desde, desde + timedelta(days=cuantos + 1))
    salida = []
    for k in range(cuantos):
        fecha = hoy + timedelta(days=k)
        temps, simb, viento = [], [], 0.0
        for p in serie or []:
            t = datetime.fromisoformat(p["time"].replace("Z", "+00:00"))
            if t < desde or t.astimezone(TZ_AR).date() != fecha:
                continue
            det = ((p.get("data") or {}).get("instant") or {}).get("details") or {}
            if det.get("air_temperature") is not None:
                temps.append(det["air_temperature"])
            viento = max(viento, (det.get("wind_speed") or 0) * 3.6)
            if 6 <= t.astimezone(TZ_AR).hour <= 21:
                simb.append(_simbolos(p))
        if not temps:
            continue
        mm = round(mm_dia.get(fecha.isoformat(), 0.0), 1)
        todo = " ".join(simb)
        tormenta = "thunder" in todo
        nubes = sum(1 for s in simb if "cloudy" in s and "partly" not in s)
        parcial = sum(1 for s in simb if "partly" in s or "fair" in s)
        cielo = ("tormenta" if tormenta and mm >= 1 else "lluvia" if mm >= 1
                 else "nublado" if nubes > len(simb) / 2 else "parcial" if nubes + parcial > len(simb) / 3 else "sol")
        salida.append({"fecha": fecha.isoformat(), "max": round(max(temps)), "min": round(min(temps)), "mm": mm,
                       "tormenta": tormenta, "cielo": cielo, "viento": round(viento)})
    return salida


def pronosticos(ahora: datetime, get=None, log=print) -> dict:
    """{nombre: [días]} de los 10 lugares (los que MET Norway contestó)."""
    from concurrent.futures import ThreadPoolExecutor
    from agro import mapa_lluvia as ML
    with ThreadPoolExecutor(max_workers=5) as ex:
        series = list(ex.map(lambda l: ML._pedir_met(l[1], l[2], get), LUGARES))
    salida = {l[0]: dias_de(s, ahora) for l, s in zip(LUGARES, series) if s}
    faltan = [l[0] for l, s in zip(LUGARES, series) if not s]
    if faltan:
        log(f"   pronóstico: MET Norway no contestó {', '.join(faltan)}")
    return {k: v for k, v in salida.items() if v}


def _nombre_dia(fecha: str, ahora: datetime, corto: bool = False) -> str:
    f = datetime.fromisoformat(fecha).date()
    dif = (f - ahora.astimezone(TZ_AR).date()).days
    if dif == 0:
        return "Hoy"
    if dif == 1:
        return "Mañana"
    n = DIAS[f.weekday()]
    return (n[:3] if corto else n).capitalize()


# ─────────────────────────────────────────────────────────────────────────────────────────────
# Íconos propios (dibujados: nada de imágenes que no sean del tema)
# ─────────────────────────────────────────────────────────────────────────────────────────────
def _sol(d, cx, cy, r):
    import math
    for k in range(8):
        a = k * math.pi / 4
        d.line((cx + math.cos(a) * r * 1.25, cy + math.sin(a) * r * 1.25, cx + math.cos(a) * r * 1.65,
                cy + math.sin(a) * r * 1.65), fill=AMARILLO, width=max(3, int(r * 0.18)))
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=AMARILLO)


def _nube(d, cx, cy, r, color=NUBE):
    d.ellipse((cx - r * 1.3, cy - r * 0.2, cx - r * 0.1, cy + r * 0.8), fill=color)
    d.ellipse((cx - r * 0.7, cy - r * 0.8, cx + r * 0.6, cy + r * 0.6), fill=color)
    d.ellipse((cx + r * 0.1, cy - r * 0.3, cx + r * 1.3, cy + r * 0.8), fill=color)
    d.rectangle((cx - r * 0.8, cy + r * 0.2, cx + r * 0.8, cy + r * 0.8), fill=color)


def _rayo(d, x, y, h):
    w = h * 0.55
    d.polygon([(x + w * 0.55, y), (x, y + h * 0.58), (x + w * 0.42, y + h * 0.58), (x + w * 0.2, y + h),
               (x + w, y + h * 0.36), (x + w * 0.55, y + h * 0.36), (x + w * 0.8, y)], fill=AMARILLO)


def icono(d, cielo: str, cx: float, cy: float, r: float) -> None:
    if cielo == "sol":
        _sol(d, cx, cy, r * 0.62)
    elif cielo == "parcial":
        _sol(d, cx + r * 0.35, cy - r * 0.3, r * 0.45)
        _nube(d, cx - r * 0.1, cy + r * 0.15, r * 0.55)
    elif cielo == "nublado":
        _nube(d, cx, cy, r * 0.62)
    else:
        _nube(d, cx, cy - r * 0.25, r * 0.58, (150, 157, 170))
        if cielo == "tormenta":
            _rayo(d, cx - r * 0.2, cy + r * 0.2, r * 0.8)
        else:
            for k in (-1, 0, 1):
                x = cx + k * r * 0.42
                d.line((x, cy + r * 0.38, x - r * 0.14, cy + r * 0.78), fill=AZUL, width=max(4, int(r * 0.12)))


# ─────────────────────────────────────────────────────────────────────────────────────────────
# Las placas (4:5, grafito)
# ─────────────────────────────────────────────────────────────────────────────────────────────
def _ease(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def _base(titulo: str, sub: str) -> tuple:
    tc = D.TEMAS["grafito"]
    im = Image.new("RGB", (D.W, D.H45), tc["fondo"])
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, D.W, 8), fill=D.ACENTO)
    f, r = D.ajustar(d, titulo, "negra", 64, 38, D.W - 120, 2)
    y = 44
    for renglon in r:
        d.text((60, y), renglon, font=f, fill=D.BLANCO)
        y += int(f.size * 1.12)
    d.text((60, y + 8), sub, font=D.fuente("medium", 32), fill=tc["texto"])
    d.text((60, D.H45 - 56), FUENTE, font=D.fuente("regular", 22), fill=tc["tenue"])
    return im, d, y + 70


def placa_ciudad(nombre: str, dias: list, titulo: str, sub: str, ahora: datetime, t: float) -> Image.Image:
    """Una ciudad, 4 días en tarjetas que entran de a una."""
    tc = D.TEMAS["grafito"]
    im, d, y0 = _base(titulo, sub)
    d.text((60, y0), nombre.upper(), font=D.fuente("negra", 58), fill=D.NARANJA_MARCA)
    y0 += 96
    alto = (D.H45 - 110 - y0 - 3 * 18) / 4
    for k, dia in enumerate(dias[:4]):
        a = _ease((t - 0.25 - 0.32 * k) / 0.45)
        if a <= 0:
            continue
        y = y0 + k * (alto + 18) + (1 - a) * 40
        d.rounded_rectangle((60, y, D.W - 60, y + alto), radius=22, fill=tc["linea"])
        cy = y + alto / 2
        d.text((96, cy), _nombre_dia(dia["fecha"], ahora), font=D.fuente("bold", 44), fill=D.BLANCO, anchor="lm")
        icono(d, dia["cielo"], 430, cy, alto * 0.36)
        temp = f"{dia['max']}°"
        d.text((560, cy - 4), temp, font=D.fuente("negra", 64), fill=(255, 146, 92), anchor="lm")
        x = 560 + d.textlength(temp, font=D.fuente("negra", 64)) + 14
        d.text((x, cy + 6), f"/ {dia['min']}°", font=D.fuente("bold", 40), fill=(140, 195, 255), anchor="lm")
        extra = f"{dia['mm']:.0f} mm" if dia["mm"] >= 1 else ("< 1 mm" if dia["mm"] > 0.2 else "sin lluvia")
        d.text((D.W - 96, cy - (18 if dia["viento"] >= VIENTO else 0)), extra, font=D.fuente("bold", 36),
               fill=AZUL if dia["mm"] >= 1 else tc["texto"], anchor="rm")
        if dia["viento"] >= VIENTO:
            d.text((D.W - 96, cy + 26), f"viento {dia['viento']} km/h", font=D.fuente("medium", 26),
                   fill=AMARILLO, anchor="rm")
    return im


def placa_zona(prons: dict, ahora: datetime, t: float) -> Image.Image:
    """La tabla de la zona: hoy, mañana y pasado (cielo y máx/mín) y los mm de los 3 días."""
    tc = D.TEMAS["grafito"]
    im, d, y0 = _base("LA ZONA, CIUDAD POR CIUDAD", "Máxima / mínima y lluvia prevista en 3 días")
    filas = [n for n, *_ in ZONA if prons.get(n)]
    if not filas:
        return im
    col0, cols, colmm = 60, (410, 600, 790), D.W - 60
    ejemplo = prons[filas[0]]
    f_c = D.fuente("bold", 28)
    for x, dia in zip(cols, ejemplo[:3]):
        d.text((x + 20, y0), _nombre_dia(dia["fecha"], ahora, corto=True), font=f_c, fill=tc["tenue"], anchor="mm")
    d.text((colmm, y0), "mm", font=f_c, fill=tc["tenue"], anchor="rm")
    y0 += 34
    alto = (D.H45 - 100 - y0) / len(filas)
    f_t, f_mm = D.fuente("bold", 28), D.fuente("negra", 40)
    for i, n in enumerate(filas):
        a = _ease((t - 0.2 - 0.16 * i) / 0.4)
        if a <= 0:
            continue
        y = y0 + i * alto
        cy = y + alto / 2
        if i % 2 == 0:
            d.rounded_rectangle((40, y + 4, D.W - 40, y + alto - 4), radius=16, fill=tc["linea"])
        f_n, _r = D.ajustar(d, n, "bold", 36, 26, cols[0] - 60 - (col0 + 10), 1)   # que no lo pise el ícono
        d.text((col0 + (1 - a) * -30 + 10, cy), n, font=f_n, fill=D.BLANCO, anchor="lm")
        dias = prons[n][:3]
        for x, dia in zip(cols, dias):
            icono(d, dia["cielo"], x - 36, cy, min(30, alto * 0.28))
            d.text((x + 4, cy), f"{dia['max']}°/{dia['min']}°", font=f_t, fill=D.BLANCO, anchor="lm")
        mm = sum(x["mm"] for x in dias)
        d.text((colmm, cy), f"{mm:.0f}", font=f_mm, fill=AZUL if mm >= 1 else tc["texto"], anchor="rm")
    return im


# ─────────────────────────────────────────────────────────────────────────────────────────────
# El tema (para agro/reel_zona.armar, como los de la vigía)
# ─────────────────────────────────────────────────────────────────────────────────────────────
def gancho(prons: dict, ahora: datetime) -> tuple:
    """(título SEO, hashtag): lo más llamativo del tiempo EN CHIVILCOY (siempre primero)."""
    chiv = prons.get("Chivilcoy") or []
    zona = "Chivilcoy y la zona"
    mm = sum(x["mm"] for x in chiv[:3])
    tormenta = any(x["tormenta"] and x["mm"] >= 1 for x in chiv[:3])
    maxima = max([x["max"] for x in chiv[:3]] or [0])
    minima = min([x["min"] for x in chiv[:3]] or [99])
    wd = ahora.astimezone(TZ_AR).weekday()
    if tormenta and mm >= LLUVIA_GANCHO_MM:
        return f"Tormentas en {zona}: ¿cuándo llegan?", "#Tormenta"
    if mm >= LLUVIA_GANCHO_MM:
        return f"¿Cuándo llueve en {zona}?", "#Lluvia"
    if maxima >= CALOR:
        return f"Calor en {zona}: hasta {maxima}°", "#Calor"
    if minima <= FRIO:
        return f"Frío en {zona}: mínimas de {minima}°", "#Frío"
    if wd in (4, 5):
        return f"El fin de semana en {zona}: el pronóstico", "#FinDeSemana"
    return f"El tiempo en {zona}: los próximos días", "#Clima"


def _resumen(nombre: str, dias: list, ahora: datetime) -> str:
    partes = []
    for x in dias[:4]:
        lluvia = f", {x['mm']:.0f} mm" if x["mm"] >= 1 else ""
        partes.append(f"{_nombre_dia(x['fecha'], ahora).lower()} {x['max']}°/{x['min']}°{lluvia}")
    return f"{nombre}: " + "; ".join(partes) + "."


def tema(prons: dict, ahora: datetime, mapa: dict | None = None) -> dict:
    """{tema, gancho, diapositivas, texto, hashtags, fuente}. `mapa` (agro/mapa_lluvia.lluvia) suma el mapa."""
    from agro import reel_zona as RZ
    titulo, tag = gancho(prons, ahora)
    hoy = ahora.astimezone(TZ_AR)
    sub = f"Pronóstico al {DIAS[hoy.weekday()]} {hoy.day}, {hoy:%H} h"
    diap = [("propia", {"fn": lambda t: placa_ciudad("Chivilcoy", prons["Chivilcoy"], titulo.upper(), sub, ahora, t),
                        "dur": 5.5, "titulo": titulo})]
    if any(prons.get(n) for n, *_ in ZONA):
        diap.append(("propia", {"fn": lambda t: placa_zona(prons, ahora, t), "dur": 6.5}))
    if mapa:
        from agro import mapa_lluvia as ML
        fn_mapa = ML.mapa_animado(mapa, 960)

        def placa_mapa(t: float) -> Image.Image:
            im, d, y0 = _base("DÓNDE VA A LLOVER", "Lluvia acumulada prevista en las próximas 72 horas")
            x, f = 60, D.fuente("medium", 24)
            for desde, color in ML.FRANJAS[:6]:               # la referencia de los colores
                d.rounded_rectangle((x, y0 - 18, x + 34, y0 + 6), radius=6, fill=color)
                etq = f"{desde:g} mm"
                d.text((x + 42, y0 - 20), etq, font=f, fill=D.TEMAS["grafito"]["texto"])
                x += 42 + d.textlength(etq, font=f) + 26
            m = fn_mapa(t / 3.2)
            im.paste(m.convert("RGB"), (60, y0 + 30), m)
            return im
        diap.append(("propia", {"fn": placa_mapa, "dur": 5.0}))
    diap.append(RZ._cierre(f"¿Cómo está el tiempo en tu pueblo? Contanos por WhatsApp al {WHATSAPP}"))
    texto = [f"🌦️ {titulo}{'' if titulo.endswith(('?', '!')) else '.'} Ciudad por ciudad: Chivilcoy, Mercedes y la zona.",
             _resumen("Chivilcoy", prons["Chivilcoy"], ahora)]
    zona = [(n, sum(x["mm"] for x in prons[n][:3])) for n, *_ in ZONA if prons.get(n)]
    if zona:
        con = [f"{n} {mm:.0f} mm" for n, mm in zona if mm >= 1]          # en el orden de la tabla: Mercedes primero
        texto.append("En la zona, lluvia prevista en 3 días: " + ", ".join(con) + "." if con
                     else "En " + ", ".join(n for n, _ in zona[:3]) + " y el resto de la zona no se espera lluvia "
                          "en los próximos 3 días.")
    texto.append(f"📲 ¿De qué pueblo sos? Contanos cómo está el tiempo o mandanos tu foto por WhatsApp al {WHATSAPP}.")
    texto.append("Es un pronóstico (MET Norway, modelo ECMWF, CC BY 4.0): puede cambiar.")
    return {"tema": "pronostico", "gancho": titulo, "diapositivas": diap, "texto": texto,
            "hashtags": ["#Chivilcoy", "#Mercedes", "#Pronóstico", tag, "#Campo"],
            "fuente": "Pronóstico: MET Norway (modelo ECMWF), CC BY 4.0"}


def con_mapa(prons: dict) -> bool:
    """¿Va el mapa de lluvia? Si en algún lugar de la zona se esperan LLUVIA_MAPA_MM o más en 3 días."""
    return any(sum(x["mm"] for x in dias[:3]) >= LLUVIA_MAPA_MM for dias in prons.values())
