# -*- coding: utf-8 -*-
"""La juntada de las 18 y el segundo disparo de las 23:45 (31/12/2026). Sin red."""
import json
import os
import re
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
sys.stdout.reconfigure(encoding="utf-8")
os.environ.pop("JUNTADA", None)
from scraper import juntada as J  # noqa: E402
from scraper import run as RUN  # noqa: E402
from tools import respaldo as R  # noqa: E402

fallas, total = [], 0


def chequear(nombre, condicion):
    global total
    total += 1
    print(("OK  " if condicion else "MAL ") + nombre)
    if not condicion:
        fallas.append(nombre)


tmp = Path(tempfile.mkdtemp())
J.RUTA = str(tmp / "estado" / "juntada.json")
RUN.SALIDA, RUN.DIAGNOSTICO = str(tmp / "salida"), str(tmp / "estado" / "ultima_corrida.json")
RUN._cargar_env = lambda: None
TZ = RUN.TZ_AR
reloj = [datetime(2027, 1, 5, 18, 0, tzinfo=TZ)]
RUN._ahora_ar = lambda: reloj[0]
RUN.MEDIOS = [{"localidad": "Chacabuco", "nombre": "Corto", "dominio": "corto.com", "base": "https://corto.com", "rss": "r",
               "seccion": None, "seccion_rss": None, "navegador": False}]
listado, web = [], {}                                 # lo que muestra el medio y las notas que existen


def nota(u, h, titulo="Detuvieron a un hombre por robo en Chacabuco"):
    f = datetime(2027, 1, 5, h, 0, tzinfo=TZ).isoformat()
    web[u] = {"ok": True, "cuerpo": "TEXTO ORIGINAL DEL MEDIO", "publicado": f, "imagen": "https://corto.com/f.jpg", "video": None}
    return {"url": u, "titulo": titulo, "copete": "COPETE ORIGINAL", "publicado": f, "imagen": "https://corto.com/f.jpg"}


RUN.fetch.listar_notas = lambda *a, **k: [dict(n) for n in listado]
RUN.fetch.detalle = lambda u, **k: dict(web.get(u) or {"ok": False})


def correr(*args):
    sys.argv = ["run", "--sin-navegador", *args]
    for f in Path(RUN.SALIDA).glob("*") if Path(RUN.SALIDA).exists() else []:
        f.unlink()
    codigo = RUN.main()
    sys.stdout.reconfigure(encoding="utf-8")
    js = list(Path(RUN.SALIDA).glob("*.json")) if Path(RUN.SALIDA).exists() else []
    return codigo, ([n["url"] for n in json.loads(js[0].read_text(encoding="utf-8"))["notas"]] if js else None)


manana, tarde, noche = nota("https://corto.com/a", 8), nota("https://corto.com/b", 17), nota("https://corto.com/c", 22)
listado[:] = [manana, tarde]
cod, urls = correr("--juntar")
crudo = Path(J.RUTA).read_text(encoding="utf-8")
chequear("a las 18 anota las 2 del día y no deja nada para armar", cod == 0 and urls is None and len(json.loads(crudo)["notas"]) == 2)
chequear("…sin guardar el texto del medio", "ORIGINAL" not in crudo)
chequear("…sin pisar el diagnóstico de la corrida de la noche", not Path(RUN.DIAGNOSTICO).exists())

reloj[0] = datetime(2027, 1, 5, 23, 31, tzinfo=TZ)
listado[:] = [noche, tarde]                           # la de la mañana ya no figura
_, urls = correr()
chequear("a las 23:30 rescata la que ya no figura, sin repetir", sorted(urls) == sorted(n["url"] for n in (manana, tarde, noche)))
chequear("…y el diagnóstico cuenta solo lo que mostraron los medios",
         json.loads(Path(RUN.DIAGNOSTICO).read_text(encoding="utf-8"))["candidatas"] == 2)
borrada = web.pop(manana["url"])
chequear("si el medio borró la nota, no va", manana["url"] not in correr()[1])
web[manana["url"]] = borrada
os.environ["JUNTADA"] = "0"
chequear("JUNTADA=0 la ignora", manana["url"] not in correr()[1])
os.environ.pop("JUNTADA")
listado[:] = []
chequear("si a la noche los listados vienen vacíos, quedan las juntadas", len(correr()[1]) == 2)
listado[:] = [noche, tarde]
reloj[0] = datetime(2027, 1, 6, 0, 20, tzinfo=TZ)
chequear("pasada la medianoche sigue siendo la misma noche", manana["url"] in correr()[1])
reloj[0] = datetime(2027, 1, 6, 23, 31, tzinfo=TZ)
chequear("la juntada de ayer no entra", (correr()[1] or []) == [])
Path(J.RUTA).write_text("{roto", encoding="utf-8")
reloj[0] = datetime(2027, 1, 5, 23, 31, tzinfo=TZ)
chequear("con el archivo roto o sin juntada, trabaja como siempre", len(correr()[1]) == 2)
Path(J.RUTA).unlink()
chequear("…sin archivo también", len(correr()[1]) == 2)

# El segundo disparo.
A2345 = datetime(2027, 1, 6, 2, 45, tzinfo=timezone.utc)
PASO = "Publicar en Instagram, Facebook y YouTube"
desde = []


def decidir(ahora, conclusion, origen="segundo", corridas=None):
    jobs = [{"name": "generar", "steps": [{"name": PASO, "conclusion": conclusion}]}]
    def f(d):
        desde.append(d)
        return [{"id": 1}] if conclusion else []
    return R.decidir("workflow_dispatch", "", ahora, corridas or f, lambda i: jobs, origen)[0]["policiales"]


chequear("23:45: si la de las 23:30 no arrancó, corre", decidir(A2345, None) is True)
chequear("…mira desde las 23:15", desde[-1] == datetime(2027, 1, 6, 2, 15, tzinfo=timezone.utc))
chequear("…si se cortó antes de publicar, corre", decidir(A2345, "skipped") and decidir(A2345, "cancelled"))
chequear("…si publicó (esperó en la fila hasta las 02:05), no hace nada", decidir(A2345 + timedelta(hours=2, minutes=20), "success") is False)
chequear("la de las 23:30 (origen cron) corre siempre", decidir(A2345, "success", "cron") is True)
yml = (RAIZ / ".github/workflows/reels.yml").read_text(encoding="utf-8")
chequear("el horario que cuida es el mismo del workflow", re.findall(r'^    - cron: "([^"]+)"', yml, re.M) == [R.CRON_PASADA])
chequear("el workflow le pasa el origen", "ORIGEN: ${{ github.event.inputs.origen }}" in yml)

# Arrancando a las 23:45 y armando en 7 minutos, llega a los 5 turnos.
from reels import turnos as T  # noqa: E402
from reels import cupo as C  # noqa: E402
pid = C.pasada_id(C.PASADAS_AR, datetime(2027, 1, 5, 23, 52, tzinfo=TZ))
chequear("la segunda es de la misma pasada y llega al turno de las 00:00",
         pid == "2027-01-05T23:30" and T.grilla(pid)[0] == datetime(2027, 1, 6, 0, 0, tzinfo=TZ))

print(f"\n--- {total - len(fallas)}/{total} correctos ---")
sys.exit(1 if fallas else 0)
