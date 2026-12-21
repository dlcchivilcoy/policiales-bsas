# -*- coding: utf-8 -*-
"""El pronóstico de Chivilcoy, Mercedes y la zona (agro/pronostico_zona.py, 10/12/2026), sin red.

    python tools/test_pronostico_zona.py
"""
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.stdout.reconfigure(encoding="utf-8")
for v in ("AGRO_PRONOSTICO", "AGRO_PRONOSTICO_VENTANA", "AGRO_TIEMPO_TIPOS"):
    os.environ.pop(v, None)

from agro import pronostico_zona as PZ  # noqa: E402
from agro import reel_tiempo as RT  # noqa: E402
from agro import reel_zona as RZ  # noqa: E402

TZ = timezone(timedelta(hours=-3))
AHORA = datetime(2026, 12, 10, 11, 5, tzinfo=TZ)        # jueves
fallas, total = [], 0


def chequear(nombre, condicion):
    global total
    total += 1
    print(("OK  " if condicion else "MAL ") + nombre)
    if not condicion:
        fallas.append(nombre)


def serie(lluvia_manana=0.0, base=22, tormenta=False):
    """Una serie de MET Norway de mentira: 4 días hora por hora; mañana de 14 a 17 h llueve `lluvia_manana` en total."""
    salida = []
    t0 = AHORA.astimezone(timezone.utc).replace(minute=0)
    for k in range(4 * 24):
        t = t0 + timedelta(hours=k)
        ar = t.astimezone(TZ)
        llueve = ar.date() == (AHORA + timedelta(days=1)).date() and 14 <= ar.hour < 18
        mm = lluvia_manana / 4 if llueve else 0.0
        simb = ("heavyrainandthunder" if tormenta else "rain") if llueve else "clearsky_day"
        temp = base + 8 * (1 if 12 <= ar.hour <= 17 else 0) - 6 * (1 if ar.hour <= 6 else 0)
        salida.append({"time": t.strftime("%Y-%m-%dT%H:00:00Z"),
                       "data": {"instant": {"details": {"air_temperature": temp, "wind_speed": 5}},
                                "next_1_hours": {"summary": {"symbol_code": simb},
                                                 "details": {"precipitation_amount": mm}}}})
    return salida


dias = PZ.dias_de(serie(12), AHORA)
chequear("4 días: hoy y los 3 que siguen", len(dias) == 4 and dias[0]["fecha"] == "2026-12-10")
chequear("mañana: lluvia, 12 mm", dias[1]["cielo"] == "lluvia" and abs(dias[1]["mm"] - 12) < 0.01)
chequear("los otros días, sol y sin lluvia", dias[2]["cielo"] == "sol" and dias[2]["mm"] == 0)
chequear("máxima y mínima", dias[1]["max"] == 30 and dias[1]["min"] == 16)
chequear("tormenta", PZ.dias_de(serie(12, tormenta=True), AHORA)[1]["cielo"] == "tormenta")

prons = {n: PZ.dias_de(serie(), AHORA) for n, *_ in PZ.LUGARES}
chequear("sin nada especial un jueves: «El tiempo en Chivilcoy y la zona»",
         PZ.gancho(prons, AHORA)[0].startswith("El tiempo en Chivilcoy y la zona"))
chequear("10/12, el editor: Chivilcoy siempre primero en el título (Mercedes va en la tabla)", all(
    PZ.gancho({n: PZ.dias_de(serie(x, b), AHORA) for n, *_ in PZ.LUGARES}, AHORA)[0].count("Chivilcoy") == 1
    and "Mercedes" not in PZ.gancho({n: PZ.dias_de(serie(x, b), AHORA) for n, *_ in PZ.LUGARES}, AHORA)[0]
    for x, b in ((0, 22), (12, 22), (0, 30), (0, 5))))
chequear("Mercedes, primera de la tabla de la zona", PZ.ZONA[0][0] == "Mercedes" and PZ.LUGARES[0][0] == "Chivilcoy")
solo_merc = dict(prons, Mercedes=PZ.dias_de(serie(9), AHORA))
chequear("lluvia solo en Mercedes: el título sigue siendo de Chivilcoy, pero va el mapa",
         not PZ.gancho(solo_merc, AHORA)[0].startswith("¿Cuándo llueve") and PZ.con_mapa(solo_merc))
lluvia = dict(solo_merc, Chivilcoy=PZ.dias_de(serie(9), AHORA))
chequear("con lluvia en Chivilcoy: «¿Cuándo llueve en Chivilcoy y la zona?»",
         PZ.gancho(lluvia, AHORA)[0] == "¿Cuándo llueve en Chivilcoy y la zona?")
chequear("sin lluvia no va el mapa", not PZ.con_mapa(prons))
calor = {n: PZ.dias_de(serie(base=27), AHORA) for n, *_ in PZ.LUGARES}
chequear("calor: «Calor en … hasta 35°»", PZ.gancho(calor, AHORA)[0] == "Calor en Chivilcoy y la zona: hasta 35°")
chequear("el viernes, el fin de semana", "fin de semana" in PZ.gancho(prons, AHORA + timedelta(days=1))[0])

te = PZ.tema(lluvia, AHORA)
chequear("el reel: Chivilcoy, la zona (con Mercedes) y el cierre (sin mapa si no se pasa)",
         [t for t, _ in te["diapositivas"]] == ["propia", "propia", "cierre"])
chequear("el texto: Chivilcoy primero; Mercedes primera en la zona; la fuente",
         te["texto"][1].startswith("Chivilcoy:") and "zona, lluvia prevista en 3 días: Mercedes 9 mm" in te["texto"][2]
         and "MET Norway" in te["texto"][-1] and "#Mercedes" in te["hashtags"])
chequear("sin «?.» en el texto", "?." not in te["texto"][0])
for i, (tipo, d) in enumerate(te["diapositivas"][:2]):
    im = d["fn"](d["dur"])
    chequear(f"placa {i + 1} 1080x1350", im.size == (1080, 1350))

# ── El horario: 11:05, en la vigía, y no choca con los demás ──
chequear("ventana de 11 a 13", PZ.en_ventana(AHORA) and not PZ.en_ventana(AHORA.replace(hour=13, minute=5))
         and not PZ.en_ventana(AHORA.replace(hour=10, minute=55)))
series = {"Chivilcoy": serie()}
chequear("a las 11:05 la vigía lo pide primero", RT.que_toca({"reels": []}, AHORA, series)[:1] == [
    ("pronostico", "el pronóstico de todos los días (11 h)")])
SAB = datetime(2026, 12, 12, 18, 5, tzinfo=TZ)
chequear("10/12, el editor: sábado y domingo a las 18 (no a las 11)",
         PZ.en_ventana(SAB) and PZ.en_ventana(SAB + timedelta(days=1)) and not PZ.en_ventana(SAB.replace(hour=11))
         and not PZ.en_ventana(SAB.replace(hour=20, minute=5)) and not PZ.en_ventana(AHORA.replace(hour=18)))
chequear("el sábado a las 18:05 la vigía lo pide", RT.que_toca({"reels": []}, SAB, {"Chivilcoy": serie()})[:1] == [
    ("pronostico", "el pronóstico de todos los días (18 h)")])
from agro import reel_clima as RC  # noqa: E402
chequear("el sábado la tarde no saca el mapa antes de las 18", RC.ya_hoy({"elegidas": []}, SAB.replace(hour=14)))
chequear("a las 15:05 no", all(t != "pronostico" for t, _ in RT.que_toca({"reels": []}, AHORA.replace(hour=15), series)))
mem = {"reels": [{"dia": "2026-12-10", "tipo": "lluvia_horas", "cuando": "2026-12-10T08:05-03:00", "publicado": {"x": 1}},
                 {"dia": "2026-12-10", "tipo": "llovio", "cuando": "2026-12-10T09:05-03:00", "publicado": {"x": 1}}]}
chequear("no cuenta en el tope de 2 (aunque ya salieron 2 por novedad)", RT.puede_publicar(mem, AHORA, "pronostico") == "")
mem["reels"][1]["cuando"] = "2026-12-10T10:05-03:00"
chequear("pero pide 1,5 h de aire", "1.5" in RT.puede_publicar(mem, AHORA, "pronostico"))
mem = {"reels": [{"dia": "2026-12-10", "tipo": "pronostico", "cuando": "2026-12-10T11:05-03:00", "publicado": {"x": 1}}]}
chequear("una vez por día", "ya salió" in RT.puede_publicar(mem, AHORA.replace(hour=12), "pronostico"))
chequear("después, la vigía puede sacar otro (3 h de aire)",
         RT.puede_publicar(mem, AHORA.replace(hour=14, minute=10), "lluvia_horas") == "")
with tempfile.TemporaryDirectory() as d:
    ruta = Path(d) / "agro_tiempo.json"
    RT.guardar(mem, ruta)
    chequear("la tarde lo sabe (reel_clima no repite el mapa)", RT.pronostico_hoy("2026-12-10", ruta)
             and not RT.pronostico_hoy("2026-12-11", ruta))
chequear("el reel de las 11:25 ya no hace la lluvia", RZ.elegir_tema({"reels": []}, {}, AHORA.date(), 30.0) != "lluvia")
os.environ["AGRO_PRONOSTICO"] = "0"
chequear("AGRO_PRONOSTICO=0: vuelve todo como antes",
         RZ.elegir_tema({"reels": []}, {}, AHORA.date(), 30.0) == "lluvia"
         and all(t != "pronostico" for t, _ in RT.que_toca({"reels": []}, AHORA, series)))
os.environ.pop("AGRO_PRONOSTICO")

# ── 21/12/2026: el de lluvia o tormenta, también en @diarioyradio ──
te_sol = PZ.tema(prons, AHORA)
te_torm = PZ.tema({n: PZ.dias_de(serie(9, tormenta=True), AHORA) for n, *_ in PZ.LUGARES}, AHORA)
chequear("con lluvia en Chivilcoy va al diario", RT.va_al_diario(te))
chequear("con tormenta también", RT.va_al_diario(te_torm))
chequear("sin lluvia (o solo en Mercedes) no", not RT.va_al_diario(te_sol) and not RT.va_al_diario(PZ.tema(solo_merc, AHORA)))
tx = RT.texto_diario(te)
chequear("el texto del diario: el de agro + @diarioyradioagro + el sitio + los hashtags del diario",
         tx.startswith(te["texto"][0]) and "@diarioyradioagro" in tx and "www.diariolacampaña.com.ar" in tx
         and tx.rstrip().endswith("#Chivilcoy #Clima #Lluvia #Pronóstico #DiarioLaCampaña"))
chequear("sin link a una nota (/n/)", "/n/" not in tx)
chequear("tormenta: #Tormenta", "#Tormenta #Pronóstico" in RT.texto_diario(te_torm))
llamadas = []


def pub_falso(pz, mp4, log=print):
    llamadas.append((pz, mp4))
    return {"instagram": {"id": "IG1"}, "facebook": {"id": "FB1"}}


pieza = {"id": "tiempo-pronostico-1", "portada": "vista.jpg",
         "reel": {"archivo": "r.mp4", "duracion": 22.0, "alto": 1350}}
mem = {"reels": []}
r = RT.al_diario(pieza, te, mem, AHORA, log=lambda *_: None, publicador=pub_falso)
chequear("sale en el diario y queda anotado", r["estado"] == "ok" and mem["diario"]["2026-12-10"]["publicado"]
         == {"instagram": {"id": "IG1"}, "facebook": {"id": "FB1"}})
pz = llamadas[0][0]
chequear("la pieza del diario: Chivilcoy (ubicación), el texto, el video y la portada",
         pz["localidad"] == "Chivilcoy" and pz["descripcion_tiktok"] == tx and pz["video"]["portada"] == "vista.jpg"
         and pz["video"]["duracion"] == 22.0 and pz["formato"] == "reel")
chequear("una vez por día", RT.al_diario(pieza, te, mem, AHORA.replace(hour=18), log=lambda *_: None,
                                         publicador=pub_falso)["estado"] == "ya_salio" and len(llamadas) == 1)
r = RT.al_diario(pieza, te, mem, AHORA + timedelta(days=1), log=lambda *_: None,
                 publicador=lambda *a, **k: (_ for _ in ()).throw(RuntimeError("caído")))
chequear("si el diario falla no rompe la corrida y queda para reintentar",
         r["estado"] == "fallo" and mem["diario"]["2026-12-11"]["publicado"] is None)
os.environ["AGRO_PRONOSTICO_DIARIO"] = "0"
chequear("AGRO_PRONOSTICO_DIARIO=0 lo apaga", not RT.va_al_diario(te))
os.environ.pop("AGRO_PRONOSTICO_DIARIO")

print(f"\n--- {total - len(fallas)}/{total} correctos ---")
sys.exit(1 if fallas else 0)
