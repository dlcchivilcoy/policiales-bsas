"""Más de un medio por localidad (21/12/2026): la foto de los RSS sin imagen y el medio dominante."""
import os
import sys
import time
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.pop("POL_MEDIO_DOMINANTE", None)

from reels import flujo as F
from scraper import run as RUN

BIEN, MAL = [], []


def chequear(nombre, condicion):
    (BIEN if condicion else MAL).append(nombre)
    print(("OK " if condicion else "MAL") + " " + nombre)


AHORA = time.time()
HECHOS = {f"https://www.chacabuquero.com.ar/2026/12/n{i}.html": {"localidad": "Chacabuco", "cuando": AHORA - 3600}
          for i in range(8)}
HECHOS.update({"https://www.diariodemocracia.com/policiales/1-a": {"localidad": "Chacabuco", "cuando": AHORA - 3600},
               "https://lobos24.com.ar/a": {"localidad": "Lobos", "cuando": AHORA - 3600},
               "https://lobos24.com.ar/b": {"localidad": "Lobos", "cuando": AHORA - 3600},
               "https://lobos24.com.ar/c": {"localidad": "Lobos", "cuando": AHORA - 3600},
               "https://lobos24.com.ar/d": {"localidad": "Lobos", "cuando": AHORA - 3600},
               "https://www.chacabuquero.com.ar/vieja.html": {"localidad": "Junín", "cuando": AHORA - 20 * 86400}})
dom = F.medios_dominantes(HECHOS, AHORA)
chequear("el Chacabuquero es dominante en Chacabuco (8 de 9)", ("chacabuco", "chacabuquero.com.ar") in dom)
chequear("Lobos24 también, pero no castiga si no hay otro medio en la tanda", ("lobos", "lobos24.com.ar") in dom)
chequear("lo de hace más de 7 días no cuenta", not any(d[0] == "junín" for d in dom))

def nota(url, medio_dom, loc, titulo, tipo="robo"):
    return {"url": url, "dominio": medio_dom, "localidad": loc, "localidad_medio": loc, "titulo": titulo,
            "imagen": "x.jpg", "tipo": tipo, "gravedad": "media", "score_keywords": 12}

chaca = nota("https://www.chacabuquero.com.ar/2026/12/choque.html", "chacabuquero.com.ar", "Chacabuco",
             "Robaron en la madrugada de Chacabuco")          # el mismo tipo de hecho: entre distintos manda la escala (31/12)
red = nota("https://chacabucoenred.com/le-robaron-la-moto/", "chacabucoenred.com", "Chacabuco",
           "Le robaron la moto a un vecino")
lobos = nota("https://lobos24.com.ar/robo", "lobos24.com.ar", "Lobos", "Robo en una casa de Lobos")
with mock.patch.object(F.LD, "_cargar", return_value=HECHOS), mock.patch.object(F.time, "time", return_value=AHORA):
    el = F.elegir([chaca, red, lobos], 2)
    chequear("en Chacabuco va primero el otro medio", el[0]["dominio"] == "chacabucoenred.com" or
             el[1]["dominio"] == "chacabucoenred.com")
    chequear("una por localidad: el Chacabuquero no entra en la primera vuelta",
             [n["dominio"] for n in el].count("chacabuquero.com.ar") == 0)
    chequear("Lobos (un solo medio) entra igual", any(n["dominio"] == "lobos24.com.ar" for n in el))
    el2 = F.elegir([chaca, lobos], 2)
    chequear("sin otro medio de Chacabuco, el Chacabuquero sale igual",
             any(n["dominio"] == "chacabuquero.com.ar" for n in el2))
    grave = dict(chaca, tipo="homicidio", gravedad="alta", video="v.mp4", victimas=1)
    chequear("un hecho mucho más fuerte del Chacabuquero le gana igual",
             F.elegir([grave, red], 1)[0]["dominio"] == "chacabuquero.com.ar")
    os.environ["POL_MEDIO_DOMINANTE"] = "0"
    chequear("POL_MEDIO_DOMINANTE=0 lo apaga", F.medios_dominantes() == set())
    os.environ.pop("POL_MEDIO_DOMINANTE")

# La foto de los RSS que no la traen: se abre la nota.
DET = {"ok": True, "cuerpo": "Cuerpo largo", "publicado": "2026-12-21T15:19:08+00:00",
       "imagen": "https://assets.chacabucoenred.com/foto.jpg", "video": None, "audio": None}
with mock.patch.object(RUN.fetch, "detalle", return_value=DET) as det:
    n = RUN.completar_detalle({"url": "https://chacabucoenred.com/x/", "copete": "Copete",
                               "publicado": "2026-12-21T15:19:00+00:00"})
    chequear("RSS sin foto: se abre la nota y toma la foto", n.get("imagen", "").endswith("foto.jpg")
             and det.called)
    chequear("la fecha del RSS se respeta", n["publicado"] == "2026-12-21T15:19:00+00:00")
with mock.patch.object(RUN.fetch, "detalle", return_value=DET) as det:
    RUN.completar_detalle({"url": "https://a/x", "copete": "C", "publicado": "2026", "imagen": "y.jpg"})
    chequear("RSS con foto: no se baja la nota (como antes)", not det.called)

print(f"\n--- {len(BIEN)}/{len(BIEN) + len(MAL)} correctos ---")
sys.exit(1 if MAL else 0)
