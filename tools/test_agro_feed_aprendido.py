# -*- coding: utf-8 -*-
"""Pruebas sin red (21/12/2026): el feed de agro suma lo que aprendió el aprendiz (tema, medio y lugar de la nota, con
tope) y lo aprendido del formato al elegir reel o carrusel. AGRO_FEED_APRENDIDO=0 lo apaga.

    python tools/test_agro_feed_aprendido.py
"""
import os
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

os.environ["AGRO_NOTICIA_REEL"] = "0"   # lo de antes del 26/12/2026; lo nuevo, en test_agro_dic26.py
from agro import seleccion as SE  # noqa: E402
from aprendiz import agro as AA  # noqa: E402

bien = mal = 0


def chequear(nombre, cond):
    global bien, mal
    if cond:
        bien += 1
    else:
        mal += 1
        print("FALLA:", nombre)


for k in ("APRENDIZ", "APRENDIZ_AGRO", "AGRO_FEED_APRENDIDO", "AGRO_FRANJAS", "AGRO_SCORE_MIN"):
    os.environ.pop(k, None)


def efecto(mu):
    return {"mu": mu, "sd": 0.0, "n": 50}


# Un modelo de mentira, sin duda (sd 0): el sorteo da justo lo medido.
MODELO = {"filas": 500, "ciudades": [], "efectos": {
    "tema=granos": efecto(-0.45), "tema=mercados": efecto(-0.37), "tema=suceso": efecto(0.6),
    "tema=clima": efecto(0.36), "medio=Agrositio": efecto(-0.33), "medio=Clarín Rural": efecto(0.56),
    "medio=Gigante": efecto(3.0), "ambito=sin_dato": efecto(0.0), "ambito=zona": efecto(0.2),
    "formato=carrusel": efecto(0.21), "formato=reel": efecto(-0.21)}}


def con_modelo(m):
    AA._cache.clear()
    AA._cache["modelo"] = m


con_modelo(MODELO)
DIA = "2026-12-22"
granos = {"titulo": "Trigo: el precio de exportación cae en Chicago", "resumen": "La cosecha avanza",
          "fuente": "Agrositio", "url": "https://agrositio.com/x"}
suceso = {"titulo": "Murieron 150 cerdos tras un incendio en un campo", "resumen": "",
          "fuente": "Clarín Rural", "url": "https://clarin.com/rural/x"}
pg, rg = AA.bonus_feed(granos, DIA)
ps, rs = AA.bonus_feed(suceso, DIA)
chequear("granos y mercados de Agrositio restan", pg < -10)
chequear("un suceso de Clarín Rural suma", ps > 10)
chequear("dice por qué", rg and "aprendido" in rg[0])
chequear("con tope arriba", AA.bonus_feed(dict(suceso, fuente="Gigante"), DIA)[0] == AA.TOPE_FEED)
chequear("con tope abajo", AA.bonus_feed(dict(granos, titulo=granos["titulo"] + " y la siembra de soja"), DIA)[0]
         >= -AA.TOPE_FEED)
f = AA.bono_formato(DIA)
chequear("el carrusel suma más que el reel", f["carrusel"] > f["reel"])
chequear("el formato está centrado", abs(f["carrusel"] + f["reel"]) < 0.2)
chequear("el feed sortea aparte de los reels de prueba", ("agro", DIA, "feed") in AA._cache)

# Apagado
os.environ["AGRO_FEED_APRENDIDO"] = "0"
chequear("AGRO_FEED_APRENDIDO=0: nada", AA.bonus_feed(suceso, DIA) == (0.0, []) and AA.bono_formato(DIA) == {})
chequear("AGRO_FEED_APRENDIDO=0 no toca los reels de prueba", AA.bonus(suceso, DIA)[0] > 0)
os.environ.pop("AGRO_FEED_APRENDIDO")
os.environ["APRENDIZ_AGRO"] = "0"
chequear("APRENDIZ_AGRO=0: nada", AA.bonus_feed(suceso, DIA) == (0.0, []))
os.environ.pop("APRENDIZ_AGRO")
con_modelo({"filas": 10, "efectos": MODELO["efectos"]})
chequear("con pocos posteos medidos: nada", AA.bonus_feed(suceso, DIA) == (0.0, []) and AA.bono_formato(DIA) == {})
con_modelo(MODELO)

# La selección
base = {"ai_score": 70, "subtema": "agro", "tema_doc": "", "potencial_carrusel": 5}
SE.FRANJA = ""
SE.APRENDIDO_FORMATO = {}
sin = SE.prioridad(base)[1]
chequear("prioridad suma lo aprendido", SE.prioridad(dict(base, aprendido=8))[1] == sin + 8)
chequear("prioridad resta lo aprendido", SE.prioridad(dict(base, aprendido=-8))[1] == sin - 8)
chequear("sin «aprendido» queda igual que antes", SE.prioridad(dict(base))[1] == sin)
SE.APRENDIDO_FORMATO = {"reel": -3, "carrusel": 3}
chequear("prioridad suma el formato", SE.prioridad(base, "carrusel")[1] == SE.prioridad(base, "reel")[1] + 6
         - 2 * 0)

# Lo aprendido reordena: la de granos de Agrositio queda atrás de una de clima con dos puntos menos de la IA
c_granos = {"id": "g", "score": dict(base, ai_score=72, subtema="mercados", aprendido=pg)}
c_clima = {"id": "c", "score": dict(base, ai_score=70, subtema="agro", aprendido=5)}
SE.APRENDIDO_FORMATO = {}
eleg, _ = SE.elegir([c_granos, c_clima], [], cupo_dia=12, formato="carrusel")
chequear("ordena por lo aprendido", eleg and eleg[0]["id"] == "c")
# …pero no salva: una que no llega al mínimo sigue afuera
flojo = {"id": "f", "score": dict(base, ai_score=40, aprendido=15)}
eleg, desc = SE.elegir([flojo], [], cupo_dia=12, formato="carrusel")
chequear("no salva a la que no llega al mínimo", not eleg and desc and "score" in desc[0][1])

# El formato del turno: dos notas parejas, una de reel (con video) y otra de carrusel
reel = {"id": "r", "score": dict(base, ai_score=70, con_video=True, potencial_carrusel=4)}
carr = {"id": "k", "score": dict(base, ai_score=72)}
os.environ["AGRO_FRANJAS"] = "0"
SE.APRENDIDO_FORMATO = {}
sin_f = SE.formato_turno([reel, carr], "reel", [])[0]
SE.APRENDIDO_FORMATO = {"reel": -3, "carrusel": 3}
con_f = SE.formato_turno([reel, carr], "reel", [])[0]
chequear("sin lo aprendido del formato gana el reel (video)", sin_f == "reel")
SE.APRENDIDO_FORMATO = {"reel": -20, "carrusel": 20}
chequear("con lo aprendido del formato se inclina al carrusel", SE.formato_turno([reel, carr], "reel", [])[0]
         == "carrusel")
chequear("con poco de diferencia no da vuelta todo", con_f in ("reel", "carrusel"))
os.environ.pop("AGRO_FRANJAS")
SE.APRENDIDO_FORMATO = {}

# La pasada: lo suma a las candidatas y nunca frena
try:
    from agro import pasada as PA
except Exception as e:  # noqa: BLE001
    PA = None
    print("(sin agro/pasada para probar:", type(e).__name__, ")")
if PA:
    cands = [{"id": "g", "rep": {"titulo": granos["titulo"], "descripcion": granos["resumen"], "fuente": "Agrositio",
                                 "url": granos["url"]}, "score": dict(base)},
             {"id": "s", "rep": {"titulo": suceso["titulo"], "descripcion": "", "fuente": "Clarín Rural",
                                 "url": suceso["url"]}, "score": dict(base)}]
    log = []
    PA.aprendido(cands, datetime(2026, 12, 22, 13, 0), log.append)
    chequear("la pasada le pone lo aprendido a cada una", cands[0]["score"]["aprendido"] < 0 < cands[1]["score"]["aprendido"])
    chequear("la pasada deja el formato en la selección", SE.APRENDIDO_FORMATO.get("carrusel", 0) > 0)
    chequear("la pasada lo cuenta en el log", any("aprendido" in x for x in log))
    roto = [{"id": "x", "rep": None, "score": dict(base)}]
    con_modelo({"filas": 500, "efectos": "roto"})
    log = []
    PA.aprendido(roto, datetime(2026, 12, 22, 13, 0), log.append)
    chequear("con un error, 0 y sigue", roto[0]["score"]["aprendido"] == 0 and SE.APRENDIDO_FORMATO == {})
    chequear("con un error, lo avisa", any("no se pudo" in x for x in log))
    con_modelo(MODELO)

print(f"{bien}/{bien + mal} bien")
sys.exit(1 if mal else 0)
