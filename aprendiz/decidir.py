# -*- coding: utf-8 -*-
"""Lo que el aprendiz DECIDE en cada corrida de reels de prueba: qué notas van primero y a qué hora sale cada una.

Muestreo de Thompson: en cada corrida se sortea un valor para cada efecto del modelo, cerca de lo medido
(mu) y con la dispersión de la duda (sd). Lo que funciona bien y está muy probado sale casi siempre arriba;
lo poco probado a veces sale arriba por suerte y se prueba. Así aprende solo sin dejar de aprovechar lo
que ya sabe. Lo que nunca se vio (un medio nuevo, una hora nueva) se sortea con la duda de fábrica.

El sorteo usa una semilla del día (y del grupo): las dos corridas del mismo día ven el mismo sorteo para las
horas de YouTube, y una corrida que se repite decide lo mismo.

Límites que el aprendiz NO puede cruzar (los pone el código, no lo aprendido):
- solo reordena las candidatas que ya pasaron todos los filtros (video propio, control del video, nada de la
  competencia de Chivilcoy, zona permitida); no agrega ni saca notas;
- las horas de Instagram quedan dentro de la ventana de cada corrida (VENTANAS_IG) y con el paso mínimo;
- las de YouTube, dentro de VENTANA_YT.
APRENDIZ=0 lo apaga entero (vuelven las reglas a mano). APRENDIZ_HORAS=0 apaga solo las horas.
"""
from __future__ import annotations

import hashlib
import math
import os
import random
from datetime import datetime, timedelta

from aprendiz import modelo as M
from aprendiz import rasgos as R

PUNTOS_POR_LOG = 25          # 1 unidad de log (×2,7 vistas) = 25 puntos del orden de candidatas
# Hasta dónde puede mover las horas de Instagram cada corrida (la corrida arranca antes: cron-job.org 15:35 y
# 19:45). La de la tarde termina a las 19:15 para no pisarse con la de las 19:45 en la fila de GitHub; la de la
# noche, a las 21:55, para dejarles lugar a los extra de la noche (solo YouTube y Facebook, hasta las 22:58).
# 14/12/2026 (informe: las 22 rinden ×1,52 y las 20/21 ×1,22/×1,16): la de la noche llega hasta las 22:45, 15 min
# antes de la zona de las 23. Los extra de la noche que ya no entran antes de las 22:58 salen solo como Short.
VENTANAS_IG = {"tarde": ("16:00", "19:15"), "policiales": ("20:00", "22:45")}
# 11/12/2026: en el canal, semana por semana, los Shorts de las 12 a las 20 h sacaron ~30 vistas y los de las 21 a la
# 01 h entre 200 y 1.800: la ventana arranca a las 20 y cruza la medianoche hasta las 00:50.
VENTANA_YT = ("20:00", "00:50")
PASO_GRILLA_MIN = 5

_cache: dict = {}


def activo() -> bool:
    return (os.environ.get("APRENDIZ") or "1").strip() != "0"


def horas_activas() -> bool:
    return activo() and (os.environ.get("APRENDIZ_HORAS") or "1").strip() != "0"


def modelos() -> dict:
    if "modelos" not in _cache:
        _cache["modelos"] = M.cargar()
    return _cache["modelos"]


def modelo(red: str) -> dict | None:
    m = modelos().get(red)
    return m if m and m.get("filas", 0) >= M.MIN_FILAS else None


def _semilla(*partes) -> int:
    return int(hashlib.sha1("|".join(str(p) for p in partes).encode()).hexdigest()[:12], 16)


class Sorteo:
    """Un sorteo de Thompson de un modelo: TODOS los efectos juntos (μ + L·z, con la covarianza del modelo), así
    las dudas que van de la mano se sortean de la mano. Lo que el modelo no conoce se sortea aparte, con la
    duda de fábrica."""

    def __init__(self, m: dict, semilla: int):
        self.m, self.rng, self.valores = m, random.Random(semilla), {}
        orden, mu, chol = m.get("orden") or [], m.get("mu") or [], m.get("chol") or []
        if orden and len(mu) == len(orden) == len(chol):
            z = [self.rng.gauss(0, 1) for _ in orden]
            for i, nombre in enumerate(orden):
                fila = chol[i]
                self.valores[nombre] = mu[i] + sum(fila[j] * z[j] for j in range(len(fila)))

    def efecto(self, nombre: str) -> float:
        if nombre not in self.valores:
            e = (self.m.get("efectos") or {}).get(nombre)
            if e:                                   # modelo viejo sin covarianza: cada uno por su lado
                mu, sd = e["mu"], e["sd"]
            else:                                   # nunca visto: la duda de fábrica
                mu, sd = 0.0, M.PRIOR_SD.get(nombre.split("=")[0], 0.5)
            self.valores[nombre] = self.rng.gauss(mu, sd)
        return self.valores[nombre]


def sorteo(red: str, *partes) -> Sorteo | None:
    m = modelo(red)
    if not m or not activo():
        return None
    clave = (red,) + partes
    if clave not in _cache:
        _cache[clave] = Sorteo(m, _semilla(*clave))
    return _cache[clave]


# ─── Qué nota va primero ─────────────────────────────────────────────────────

def rasgos_candidata(c: dict, medio: str) -> dict:
    texto = f"{c.get('titulo') or ''} {c.get('resumen') or ''} {(c.get('cuerpo') or '')[:800]}"
    return R.rasgos(circuito="nacional", medio=medio, texto_lugar=[c.get("titulo") or "", c.get("resumen") or "",
                    (c.get("cuerpo") or "")[:800]], texto_tema=texto, cuando=None, prueba_ig=True)


def bonus(c: dict, medio: str, dia: str, grupo: str) -> tuple[float, list[str]]:
    """(puntos, razones) que suma o resta lo aprendido para esta candidata. (0, []) sin modelo."""
    s = sorteo("ig", dia, grupo, "candidatas")
    if s is None:
        return 0.0, []
    r = rasgos_candidata(c, medio)
    m = s.m
    ciudad = r["ciudad"] if r["ciudad"] in set(m.get("ciudades") or []) else ("otra" if r["ciudad"] else "")
    partes = [f"medio={r['medio']}", f"ambito={r['ambito']}"] + [f"tema={t}" for t in r["temas"]]
    if ciudad:
        partes.append(f"ciudad={ciudad}")
    total = sum(s.efecto(p) for p in partes)
    puntos = PUNTOS_POR_LOG * total
    mejores = sorted(partes, key=lambda p: -abs(s.efecto(p)))[:2]
    razones = [f"aprendido {puntos:+.0f} ({', '.join(f'{p.split(chr(61))[1]} ×{math.exp(s.efecto(p)):.2f}' for p in mejores)})"]
    return puntos, razones


def peso_reglas() -> float:
    """Cuánto pesan las reglas a mano (GANCHOS, MEDIO_RINDE) al lado de lo aprendido: 1 sin modelo, y bajan
    hasta 0,3 a medida que hay más reels nacionales medidos (el modelo ya aprendió esos mismos rasgos)."""
    m = modelo("ig")
    if not m or not activo():
        return 1.0
    n = (m.get("efectos") or {}).get("circuito=nacional", {}).get("n", 0)
    return max(0.3, 1 - n / 300)


# ─── A qué hora ───────────────────────────────────────────────────────────────

def _a_las(dia, hhmm: str) -> datetime:
    return datetime.combine(dia, datetime.strptime(hhmm, "%H:%M").time(), R.TZ_AR)


def _elegir(s: Sorteo, desde: datetime, hasta: datetime, n: int, paso_min: int) -> list[datetime]:
    """Los `n` momentos de la ventana con mejor efecto sorteado, separados por `paso_min` como mínimo."""
    grilla, t = [], desde
    while t <= hasta:
        grilla.append(t)
        t += timedelta(minutes=PASO_GRILLA_MIN)
    valor = {g: s.efecto(f"hora={g.hour}") for g in grilla}
    elegidas: list[datetime] = []
    for g in sorted(grilla, key=lambda g: (-valor[g], g)):
        if len(elegidas) >= n:
            break
        if all(abs((g - e).total_seconds()) >= paso_min * 60 for e in elegidas):
            elegidas.append(g)
    return sorted(elegidas)


def horas_ig(grupo: str, ahora: datetime, n: int, paso_min: int) -> list[datetime] | None:
    """Las horas de los `n` reels de Instagram de esta corrida, o None (que decidan las reglas de siempre)."""
    if not horas_activas() or grupo not in VENTANAS_IG or n <= 0:
        return None
    s = sorteo("ig", ahora.date().isoformat(), grupo, "horas")
    if s is None:
        return None
    a, b = VENTANAS_IG[grupo]
    desde, hasta = max(_a_las(ahora.date(), a), ahora), _a_las(ahora.date(), b)
    if hasta <= desde:
        return None
    return _elegir(s, desde, hasta, n, paso_min)


def horas_yt(dia, n: int, paso_min: int) -> list[datetime] | None:
    """Las horas del día para los Shorts de prueba (la k-ésima es la del Short k), o None."""
    if not horas_activas():
        return None
    s = sorteo("yt", dia.isoformat(), "shorts")
    if s is None:
        return None
    a, b = VENTANA_YT
    desde, hasta = _a_las(dia, a), _a_las(dia, b)
    if hasta <= desde:  # la ventana cruza la medianoche
        hasta += timedelta(days=1)
    lugares = [k for k in LUGARES_MANANA_YT[:manana_yt()] if k < n]
    noche = _elegir(s, desde, hasta, n - len(lugares), paso_min)
    if not lugares:
        return noche
    # Los Shorts de la mañana salen al día siguiente, desde las MANANA_YT, cada `paso_min`.
    manana = [_a_las(dia + timedelta(days=1), MANANA_YT) + timedelta(minutes=paso_min * i) for i in range(len(lugares))]
    salida = list(noche)
    for k, t in zip(lugares, manana):
        salida.insert(k, t)
    return salida


# 14/12/2026 (informe del aprendiz: en YouTube las 9 de la mañana rinden ×1,81 en 65 Shorts, contra ×0,35-0,55 del
# resto del día; eran de la zona, de fines de septiembre y octubre): prueba de 2 Shorts por día a la mañana siguiente.
# Van en los lugares 2 y 5 de la fila del día, así hay uno de la corrida de la tarde y otro de la noche.
# 29/12/2026: no rindió (mediana de 21 vistas en 18 Shorts, contra 250 a las 21 y 484 a las 22): vuelven todos a
# la noche. NAC_PRUEBA_YT_MANANA=2 la prende de nuevo.
MANANA_YT = "09:00"
LUGARES_MANANA_YT = (2, 5)


def manana_yt() -> int:
    try:
        return max(0, min(len(LUGARES_MANANA_YT), int((os.environ.get("NAC_PRUEBA_YT_MANANA") or "0").strip())))
    except ValueError:
        return 0
