# -*- coding: utf-8 -*-
"""El MODELO: cuánto suma o resta cada rasgo a las vistas de un reel, con cuánta seguridad.

Es una regresión lineal bayesiana sobre log(1 + vistas a las 72 h). Cada rasgo (un medio, un tema, una ciudad,
una hora, un tipo de día) tiene un EFECTO: cuántas veces multiplica las vistas frente a un reel promedio. Se
estiman todos juntos, así que el efecto de una hora no se confunde con el de los temas que suelen salir a esa
hora (y viceversa).

Por qué bayesiana y no un promedio por grupo:
- Cada efecto arranca en 0 (multiplica ×1) con una «incertidumbre de fábrica» (PRIOR_SD). Con pocos reels de
  una ciudad, su efecto queda cerca de 1 y con mucha duda; con muchos, manda lo medido. Un solo reel que
  explotó en Bragado no convierte a Bragado en la mejor ciudad.
- La duda queda medida (sd), y eso es lo que usa decidir.py para EXPLORAR: con muestreo de Thompson, lo poco
  probado a veces sale sorteado arriba y se prueba; lo que se probó mucho y anda mal deja de salir.

Dos modelos: Instagram (las vistas de los reels de prueba) y YouTube (las de los Shorts), porque la mejor hora
de una red no es la de la otra.
"""
from __future__ import annotations

import json
import math
from datetime import datetime
from pathlib import Path

import numpy as np

from aprendiz import rasgos as R

RAIZ = Path(__file__).resolve().parent.parent
ARCHIVO = RAIZ / "estado" / "aprendiz_modelo.json"

# Cuánto puede alejarse cada grupo de efectos de ×1 sin datos (en logaritmo: 0,5 ≈ ×1,65).
PRIOR_SD = {"circuito": 1.0, "prueba_ig": 1.0, "formato": 1.0, "medio": 0.6, "tema": 0.5, "ambito": 0.6, "ciudad": 0.4,
            "hora": 0.5, "dia": 0.3, "semana": 0.15}
CIUDAD_MIN = 3          # ciudades con menos reels van todas juntas a «otra»
MIN_FILAS = 60          # con menos reels medidos no se decide nada: se sigue con las reglas de siempre


CREDITO_EN_TEXTO_DESDE = "2026-12-21T15:23"


def frenado_por_el_texto(fila: dict) -> bool:
    """30/12/2026: los reels de prueba nacionales con «Fuente / Video: medio» en el texto se quedaron en ~130 vistas
    (reels/credito_video.py). Eso no dice nada del medio, el tema ni la hora: en Instagram no se cuentan. Los que
    llevan el crédito en el video sí."""
    return (fila.get("circuito") == "nacional" and bool(fila.get("prueba_ig"))
            and (fila.get("cuando") or "") >= CREDITO_EN_TEXTO_DESDE and fila.get("credito") != "video")


def _vistas(fila: dict, red: str, metrica: str = "views"):
    """El número final de un posteo. `metrica`: «views» (el diario) o «reach» (agro, desde el 26/12/2026)."""
    m = (fila.get("redes", {}).get(red) or {}).get("m") or {}
    v = m.get(metrica)
    return v if isinstance(v, (int, float)) and not m.get("error") else None


def _hora(fila: dict, red: str):
    t = R.hora_ar((fila.get("redes", {}).get(red) or {}).get("cuando") or fila.get("cuando"))
    return t


def nombres_de(fila: dict, red: str, ciudades_ok: set, t0: datetime) -> dict:
    """{nombre_de_rasgo: valor} de un renglón (los one-hot valen 1; la tendencia, las semanas)."""
    t = _hora(fila, red)
    x = {f"circuito={fila.get('circuito')}": 1, f"medio={fila.get('medio')}": 1,
         f"ambito={fila.get('ambito')}": 1}
    if red == "ig":
        x[f"prueba_ig={bool(fila.get('prueba_ig'))}"] = 1
        # 11/12/2026: los policiales de la zona salen como carrusel desde el 18/11 (las vistas no son comparables)
        x[f"formato={((fila.get('redes', {}).get('ig') or {}).get('m') or {}).get('formato') or 'reel'}"] = 1
    for tema in fila.get("temas") or ["otro"]:
        x[f"tema={tema}"] = 1
    ciudad = fila.get("ciudad") or ""
    if ciudad:
        x[f"ciudad={ciudad if ciudad in ciudades_ok else 'otra'}"] = 1
    if t:
        x[f"hora={t.hour}"] = 1
        x[f"dia={R.tipo_dia(t)}"] = 1
        x["semana"] = (t - t0).days / 7
    return x


def _grupo(nombre: str) -> str:
    return nombre.split("=")[0]


def ajustar(filas: list[dict], red: str, ahora: datetime | None = None, metrica: str = "views") -> dict | None:
    """Ajusta el modelo de una red con los renglones que ya tienen su número final. None si hay pocos."""
    medidas = [(f, _vistas(f, red, metrica)) for f in filas if not (red == "ig" and frenado_por_el_texto(f))]
    medidas = [(f, v) for f, v in medidas if v is not None]
    if len(medidas) < MIN_FILAS:
        return None
    from collections import Counter
    cuenta = Counter(f.get("ciudad") for f, _ in medidas if f.get("ciudad"))
    ciudades_ok = {c for c, n in cuenta.items() if n >= CIUDAD_MIN}
    t0 = min(_hora(f, red) for f, _ in medidas if _hora(f, red))
    xs = [nombres_de(f, red, ciudades_ok, t0) for f, _ in medidas]
    nombres = sorted({k for x in xs for k in x})
    idx = {k: i for i, k in enumerate(nombres)}
    X = np.zeros((len(xs), len(nombres) + 1))
    X[:, -1] = 1.0                                   # el promedio general (sin penalizar)
    for i, x in enumerate(xs):
        for k, v in x.items():
            X[i, idx[k]] = v
    y = np.log1p(np.array([v for _, v in medidas], dtype=float))
    prec = np.array([1 / PRIOR_SD.get(_grupo(k), 0.5) ** 2 for k in nombres] + [1e-6])
    sigma2 = float(np.var(y)) or 1.0
    for _ in range(4):                               # ruido y coeficientes, alternados hasta estabilizar
        A = X.T @ X / sigma2 + np.diag(prec)
        cov = np.linalg.inv(A)
        mu = cov @ X.T @ y / sigma2
        resid = y - X @ mu
        sigma2 = max(0.05, float(resid @ resid) / max(1, len(y) - min(len(y) // 2, len(nombres))))
    # Los efectos de un mismo grupo (los 4 medios, las horas) se mueven juntos con el promedio general: lo que
    # importa es cuánto rinde cada uno FRENTE A SU GRUPO. «rel» y «sd» son eso (el contraste con el promedio del
    # grupo y su duda); para sortear se guarda la covarianza entera (en Cholesky) y así el sorteo respeta que,
    # si un medio sube, los otros bajan.
    grupos: dict = {}
    for i, k in enumerate(nombres):
        grupos.setdefault(_grupo(k), []).append(i)
    n_por = (X[:, :-1] != 0).sum(axis=0)
    efectos = {}
    for g, idxs in grupos.items():
        for i in idxs:
            c = np.zeros(len(mu))
            c[i] = 1.0
            if len(idxs) > 1:
                c[idxs] -= 1.0 / len(idxs)
            efectos[nombres[i]] = {"mu": round(float(mu[i]), 4), "rel": round(float(c @ mu), 4),
                                   "sd": round(float(np.sqrt(max(0.0, c @ cov @ c))), 4), "n": int(n_por[i])}
    L = np.linalg.cholesky(cov + np.eye(len(mu)) * 1e-9)
    pred = X @ mu
    r2 = 1 - float(((y - pred) ** 2).sum()) / max(1e-9, float(((y - y.mean()) ** 2).sum()))
    return {"red": red, "metrica": metrica, "filas": len(y), "base": round(float(mu[-1]), 4), "ruido_sd": round(math.sqrt(sigma2), 4),
            "r2": round(r2, 3), "t0": t0.isoformat(timespec="seconds"), "ciudades": sorted(ciudades_ok),
            "mediana_vistas": float(np.median(np.expm1(y))), "efectos": efectos,
            "orden": nombres + ["(base)"], "mu": [round(float(v), 5) for v in mu],
            "chol": [[round(float(v), 5) for v in fila[: i + 1]] for i, fila in enumerate(L)],
            "ajustado": (ahora or datetime.now(R.TZ_AR)).isoformat(timespec="seconds")}


def guardar(modelos: dict, ruta: Path | None = None) -> None:
    ruta = ruta or ARCHIVO
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(modelos, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")


def cargar(ruta: Path | None = None) -> dict:
    try:
        return json.loads((ruta or ARCHIVO).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def tabla(modelo: dict, grupo: str, minimo_n: int = 1) -> list[tuple]:
    """[(valor, ×factor frente al promedio del grupo, sd, n)] de un grupo, de mejor a peor."""
    out = []
    for k, e in (modelo.get("efectos") or {}).items():
        if _grupo(k) == grupo and e["n"] >= minimo_n:
            out.append((k.split("=", 1)[1], math.exp(e.get("rel", e["mu"])), e["sd"], e["n"]))
    return sorted(out, key=lambda r: -r[1])
