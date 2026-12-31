# -*- coding: utf-8 -*-
"""LA JUNTADA DE LA TARDE (31/12/2026, pedido del editor): anota las notas de los medios de la zona a las 18, sin publicar.

La corrida de policiales busca una sola vez, a las 23:30, y elige las 5 mejores del día. Casi todos los medios dejan
más de 24 horas de notas en su listado, pero algunos no: ese día el de Chacabuco en Red cubría 6 horas y el de Diario
Tiempo Digital, 8. Lo que publicaron a la mañana, a las 23:30 ya no figura.

A las 18 (.github/workflows/juntada.yml) el scraper mira los mismos medios con los mismos filtros y deja los LINKS en
estado/juntada.json. No arma nada, no publica nada y no usa IA. A las 23:30 `sumar` agrega las que ya no figuran en
ningún listado y siguen el camino de todas: se vuelve a abrir la nota (si el medio la borró, no va), se controla la
fecha y compiten por puntaje. La elección se sigue haciendo a las 23:30.

El repo es público: se guarda el link, el título, la fecha y el medio; nunca el texto (Ley 11.723).
JUNTADA=0 la ignora a las 23:30.
"""
import json
import os

RUTA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "estado", "juntada.json")
CAMPOS = ("url", "titulo", "publicado", "imagen", "video", "audio", "via_listado", "seccion_confiable", "localidad_medio",
          "medio", "dominio", "score_keywords", "aciertos")


def activa() -> bool:
    return (os.environ.get("JUNTADA") or "1").strip() != "0"


def _clave(n: dict) -> str:
    return (n.get("url") or "").rstrip("/")


def leer(dia: str, ruta: str = None) -> list:
    """Las notas juntadas ese día; [] si no hubo juntada, si es la de otro día o si el archivo está roto."""
    try:
        with open(ruta or RUTA, encoding="utf-8") as f:
            d = json.load(f)
        return [n for n in d.get("notas") or [] if _clave(n)] if d.get("dia") == dia else []
    except (OSError, ValueError, AttributeError):
        return []


def guardar(notas: list, dia: str, cuando: str, ruta: str = None) -> int:
    """Deja las de esta juntada, más las que ya hubiera del mismo día. Devuelve cuántas quedaron."""
    todas = {_clave(n): n for n in leer(dia, ruta)}
    for n in notas:
        if _clave(n):
            todas[_clave(n)] = {k: n[k] for k in CAMPOS if n.get(k) not in (None, "", [])}
    ruta = ruta or RUTA
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump({"dia": dia, "cuando": cuando, "notas": list(todas.values())}, f, ensure_ascii=False, indent=2)
    return len(todas)


def sumar(candidatas: list, dia: str, ruta: str = None) -> list:
    """Las juntadas que no están entre las candidatas de ahora."""
    if not activa():
        return []
    ya = {_clave(n) for n in candidatas}
    return [dict(n, de_la_juntada=True) for n in leer(dia, ruta) if _clave(n) not in ya]
