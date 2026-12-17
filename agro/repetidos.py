# -*- coding: utf-8 -*-
"""UN HECHO, UNA VEZ en toda la cuenta de @diarioyradioagro (16/12/2026).

Las noticias de la grilla, los virales del campo y los reels de prueba eligen cada uno por su lado y solo se comparaban
por la URL: el mismo hecho contado por otro medio volvía a salir. Del 7 al 15/12 pasó en unos 13 de 128 posteos («trigo:
25,8 millones de toneladas», cinco veces en tres días). Ahora los tres miran lo que YA salió en la cuenta, sin importar
por dónde, con el mismo control de agro/dedup.py (palabras, el mismo dato y, si hay duda, la IA).

AGRO_REPETIDOS=0 lo apaga.
"""
from __future__ import annotations

import hashlib
import os
from datetime import datetime, timedelta

DIAS = 3
BLOQUES = ("viral", "prueba")


def activo() -> bool:
    return (os.environ.get("AGRO_REPETIDOS") or "1").strip() != "0"


def _id(url: str) -> str:
    return hashlib.sha1((url or "").encode("utf-8")).hexdigest()[:12]


def de_virales(mem: dict, ahora: datetime, dias: int = DIAS) -> list:
    """Lo que salió por los virales y los reels de prueba, en el formato de agro/dedup.agrupar. Con el título del medio
    y el nuestro: el dato que se repite a veces está en uno solo de los dos."""
    if not activo():
        return []
    limite = (ahora - timedelta(days=dias)).isoformat()
    salida = []
    for cuando, h in (mem.get("historias") or {}).items():
        if cuando < limite or h.get("bloque") not in BLOQUES or (h.get("publicado") or {}).get("omitido"):
            continue
        for i in h.get("items") or []:
            salida.append({"id": _id(i.get("url") or i.get("titular") or ""),
                           "titulo": i.get("titulo_original") or i.get("titular") or "",
                           "descripcion": f"{i.get('titular') or ''}. {i.get('resumen') or ''}",
                           "fuente": i.get("fuente") or "", "url": i.get("url") or ""})
    return salida


def de_noticias(mem: dict, ahora: datetime, dias: int = DIAS) -> list:
    """Lo mismo, con las noticias elegidas para la grilla."""
    limite = (ahora - timedelta(days=dias)).isoformat()
    return [{"id": p["id"], "titulo": p.get("titulo_original") or p.get("titular") or "",
             "descripcion": f"{p.get('titular') or ''}. {p.get('descripcion') or ''}",
             "fuente": p.get("fuente") or "", "url": p.get("url") or ""}
            for p in mem.get("elegidas") or [] if p.get("cuando", "") >= limite and p.get("formato") != "clima"]


def sin_repetir(cands: list, mem: dict, ahora: datetime, redactar=None, usar_ia: bool = True, log=print) -> list:
    """Las candidatas de virales o de prueba que no cuentan algo que ya salió en la cuenta, en el mismo orden."""
    if not activo() or not cands:
        return cands
    from agro import dedup as DD
    previas = de_noticias(mem, ahora) + de_virales(mem, ahora)
    if not previas:
        return cands
    nuevas = [{"id": _id(c["url"]), "titulo": c.get("titulo") or "", "descripcion": c.get("resumen") or "",
               "url": c["url"]} for c in cands]
    r = DD.agrupar(nuevas, previas, redactar=redactar, usar_ia=usar_ia)
    if r["ia"] not in (True, None):
        log(f"   repetidas: la IA no contestó ({r['ia']}); quedan las que se ven por las palabras")
    salida = []
    for c, n in zip(cands, nuevas):
        ya = r["repetidas"].get(n["id"])
        if ya:
            log(f"   ya salió: «{n['titulo'][:60]}» = «{ya['titulo'][:60]}»")
        else:
            salida.append(c)
    return salida
