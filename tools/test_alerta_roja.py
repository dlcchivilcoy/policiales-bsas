# -*- coding: utf-8 -*-
"""10/12/2026, sin red: el reel de ALERTA ROJA para Chivilcoy en @diarioyradio (reels/alerta_roja.py), desde la
vigía del tiempo (agro/reel_tiempo.corrida).

    python tools/test_alerta_roja.py
"""
import os
import sys
import tempfile
from datetime import datetime
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.stdout.reconfigure(encoding="utf-8")
for v in ("ALERTA_ROJA_REEL", "ALERTA_ROJA_NIVELES"):
    os.environ.pop(v, None)

from reels import alerta_roja as AR  # noqa: E402

fallas, total = [], 0


def chequear(nombre, condicion):
    global total
    total += 1
    print(("OK  " if condicion else "MAL ") + nombre)
    if not condicion:
        fallas.append(nombre)


ROJA = {"evento": "Tormentas", "nivel": "roja", "desde": "2026-12-10T15:00:00-03:00",
        "hasta": "2026-12-11T03:00:00-03:00", "lugares": ["Chivilcoy", "Bragado"]}
NARANJA = dict(ROJA, nivel="naranja")
LEJOS = dict(ROJA, lugares=["Bragado"])
chequear("solo la ROJA que incluye a Chivilcoy",
         AR.de_chivilcoy([NARANJA, LEJOS]) is None and AR.de_chivilcoy([NARANJA, ROJA]) is ROJA)
os.environ["ALERTA_ROJA_NIVELES"] = "roja,naranja"
chequear("ALERTA_ROJA_NIVELES la amplía a naranja", AR.de_chivilcoy([NARANJA]) is NARANJA)
os.environ.pop("ALERTA_ROJA_NIVELES")
chequear("vigencia legible", AR.vigencia(ROJA) == "desde el jueves 10 a las 15 h hasta el viernes 11 a las 3 h")
chequear("qué hacer según el fenómeno", "árboles" in AR.consejo("Tormentas") and "agua" in AR.consejo("Calor extremo")
         and AR.consejo("Algo raro") == AR.CONSEJO_GENERAL)
t = AR.texto(ROJA)
chequear("el texto: alerta, SMN, qué hacer, teléfonos, WhatsApp del diario y sitio (sin link de nota)",
         t.startswith("🔴 ALERTA ROJA por tormentas") and "Servicio Meteorológico Nacional" in t and "103" in t
         and AR.WHATSAPP in t and "www.diariolacampaña.com.ar" in t and "/n/" not in t)

tmp = Path(tempfile.mkdtemp())
armados, publicados = [], []


def armar(g, salida, foto):
    armados.append(g["titular"])
    Path(salida).write_bytes(b"x")
    return {"archivo": str(salida), "portada": "", "duracion": 12, "alto": 1920}


def publicador(pz, mp4, log=print):
    publicados.append(pz)
    return {"instagram": {"id": "1"}, "facebook": {"id": "2"}}


mem = {}
kw = dict(log=lambda *a: None, armar=armar, publicador=publicador)
r = AR.correr(mem, [NARANJA], True, tmp / "a", datetime(2026, 12, 10, 15), **kw)
chequear("sin alerta roja no hace nada", r["estado"] == "sin_alerta_roja" and not armados)
r = AR.correr(mem, [ROJA], False, tmp / "b", datetime(2026, 12, 10, 15), **kw)
chequear("simulando arma pero no publica ni la da por hecha", r["estado"] == "simulado" and not publicados
         and not mem.get("alertas_rojas"))
r = AR.correr(mem, [ROJA], True, tmp / "c", datetime(2026, 12, 10, 16), **kw)
chequear("con alerta roja publica en el diario, como reel", r["estado"] == "ok" and len(publicados) == 1
         and publicados[0]["formato"] == "reel" and publicados[0]["guion"]["titular"] == "Alerta roja por tormentas en Chivilcoy")
r = AR.correr(mem, [ROJA], True, tmp / "d", datetime(2026, 12, 10, 17), **kw)
chequear("la misma alerta no se repite a la hora siguiente", r["estado"] == "ya_salio" and len(publicados) == 1)
r = AR.correr(mem, [dict(ROJA, desde="2026-12-12T10:00:00-03:00")], True, tmp / "e", datetime(2026, 12, 12, 10), **kw)
chequear("una alerta roja NUEVA sí sale", r["estado"] == "ok" and len(publicados) == 2)
os.environ["ALERTA_ROJA_REEL"] = "0"
chequear("ALERTA_ROJA_REEL=0 lo apaga", AR.correr({}, [ROJA], True, tmp / "f", datetime(2026, 12, 10), **kw)["estado"]
         == "apagado")
os.environ.pop("ALERTA_ROJA_REEL")

# Desde la vigía: va aunque MET Norway no conteste, y queda en la memoria de la vigía.
from agro import reel_tiempo as RT  # noqa: E402

ruta = tmp / "vigia.json"
inf = RT.corrida(True, ahora=datetime(2026, 12, 10, 18, tzinfo=AR.TZ_AR), ruta_mem=ruta, get=lambda *a, **k: None,
                 log=lambda *a: None, alertas_fn=lambda: [dict(ROJA, desde="2026-12-13T10:00:00-03:00")],
                 alerta_kw={"armar": armar, "publicador": publicador})
chequear("la vigía publica la alerta roja aunque no haya pronóstico, y la guarda",
         inf["alerta_roja"]["estado"] == "ok" and inf["estado"] == "sin_pronostico"
         and "alertas_rojas" in RT.cargar(ruta) and len(publicados) == 3)
inf = RT.corrida(True, ahora=datetime(2026, 12, 10, 19, tzinfo=AR.TZ_AR), ruta_mem=ruta, get=lambda *a, **k: None,
                 log=lambda *a: None, alertas_fn=lambda: 1 / 0, alerta_kw={"armar": armar, "publicador": publicador})
chequear("si leer las alertas falla, la vigía sigue", inf["alerta_roja"]["estado"] == "fallo")

print(f"\n--- {total - len(fallas)}/{total} correctos ---")
sys.exit(1 if fallas else 0)
