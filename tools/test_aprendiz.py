# -*- coding: utf-8 -*-
"""El aprendiz de los reels de prueba (aprendiz/), sin red.

    python tools\\test_aprendiz.py

Arma reels de mentira con un efecto conocido (Clarín ×3, narcos ×2, las 20 h ×2,5) y comprueba que el modelo
lo encuentra, que el sorteo prefiere lo que rinde sin dejar de probar lo nuevo, y que las decisiones respetan
las ventanas y los interruptores.
"""
import math
import os
import random
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.pop("APRENDIZ", None)
os.environ.pop("APRENDIZ_HORAS", None)
import entorno  # noqa: E402
from aprendiz import datos as D  # noqa: E402
from aprendiz import decidir as DE  # noqa: E402
from aprendiz import modelo as M  # noqa: E402
from aprendiz import rasgos as R  # noqa: E402

entorno.consola_utf8()
fallas, total = [], 0


def chequear(nombre, condicion):
    global total
    total += 1
    print(("OK " if condicion else "MAL") + " " + nombre)
    if not condicion:
        fallas.append(nombre)


# ─── Rasgos ───────────────────────────────────────────────────────────────────
chequear("temas: narcos y banda", set(R.temas("Cayó una banda narco con 20 kilos de cocaína")) >= {"narcos", "banda"})
chequear("temas: sin nada conocido → otro", R.temas("Inauguraron una plaza") == ["otro"])
chequear("ámbito: la zona antes que la provincia", R.ambito_y_ciudad("Robo en Bragado", "La Plata") == ("zona", "bragado"))
chequear("ámbito: CABA", R.ambito_y_ciudad("Asalto en Palermo")[0] == "caba")
chequear("ámbito: el conurbano va aparte del interior", R.ambito_y_ciudad("105 kilos en Dock Sud")[0] == "conurbano"
         and R.ambito_y_ciudad("Crimen en Mar del Plata")[0] == "provincia")
chequear("ámbito: «once años» no es el barrio de Once", R.ambito_y_ciudad("Tenía once años")[0] == "sin_dato")
chequear("ámbito: «asalto» no es Salto", R.ambito_y_ciudad("Un asalto violento")[0] == "sin_dato")
chequear("ámbito: Las Flores es zona, no el barrio porteño", R.ambito_y_ciudad("Choque en Las Flores") == ("zona", "las flores"))
chequear("medio de la URL", R.medio_de("https://www.clarin.com/policiales/x") == "Clarín"
         and R.medio_de("https://semanariodejunin.com.ar/nota/1") == "semanariodejunin.com.ar")
chequear("hora sin zona = UTC (así guarda la nube)", R.hora_ar("2026-12-10T23:30:00").hour == 20)

# ─── De las memorias a renglones ─────────────────────────────────────────────
nac = {"prueba": "policiales", "prueba_franja": "tarde", "medio_origen": "TN", "titular": "Cayó una banda narco en Junín",
       "volanta": "Narcos en Junín", "bajada": "", "ig_prueba": {"estado": "ok", "id": "111", "cuando": "2026-12-10T16:00:03-03:00",
       "facebook": {"estado": "ok", "id": "fb1"}},
       "youtube": {"estado": "ok", "id": "yt1", "sale": "21:20", "cuando": "2026-12-10T16:00:10-03:00"}}
f = D.de_nacional("https://tn.com.ar/policiales/x", nac)
chequear("nacional: rasgos", f["medio"] == "TN" and f["ambito"] == "zona" and f["ciudad"] == "junin" and "narcos" in f["temas"])
chequear("nacional: el Short sale a la hora programada", f["redes"]["yt"]["cuando"].startswith("2026-12-10T21:20"))
chequear("nacional: Facebook anotado", f["redes"]["fb"]["id"] == "fb1")
chequear("sin publicar en ninguna red → nada", D.de_nacional("u", {"prueba": "policiales", "ig_prueba": {"estado": "fallo"}}) is None)
zona = {"titular": "Choque en la ruta 5", "localidad": "Chivilcoy", "localidad_hecho": "Alberti",
        "instagram": {"estado": "ok", "id": "222", "prueba": {"graduation_strategy": "SS_PERFORMANCE"}, "cuando": "2026-12-11T02:00:00"}}
z = D.de_zona("https://www.diariodemocracia.com/policiales/1", zona)
chequear("zona: la localidad del hecho manda", z["ciudad"] == "alberti" and z["circuito"] == "zona" and z["prueba_ig"])
base = {"reels": {}, "seguidores": {}}
D.sumar(base, [f])
base["reels"]["ig:111"]["redes"]["ig"]["m"] = {"views": 500, "final": True}
D.sumar(base, [D.de_nacional("https://tn.com.ar/policiales/x", nac)])
chequear("volver a sumar no borra los números", base["reels"]["ig:111"]["redes"]["ig"]["m"]["views"] == 500)

# ─── El modelo encuentra un efecto conocido ─────────────────────────────────
rng = random.Random(7)
t0 = datetime(2026, 11, 1, tzinfo=R.TZ_AR)
filas = []
medios = ["Clarín", "Infobae", "TN", "La Nación"]
for i in range(400):
    medio = rng.choice(medios)
    tema = rng.choice(["narcos", "robo", "transito", "judicial"])
    hora = rng.choice([16, 17, 18, 20, 21])
    t = (t0 + timedelta(days=i // 6)).replace(hour=hora)
    log_v = 7.0 + (math.log(3) if medio == "Clarín" else 0) + (math.log(2) if tema == "narcos" else 0) \
        + (math.log(2.5) if hora == 20 else 0) + rng.gauss(0, 0.6)
    filas.append({"circuito": "nacional", "medio": medio, "temas": [tema], "ambito": "provincia", "ciudad": "",
                  "prueba_ig": True, "cuando": t.isoformat(),
                  "redes": {"ig": {"id": str(i), "cuando": t.isoformat(), "m": {"views": round(math.expm1(log_v)), "final": True}}}})
m = M.ajustar(filas, "ig")
ef = m["efectos"]
chequear("modelo: Clarín rinde más que Infobae", ef["medio=Clarín"]["mu"] - ef["medio=Infobae"]["mu"] > 0.8)
chequear("modelo: narcos rinde más que judicial", ef["tema=narcos"]["mu"] - ef["tema=judicial"]["mu"] > 0.5)
chequear("modelo: las 20 es la mejor hora", max((k for k in ef if k.startswith("hora=")), key=lambda k: ef[k]["mu"]) == "hora=20")
chequear("modelo: la duda baja con muchos reels", ef["medio=Clarín"]["sd"] < 0.2)
chequear("con menos de MIN_FILAS no aprende", M.ajustar(filas[:M.MIN_FILAS - 1], "ig") is None)
tabla = M.tabla(m, "medio")
chequear("tabla ordenada de mejor a peor", tabla[0][0] == "Clarín" and tabla[0][1] > tabla[-1][1])

# ─── Decisiones ───────────────────────────────────────────────────────────────
DE._cache.clear()
DE._cache["modelos"] = {"ig": m, "yt": dict(m, red="yt")}
cand_clarin = {"titulo": "Cayó una banda narco en Quilmes", "resumen": ""}
cand_infobae = {"titulo": "Condenaron a un hombre por un robo", "resumen": ""}
gana = sum(DE.bonus(cand_clarin, "Clarín", f"2026-12-{d:02d}", "")[0] > DE.bonus(cand_infobae, "Infobae", f"2026-12-{d:02d}", "")[0]
           for d in range(1, 29))
chequear(f"el sorteo casi siempre prefiere lo que rinde ({gana}/28)", gana >= 26)
DE._cache.clear()
DE._cache["modelos"] = {"ig": m}
nuevo = [DE.bonus(cand_infobae, "Página 12", f"2026-12-{d:02d}", "")[0] for d in range(1, 29)]
chequear("un medio nunca visto a veces sale arriba (explora)", max(nuevo) > 0 > min(nuevo))
dia = datetime(2026, 12, 14, 15, 35, tzinfo=R.TZ_AR)
DE._cache.clear()
DE._cache["modelos"] = {"ig": m}
hs = DE.horas_ig("tarde", dia, 3, 25)
chequear("horas de la tarde dentro de la ventana 16:00–19:15",
         len(hs) == 3 and all(h >= dia.replace(hour=16, minute=0) and h <= dia.replace(hour=19, minute=15) for h in hs))
chequear("horas separadas por el paso mínimo", all((b - a).total_seconds() >= 25 * 60 for a, b in zip(hs, hs[1:])))
hn = DE.horas_ig("policiales", dia.replace(hour=19, minute=45), 2, 25)
chequear("a la noche elige las 20 (la que rinde ×2,5)", all(h.hour == 20 for h in hn))
chequear("una corrida que llega tarde no elige horas pasadas", all(h >= dia.replace(hour=18) for h in DE.horas_ig("tarde", dia.replace(hour=18), 2, 25)))
chequear("misma semilla = misma decisión", DE.horas_ig("tarde", dia, 3, 25) == hs)
chequear("sin modelo de YouTube no decide los Shorts", DE.horas_yt(dia.date(), 5, 20) is None)
DE._cache["modelos"] = {"ig": m, "yt": dict(m, red="yt")}
DE._cache.pop(("yt", dia.date().isoformat(), "shorts"), None)
os.environ["NAC_PRUEBA_YT_MANANA"] = "2"
hy = DE.horas_yt(dia.date(), 12, 20)
_man = dia.replace(hour=9, minute=0) + timedelta(days=1)
chequear("NAC_PRUEBA_YT_MANANA=2: los lugares 2 y 5 salen a las 9:00 y 9:20 del día siguiente",
         len(hy) == 12 and hy[2] == _man and hy[5] == _man + timedelta(minutes=20))
_noc = [h for k, h in enumerate(hy) if k not in (2, 5)]
chequear("Shorts: los otros 10 entre las 20:00 y las 00:50 (cruza la medianoche)",
         len(_noc) == 10 and all(dia.replace(hour=20, minute=0) <= h <= dia.replace(hour=0, minute=50) + timedelta(days=1) for h in _noc)
         and any(h.date() > dia.date() for h in _noc))
os.environ.pop("NAC_PRUEBA_YT_MANANA")
DE._cache.pop(("yt", dia.date().isoformat(), "shorts"), None)
chequear("de fábrica (29/12/2026): los 12 a la noche", all(h.hour >= 20 or h.hour == 0 for h in DE.horas_yt(dia.date(), 12, 20)))
DE._cache["modelos"] = {"ig": m}
os.environ["APRENDIZ_HORAS"] = "0"
chequear("APRENDIZ_HORAS=0 → las horas de siempre", DE.horas_ig("tarde", dia, 3, 25) is None)
os.environ.pop("APRENDIZ_HORAS")
os.environ["APRENDIZ"] = "0"
DE._cache.clear()
DE._cache["modelos"] = {"ig": m}
chequear("APRENDIZ=0 → sin bonus y reglas a mano completas",
         DE.bonus(cand_clarin, "Clarín", "2026-12-01", "") == (0.0, []) and DE.peso_reglas() == 1.0)
os.environ.pop("APRENDIZ")
chequear("las reglas a mano pesan menos con muchos reels nacionales", 0.3 <= DE.peso_reglas() < 1.0)

# ─── La corrida de prueba usa lo aprendido ───────────────────────────────────
from nacionales import prueba as P  # noqa: E402
DE._cache.clear()
DE._cache["modelos"] = {"ig": m}
plan = P.turnos("tarde", dia, 3, 3)
chequear("turnos() usa las horas aprendidas", plan == DE.horas_ig("tarde", dia, 3, 25))
chequear("la franja de la tarde se estira hasta las 19:15", P.franja("tarde", dia.date(), 3)[1].strftime("%H:%M") == "19:15")
p1, _ = P.puntaje_policial({"titulo": "Cayó una banda narco", "resumen": "", "url": "https://www.clarin.com/x", "fecha": dia.timestamp()}, 1, dia.timestamp())
p2, _ = P.puntaje_policial({"titulo": "Condenaron a un hombre", "resumen": "", "url": "https://www.infobae.com/x", "fecha": dia.timestamp()}, 1, dia.timestamp())
chequear("puntaje: lo que rinde queda arriba", p1 > p2)
DE._cache.clear()
DE._cache["modelos"] = {}
chequear("sin modelo: turnos de siempre (16:00, 16:25, 16:50)",
         [t.strftime("%H:%M") for t in P.turnos("tarde", dia, 3, 3)] == ["16:00", "16:25", "16:50"])

print(f"\n{total - len(fallas)}/{total} OK")
if fallas:
    print("FALLARON:", *fallas, sep="\n  ")
    sys.exit(1)
