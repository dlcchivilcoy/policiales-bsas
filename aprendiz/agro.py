# -*- coding: utf-8 -*-
"""El APRENDIZ de @diarioyradioagro (14/12/2026): el mismo sistema que el de los reels de prueba del diario
(aprendiz/datos.py, modelo.py, decidir.py), con su propia base y su propio modelo.

Pedido del editor: «haceme una evaluación para @diarioyradioagro y necesito un sistema similar de autoevaluación y
corrección, y que se activen los reels de prueba de policiales nacionales, conurbano, interior que tengan que ver con
agro; que se usen los 11 por día».

Qué aprende: de TODOS los posteos de agro de Instagram que salen de estado/agro.json (las noticias del feed, reel o
carrusel; los virales del campo; los reels de prueba), cuánto suma o resta cada rasgo a las personas alcanzadas a las 72 h: el
tema (policial del campo, suceso, clima, plaga, ganadería, granos, mercados, maquinaria, empresas), el medio, el
lugar del hecho, la hora, el día, el formato y si salió como reel de prueba. Con eso:
- ordena las candidatas de los reels de prueba de agro (`bonus`),
- elige a qué hora sale cada uno de los 11 del día (`horas_prueba`),
- y los lunes manda por mail lo que aprendió (`informe`).

Archivos: estado/aprendizaje_agro.json (los posteos y sus números) y estado/aprendiz_agro_modelo.json (lo aprendido).
APRENDIZ=0 o APRENDIZ_AGRO=0 lo apagan: vuelven las reglas a mano de agro/virales.py y los horarios fijos.
"""
from __future__ import annotations

import json
import math
import os
import random
import subprocess
from datetime import datetime, timedelta
from pathlib import Path

from aprendiz import datos as D
from aprendiz import decidir as DE
from aprendiz import modelo as M
from aprendiz import rasgos as R

RAIZ = Path(__file__).resolve().parent.parent
ARCHIVO = RAIZ / "estado" / "aprendizaje_agro.json"
ARCHIVO_MODELO = RAIZ / "estado" / "aprendiz_agro_modelo.json"
MEMORIA = "estado/agro.json"
MIN_FILAS = 60

# ─── Temas de agro ───────────────────────────────────────────────────────────
# Las mismas familias que el análisis de la cuenta (10/12/2026, 573 posteos): los sucesos del campo rinden 3 a 5 veces
# lo que los mercados; el clima de la zona y las plagas, también arriba.
TEMAS = {
    "policial": R.rx(["robo", "robaron", "robo de", "abigeato", "cuatrero", "cuatreros", "detenido", "detenidos",
                      "detuvieron", "allanamiento", "allanamientos", "delincuentes", "ladrones", "faena clandestina",
                      "inseguridad rural", "hurto", "secuestraron", "banda", "estafa", "estafaron", "asesinado",
                      "asesinato", "crimen", "homicidio", "femicidio", "policia", "policial", "fiscal"]),
    "suceso": R.rx(["accidente", "choque", "chocaron", "volco", "vuelco", "volcadura", "incendio", "fuego", "murio",
                    "muerte", "fallecio", "tragedia", "tragico", "rescate", "rescataron", "atrapado", "electrocutado",
                    "desaparecido", "herido", "heridos"]),
    "clima": R.rx(["lluvia", "lluvias", "llueve", "llovio", "tormenta", "granizo", "helada", "heladas", "calor",
                   "temperatura", "pronostico", "alerta", "milimetros", "sequia", "inundacion", "inundaciones",
                   "anegamiento", "temporal", "viento", "tornado", "nino", "nina"]),
    "plaga": R.rx(["plaga", "tucura", "langosta", "chicharrita", "oruga", "chinche", "picudo", "aftosa", "brucelosis",
                   "gripe aviar", "influenza aviar", "garrapata", "mosca"]),
    "ganaderia": R.rx(["vaca", "vacas", "hacienda", "ganado", "ganaderia", "novillo", "novillos", "ternero", "terneros",
                       "carne", "tambo", "tambos", "leche", "lechero", "cerdo", "cerdos", "feedlot", "remate", "caballo",
                       "caballos", "oveja", "ovejas", "toro", "toros"]),
    "granos": R.rx(["soja", "maiz", "trigo", "girasol", "sorgo", "cebada", "siembra", "cosecha", "rinde", "rindes",
                    "cultivo", "cultivos", "lote", "lotes", "fertilizante", "semilla", "campana"]),
    "mercados": R.rx(["precio", "precios", "dolar", "chicago", "mercado", "exportacion", "exportaciones",
                      "retenciones", "cotizacion", "inflacion", "tasa", "credito", "impuesto", "arca"]),
    "maquinaria": R.rx(["maquinaria", "tractor", "tractores", "cosechadora", "sembradora", "pulverizadora",
                        "john deere", "drone", "drones", "robot", "tecnologia", "agtech"]),
    "empresa": R.rx(["empresa", "fabrica", "frigorifico", "planta", "despidos", "suspensiones", "cierre", "quiebra",
                     "cooperativa", "acopio", "pyme", "sueldos", "trabajadores", "parate"]),
    "animales": R.rx(["perro", "gato", "serpiente", "yarara", "puma", "zorro", "carpincho", "jabali", "ciervo",
                      "aguila", "lechuza", "abejas", "insolito", "curioso", "viral"]),
}


def temas(texto: str) -> list[str]:
    t = R.norm(texto)
    out = [k for k, r in TEMAS.items() if r.search(t)]
    return out or ["otro"]


def activo() -> bool:
    return DE.activo() and (os.environ.get("APRENDIZ_AGRO") or "1").strip() != "0"


# ─── De la memoria de agro a renglones ───────────────────────────────────────

def _ig(pub: dict) -> tuple[dict, bool]:
    """(el resultado de Instagram, si salió como reel de prueba) de un «publicado»."""
    pub = pub or {}
    for clave, prueba in (("instagram_prueba", True), ("instagram", False)):
        v = pub.get(clave)
        if isinstance(v, dict) and v.get("id"):
            return v, prueba
    return {}, False


def _fila(clave_id: str, prueba: bool, cuando: str, circuito: str, fuente: str, url: str, titular: str,
          texto: str, formato: str = "", con: str = "") -> dict:
    t = R.hora_ar(cuando)
    return {
        "url": url, "titular": (titular or "")[:140], "cuando": t.isoformat(timespec="seconds"),
        "circuito": circuito, "medio": fuente or R.medio_de(url), "temas": temas(texto),
        **dict(zip(("ambito", "ciudad"), R.ambito_y_ciudad(titular or "", texto or ""))),
        "hora": t.hour, "dia": R.tipo_dia(t), "prueba_ig": prueba, "formato_pub": formato, "con": con,
        "redes": {"ig": {"id": clave_id, "cuando": t.isoformat(timespec="seconds")}},
    }


def filas_de(mem: dict) -> list[dict]:
    """Los posteos de Instagram de una versión de estado/agro.json → renglones."""
    out = []
    for e in mem.get("elegidas") or []:                      # las noticias del feed (reel o carrusel)
        ig, prueba = _ig(e.get("publicado"))
        if not ig or not R.hora_ar(e.get("turno") or e.get("cuando")):
            continue
        sc = e.get("score") or {}
        texto = " ".join(str(x or "") for x in (e.get("titulo_original"), e.get("titular"), e.get("descripcion"),
                                               e.get("volanta"), sc.get("tema")))
        out.append(_fila(ig["id"], prueba, e.get("turno") or e["cuando"], "noticia", e.get("fuente") or "",
                         e.get("url") or "", e.get("titular") or "", texto, e.get("formato") or ""))
    for horario, h in (mem.get("historias") or {}).items():  # los virales del campo y los reels de prueba
        if h.get("bloque") not in ("viral", "prueba") or not h.get("items"):
            continue
        ig, prueba = _ig(h.get("publicado"))
        if not ig or not R.hora_ar(horario):
            continue
        it = h["items"][0]
        texto = " ".join(str(it.get(k) or "") for k in ("titulo_original", "titular"))
        out.append(_fila(ig["id"], prueba, horario, h["bloque"], it.get("fuente") or "", it.get("url") or "",
                         it.get("titular") or "", texto, "reel", it.get("con") or ""))
    return out


def cargar(ruta: Path | None = None) -> dict:
    return D.cargar(ruta or ARCHIVO)


def guardar(base: dict, ruta: Path | None = None) -> None:
    D.guardar(base, ruta or ARCHIVO)


def sumar(base: dict, filas) -> int:
    return D.sumar(base, filas)


def desde_memoria(base: dict, raiz: Path = RAIZ) -> int:
    try:
        mem = json.loads((raiz / MEMORIA).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return 0
    return sumar(base, filas_de(mem))


def desde_git(base: dict, raiz: Path = RAIZ) -> int:
    """La primera carga: todas las versiones de estado/agro.json (la memoria guarda solo 7 días). Se lee una versión
    por día (la última), así son pocas lecturas."""
    try:
        crudo = subprocess.run(["git", "log", "--format=%H %cI", "--", MEMORIA], cwd=raiz, capture_output=True,
                               text=True, timeout=120).stdout.split("\n")
    except Exception:  # noqa: BLE001
        return 0
    por_dia: dict = {}
    for linea in crudo:
        if " " in linea:
            h, fecha = linea.split(" ", 1)
            por_dia.setdefault(fecha[:10], h)               # git log va del más nuevo al más viejo
    n = 0
    for h in por_dia.values():
        try:
            mem = json.loads(subprocess.run(["git", "show", f"{h}:{MEMORIA}"], cwd=raiz, capture_output=True,
                                            timeout=60).stdout.decode("utf-8"))
        except Exception:  # noqa: BLE001
            continue
        n += sumar(base, filas_de(mem))
    return n


# 26/12/2026: agro aprende por PERSONAS ALCANZADAS y no por vistas. En un carrusel cada lámina suma una vista: por vistas
# el carrusel «ganaba» (187 contra 142 de un reel de prueba) y por personas pierde (91 contra 126).
METRICA = "reach"


def ajustar(base: dict, ahora: datetime | None = None) -> dict | None:
    """El modelo de Instagram de agro (personas alcanzadas a las 72 h), o None si hay pocos posteos medidos."""
    filas = list(base.get("reels", {}).values())
    for f in filas:                                          # el formato real, si ya se midió
        m = (f.get("redes", {}).get("ig") or {}).get("m") or {}
        if not m.get("formato") and f.get("formato_pub"):
            m.setdefault("formato", f["formato_pub"])
    m = M.ajustar(filas, "ig", ahora, METRICA)
    return m if m and m.get("filas", 0) >= MIN_FILAS else None


def cargar_modelo(ruta: Path | None = None) -> dict:
    return M.cargar(ruta or ARCHIVO_MODELO)


def guardar_modelo(modelo: dict, ruta: Path | None = None) -> None:
    M.guardar(modelo, ruta or ARCHIVO_MODELO)


# ─── Decidir ─────────────────────────────────────────────────────────────────
PUNTOS_POR_LOG = 12          # ×2,7 en las vistas sorteadas = 12 puntos (un portal más que cuenta el hecho son 10)
_cache: dict = {}


def modelo() -> dict | None:
    if "modelo" not in _cache:
        _cache["modelo"] = cargar_modelo().get("ig")
    m = _cache["modelo"]
    return m if m and m.get("filas", 0) >= MIN_FILAS and activo() else None


def sorteo(*partes) -> DE.Sorteo | None:
    m = modelo()
    if not m:
        return None
    clave = ("agro",) + partes
    if clave not in _cache:
        _cache[clave] = DE.Sorteo(m, DE._semilla(*clave))
    return _cache[clave]


def bonus(nota: dict, dia: str, para: str = "candidatas") -> tuple[float, list[str]]:
    """(puntos, razones) que suma o resta lo aprendido a una candidata de reel de prueba. (0, []) sin modelo.
    `para`: «candidatas» (los reels de prueba) o «feed» (las noticias del feed: otro sorteo del día)."""
    s = sorteo(dia, para)
    if s is None:
        return 0.0, []
    texto = f"{nota.get('titulo') or ''} {nota.get('resumen') or ''}"
    amb, ciudad = R.ambito_y_ciudad(nota.get("titulo") or "", nota.get("resumen") or "")
    partes = [f"medio={nota.get('fuente') or R.medio_de(nota.get('url') or '')}", f"ambito={amb}"]
    partes += [f"tema={t}" for t in temas(texto)]
    if ciudad:
        partes.append(f"ciudad={ciudad if ciudad in set(s.m.get('ciudades') or []) else 'otra'}")
    total = sum(s.efecto(p) for p in partes)
    mejores = sorted(partes, key=lambda p: -abs(s.efecto(p)))[:2]
    puntos = PUNTOS_POR_LOG * total
    return puntos, [f"aprendido {puntos:+.0f} (" + ", ".join(
        f"{p.split('=', 1)[1]} ×{math.exp(s.efecto(p)):.2f}" for p in mejores) + ")"]


# ─── El feed (21/12/2026) ────────────────────────────────────────────────────
# Pedido del editor («Sí, hacelo», sobre el informe del aprendiz del 21/12): hasta acá lo aprendido ordenaba solo los
# reels de prueba; el feed (las noticias de la grilla) seguía cargado de granos, mercados y Agrositio, lo que menos
# rinde (que «el carrusel rinde más» era por vistas; por personas, no: ver METRICA). Ahora la grilla suma lo aprendido del tema, el medio y el lugar de cada
# nota (con tope, para que ordene sin tapar el criterio editorial: el mínimo de puntaje se mira igual) y lo aprendido
# del formato al elegir reel o carrusel en el turno. AGRO_FEED_APRENDIDO=0 lo apaga (y APRENDIZ_AGRO=0, todo).
TOPE_FEED = 15


def feed_activo() -> bool:
    return activo() and (os.environ.get("AGRO_FEED_APRENDIDO") or "1").strip() != "0"


def bonus_feed(nota: dict, dia: str) -> tuple[float, list[str]]:
    """(puntos con tope ±TOPE_FEED, razones) para una noticia del feed. (0, []) sin modelo o apagado."""
    if not feed_activo():
        return 0.0, []
    puntos, razones = bonus(nota, dia, "feed")
    return max(-TOPE_FEED, min(TOPE_FEED, round(puntos, 1))), razones


def bono_formato(dia: str) -> dict:
    """{"reel": puntos, "carrusel": puntos} de lo aprendido del formato (vacío sin modelo o apagado)."""
    if not feed_activo():
        return {}
    s = sorteo(dia, "feed")
    if s is None:
        return {}
    efecto = {f: s.efecto(f"formato={f}") for f in ("reel", "carrusel")}
    medio = sum(efecto.values()) / len(efecto)           # centrado: lo que pesa es la diferencia entre los dos
    return {f: round(PUNTOS_POR_LOG * (v - medio), 1) for f, v in efecto.items()}


def horas_prueba(dia, lugares: list[tuple[int, int]], n: int, paso_min: int) -> list[tuple[int, int]] | None:
    """De los `lugares` posibles del día (hora, minuto), los `n` con mejor hora sorteada, separados por `paso_min`.
    None sin modelo (quedan los horarios fijos)."""
    s = sorteo(dia.isoformat(), "horas")
    if s is None or not lugares:
        return None
    # Una hora sin posteos medidos no arranca en ×1 (el promedio general) sino en el promedio de las horas medidas, con
    # su duda: si no, cualquier hora nueva le gana a las medidas (sus efectos están contra la base del modelo).
    efectos = s.m.get("efectos") or {}
    medidas = [e["mu"] for k, e in efectos.items() if k.startswith("hora=")]
    media = sum(medidas) / len(medidas) if medidas else 0.0
    rng = random.Random(DE._semilla("agro", dia.isoformat(), "horas sin dato"))
    sin_dato = {h: media + rng.gauss(0, M.PRIOR_SD["hora"]) for h in sorted({lg[0] for lg in lugares})
                if f"hora={h}" not in efectos}
    valor = {lg: sin_dato[lg[0]] if lg[0] in sin_dato else s.efecto(f"hora={lg[0]}") for lg in lugares}
    elegidos: list[tuple[int, int]] = []
    for lg in sorted(lugares, key=lambda x: (-valor[x], x)):
        if len(elegidos) >= n:
            break
        if all(abs((lg[0] * 60 + lg[1]) - (e[0] * 60 + e[1])) >= paso_min for e in elegidos):
            elegidos.append(lg)
    return sorted(elegidos)


# ─── El informe ──────────────────────────────────────────────────────────────

def informe(base: dict, mod: dict | None, ahora: datetime) -> tuple[str, str]:
    vistas = lambda f: M._vistas(f, "ig", METRICA)           # noqa: E731 — personas alcanzadas
    medidos = [f for f in base.get("reels", {}).values() if vistas(f) is not None]
    titulo = f"Lo que aprendió el sistema de @diarioyradioagro ({ahora:%d/%m/%Y})"
    L = [f"# {titulo}", ""]
    if not mod:
        L += [f"Todavía hay pocos posteos medidos ({len(medidos)}; hacen falta {MIN_FILAS}). Sigue con las reglas de "
              "siempre."]
        return titulo, "\n".join(L)
    L += [f"Aprendió de **{mod['filas']} posteos de Instagram** de agro medidos a las 72 h (mediana "
          f"{mod['mediana_vistas']:,.0f} personas alcanzadas).".replace(",", "."),
          "«Rinde ×1,50» = a igualdad de todo lo demás, ese rasgo llega a 50 % más personas que el promedio. «Con dudas» = "
          "hay pocos posteos y lo va a seguir probando.", ""]
    semana = (ahora - timedelta(days=7)).isoformat()
    for nombre, cond in (("Reels de prueba", lambda f: f.get("prueba_ig")), ("Feed", lambda f: not f.get("prueba_ig"))):
        recientes = sorted((f for f in medidos if f["cuando"] >= semana and cond(f)), key=lambda f: -vistas(f))
        if recientes:
            L += [f"## {nombre}: los 5 mejores de la última semana", ""]
            L += [f"- **{vistas(f):,.0f} personas** — {f['titular']} ({f['medio']}, {', '.join(f['temas'])}, "
                  f"{R.hora_ar(f['cuando']):%d/%m %H:%M})".replace(",", ".", 1) for f in recientes[:5]] + [""]
    from aprendiz import run as RUN
    L += RUN._seccion(mod, "tema", "Temas", 3, 16)
    L += RUN._seccion(mod, "circuito", "Qué tipo de posteo", 3)
    L += RUN._seccion(mod, "formato", "Formato", 3)
    L += RUN._seccion(mod, "prueba_ig", "¿Reel de prueba? (True = de prueba, False = al feed)", 3)
    L += RUN._seccion(mod, "hora", "Horas de publicación", 1, 24)
    L += RUN._seccion(mod, "medio", "Medios", 4, 14)
    L += RUN._seccion(mod, "ambito", "Lugar del hecho", 3)
    L += RUN._seccion(mod, "dia", "Día", 3)
    pend, mejores = RUN.seguidores_por_reel(base)
    if pend:
        L += ["## Seguidores", "", f"Cada 1.000 vistas trajeron unos **{pend:.2f} seguidores** (estimado con los "
              "seguidores nuevos de cada día). Los que más trajeron:", ""]
        L += [f"- ~{s:.1f} — {f['titular']} ({f['medio']})" for f, s in mejores] + [""]
    try:
        from agro import prueba as PR
        hs = PR.horas_del_dia(ahora.date(), guardar=False)
        L += ["## Reels de prueba de hoy (sorteo del día)", "", "- " + ", ".join(f"{h:02d}:{m:02d}" for h, m in hs), ""]
    except Exception:  # noqa: BLE001
        pass
    L += ["Cómo decide: en cada corrida sortea cada efecto cerca de lo medido y con la dispersión de su duda. Lo que "
          "anda bien sale casi siempre; lo poco probado a veces sale arriba y se prueba. Nunca saltea los filtros (solo "
          "del campo, video o foto original, control del video, competencia de Chivilcoy). APRENDIZ_AGRO=0 lo apaga."]
    return titulo, "\n".join(L)


def correr(ahora: datetime, simular: bool = False, medir: bool = True, con_informe: bool = False, log=print) -> dict:
    """La corrida diaria de agro (la llama aprendiz/run.py): suma, mide, aprende y (los lunes) informa."""
    from agro import publicar as PUB
    base = cargar()
    if not base.get("cargado_de_git"):
        log(f"Agro, primera carga: historia de git → {desde_git(base)} posteos")
        base["cargado_de_git"] = ahora.isoformat(timespec="seconds")
    log(f"Agro, posteos nuevos de la memoria: {desde_memoria(base)} (total {len(base['reels'])})")
    if medir:
        try:
            cred = PUB.credenciales()
        except Exception as e:  # noqa: BLE001
            cred = None
            log(f"Agro: sin credenciales ({e}); no se mide")
        if cred:
            log(f"Agro Instagram: {D.medir_instagram(base, cred['INSTAGRAM_ACCESS_TOKEN'], ahora, recientes_primero=True)}")
            log(f"Agro seguidores (días): {D.medir_seguidores(base, cred['INSTAGRAM_USER_ID'], cred['INSTAGRAM_ACCESS_TOKEN'])}")
    mod = ajustar(base, ahora)
    if mod:
        log(f"Modelo agro: {mod['filas']} posteos, R² {mod['r2']}, mediana {mod['mediana_vistas']:.0f} personas")
    if not simular:
        guardar(base)
        if mod:
            guardar_modelo({"ig": mod})
        _cache.clear()
    salida = {"base": base, "modelo": mod}
    if con_informe or simular:
        if simular:
            _cache["modelo"] = mod
        salida["informe"] = informe(base, mod, ahora)
    return salida
