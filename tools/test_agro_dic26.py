# -*- coding: utf-8 -*-
"""Pruebas sin red de los cuatro cambios de agro del 26/12/2026: noticias en reel y aprender por alcance, reels de
prueba solo con hechos fuertes, un reel de la zona por día, y dos fotos con portada por día en Facebook.

    python tools/test_agro_dic26.py
"""
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path[:0] = [str(Path(__file__).resolve().parent.parent), str(Path(__file__).resolve().parent)]
for v in ("AGRO_NOTICIA_REEL", "AGRO_CARRUSELES_DIA", "AGRO_PRUEBA_RELLENO", "AGRO_FB_FOTOS_DIA", "AGRO_FORMATO",
          "AGRO_FORMATO_TEMA", "AGRO_ZONA_VENTANAS", "AGRO_ZONA_VENTANA", "AGRO_FB_CARRUSEL", "AGRO_FB_TOPE"):
    os.environ.pop(v, None)

from agro import pasada as PA  # noqa: E402
from agro import publicar as PU  # noqa: E402
from agro import reel_zona as RZ  # noqa: E402
from agro import seleccion as SE  # noqa: E402
from agro import virales as VI  # noqa: E402
from aprendiz import agro as AA  # noqa: E402
from aprendiz import modelo as M  # noqa: E402
from nacionales import pasada as NPA  # noqa: E402
import traer_argenfields as TA  # noqa: E402

TZ = timezone(timedelta(hours=-3))
bien = mal = 0


def chequear(que, ok):
    global bien, mal
    bien, mal = bien + bool(ok), mal + (not ok)
    print(("ok   " if ok else "MAL  ") + que)


def _c(titulo, **sc):
    base = {"ai_score": 75, "subtema": "agro", "tema_doc": "", "potencial_carrusel": 5}
    base.update(sc)
    return {"id": titulo, "score": dict(base, titulo=titulo)}


# ── 1. Noticias en reel ──────────────────────────────────────────────────────
SE.FRANJA = ""
SE.APRENDIDO_FORMATO = {}
explica = _c("precios", tema_doc="precios", potencial_carrusel=8, ai_score=90)
clima = _c("clima", tema_doc="clima", ai_score=60)
chequear("sin video propio, igual reel", SE.formato_ideal(clima["score"]) == "reel")
chequear("un tema para explicar, con potencial, carrusel", SE.formato_ideal(explica["score"]) == "carrusel")
chequear("…pero no si trae video", SE.formato_ideal(dict(explica["score"], con_video=True)) == "reel")
chequear("…y «urgente» no lo cambia (casi todas lo traen)",
         SE.formato_ideal(dict(explica["score"], urgente=True)) == "carrusel")
chequear("…ni con potencial bajo", SE.formato_ideal(dict(explica["score"], potencial_carrusel=6)) == "reel")
chequear("turno de carrusel sin nota para explicar: reel", SE.formato_turno([clima], "carrusel", [])[0] == "reel")
chequear("la mejor es para explicar: carrusel", SE.formato_turno([clima, explica], "reel", ["reel"])[0] == "carrusel")
chequear("dos carruseles en el día y basta",
         SE.formato_turno([explica], "carrusel", ["carrusel", "reel", "carrusel", "reel"])[0] == "reel")
chequear("nunca dos carruseles seguidos", SE.formato_turno([explica], "carrusel", ["carrusel"])[0] == "reel")
os.environ["AGRO_CARRUSELES_DIA"] = "0"
chequear("AGRO_CARRUSELES_DIA=0: todo reel", SE.formato_turno([explica], "carrusel", [])[0] == "reel")
os.environ.pop("AGRO_CARRUSELES_DIA")
chequear("sin video queda reel al armar la pieza", PA.formato_segun_video("reel", None) == "reel")
os.environ["AGRO_NOTICIA_REEL"] = "0"
chequear("AGRO_NOTICIA_REEL=0 vuelve a lo de antes", SE.formato_ideal(clima["score"]) == "carrusel"
         and PA.formato_segun_video("reel", None) == "carrusel")
os.environ.pop("AGRO_NOTICIA_REEL")

# ── El aprendiz de agro mide personas; el del diario, vistas ─────────────────
fila = {"redes": {"ig": {"m": {"views": 900, "reach": 100}}}}
chequear("el diario sigue por vistas", M._vistas(fila, "ig") == 900)
chequear("agro, por personas alcanzadas", M._vistas(fila, "ig", AA.METRICA) == 100)

# ── 2. Reels de prueba: solo hechos fuertes ──────────────────────────────────
FUERTES = ("De discutir la tasa rural a Breaking Bad: tras un tiroteo, detuvieron al ex intendente de Villa Saralegui",
           "Estación Herrera: un rayo mató a siete vacunos refugiados bajo un árbol",
           "Navidad a piedrazos: granizo como pelotas de tenis en Villaguay",
           "Golpe al narcotráfico en Córdoba: hallaron una avioneta con 450 kilos de cocaína en un campo",
           "Falleció un hombre y otro resultó herido por la caída de un árbol en la zona rural de Anguil",
           "Le robaron un ternero y le pidió al ladrón que no se lo coma porque la carne está envenenada",
           "Investigan una repentina desaparición de 199 ovejas",
           "Temporal en Gualeguaychú: el campo, entre los más golpeados por los cortes")
FLOJAS = ("Burro Grande 44: el robot agrícola autónomo que marca el paso de la IA en el campo",
          "La hacienda estaba lista, pero los camiones no llegaron: un productor denuncia el estado de los caminos",
          "Desarrollan un mapa para anticipar el riesgo de incendios rurales",
          "Murió Luis Landriscina a los 91 años: el humorista chaqueño que llevó el campo al país",
          "Fiscalías rurales: buscan reflotar el proyecto en la Legislatura bonaerense",
          "La Sociedad Rural de Lincoln recibirá un nuevo patrullero",
          "La cadena cárnica cerró noviembre con tres datos a favor: el peso por res siguió alto",
          "La soja subió en Rosario y el maíz se mantuvo firme",
          "Cómo preparar el lote para la siembra de trigo")
RESUMEN = {"Golpe": "La aeronave fue interceptada en una zona rural; hay detenidos.",
           "Investigan": "Un productor denunció el faltante de su hacienda; hay un imputado por presunto abigeato."}
for t in FUERTES:
    chequear(f"hecho fuerte: {t[:60]}", VI.hecho_fuerte({"titulo": t, "resumen": RESUMEN.get(
        t.split()[0], "Pasó en un campo de la zona rural."), "categoria": "campo", "url": ""}))
for t in FLOJAS:
    chequear(f"no alcanza: {t[:60]}", not VI.hecho_fuerte({"titulo": t, "resumen": "Pasó en un campo de la zona rural.", "categoria": "campo", "url": ""}))
chequear("apagado de fábrica el relleno", not VI.prueba_relleno())

# ── 3. Un reel de la zona por día, 20 días sin repetir ───────────────────────
hoy = datetime(2026, 12, 27, 11, 25, tzinfo=TZ)
chequear("una sola ventana, la del mediodía", len(RZ.ventanas(hoy.date())) == 1)
inf = RZ.corrida(True, ahora=hoy.replace(hour=19, minute=20), ruta_mem=Path(tempfile.mkdtemp()) / "m.json",
                 af={}, publicador=lambda *a, **k: 1 / 0, log=lambda *a: None)
chequear("a las 19:20 no hace nada y no falla", inf["estado"] == "fuera_de_hora")


def usos(dias):
    return {"reels": [{"dia": (hoy.date() - timedelta(days=d)).isoformat(), "tema": t, "publicado": {"x": 1}}
                      for t, d in dias.items()]}


chequear("a los 21 días vuelve", RZ.elegir_tema(usos({"suelo": 21}), {"suelo": {}}, hoy.date()) == "suelo")
chequear("sin ninguno de 20, el más viejo de 14 o más",
         RZ.elegir_tema(usos({"suelo": 15, "tierra": 17}), {"suelo": {}, "tierra": {}}, hoy.date()) == "tierra")
chequear("con menos de 14 días no repite", RZ.elegir_tema(usos({"suelo": 13}), {"suelo": {}}, hoy.date()) is None)
disp = RZ.temas_disponibles(RZ.datos_argenfields(), hoy.date())
chequear("los 18 temas tienen datos", not [t for t in RZ.ORDEN if t not in disp and t != "magyp"])

# La actualización mensual suma: no pisa la historia
v = {"chivilcoy": {"soja": [["2023/24", 1], ["2024/25", 2]]}}
n = TA.unir_rindes(v, {"chivilcoy": {"soja": [["2024/25", 3]]}})
chequear("los rindes nuevos se suman a los viejos", n["chivilcoy"]["soja"] == [["2023/24", 1], ["2024/25", 3]])
f = TA.unir_ficha({"lluvia": 990, "rindes": {"soja": {"promedio": 30, "serie": [["2023/24", 1, 2]]}}},
                  {"lluvia": None, "productividad": 70, "rindes": {"soja": {"promedio": 31, "serie": []}}})
chequear("una ficha con huecos no borra lo guardado", f["lluvia"] == 990 and f["productividad"] == 70
         and f["rindes"]["soja"] == {"promedio": 31, "serie": [["2023/24", 1, 2]]})

# ── 4. Facebook: dos fotos con portada por día ───────────────────────────────
suceso, tiempo, granos = {"suceso": True}, {"tema_doc": "clima"}, {"tema_doc": "precios"}
RAYO = "Un rayo mató a siete vacunos"
chequear("un suceso va como foto", PU.toca_foto_facebook(suceso, 0, hoy, RAYO)
         and PU.toca_foto_facebook(suceso, 1, hoy, RAYO))
chequear("un asado marcado como suceso, no",
         not PU.toca_foto_facebook(suceso, 0, hoy, "Asado: cómo cocinar un costillar de 6 kilos a la llama"))
chequear("la tercera del día no", not PU.toca_foto_facebook(suceso, 2, hoy, RAYO))
chequear("el clima, uno solo hasta las 17", PU.toca_foto_facebook(tiempo, 0, hoy)
         and not PU.toca_foto_facebook(tiempo, 1, hoy) and PU.toca_foto_facebook(tiempo, 1, hoy.replace(hour=18)))
chequear("los granos no", not PU.toca_foto_facebook(granos, 0, hoy))
os.environ["AGRO_FB_FOTOS_DIA"] = "0"
chequear("AGRO_FB_FOTOS_DIA=0 la apaga", not PU.toca_foto_facebook(suceso, 0, hoy, RAYO))
os.environ.pop("AGRO_FB_FOTOS_DIA")
mem = {"elegidas": [
    {"cuando": "2026-12-27T07:00", "publicado": {"facebook": {"id": "1", "formato": "foto"}}},
    {"cuando": "2026-12-27T10:00", "publicado": {"facebook": {"omitido": "x"}}},
    {"cuando": "2026-12-27T10:30", "publicado": {"facebook": {"error": "x"}}},
    {"cuando": "2026-12-27T12:00", "publicado": {"estado": "publicando"}}, {"cuando": "2026-12-27T12:00"},
    {"cuando": "2026-12-26T12:00", "publicado": {"facebook": {"id": "2", "formato": "foto"}}}]}
chequear("cuenta solo las fotos de hoy", PU.fotos_facebook_de(mem, hoy) == 1)

portada = Path(tempfile.mkdtemp()) / "p.jpg"
portada.write_bytes(b"x")
pieza = {"fb_foto": True, "portada": str(portada),
         "guion": {"titular": "T", "descripcion": "Texto del posteo", "hashtags": ["#Campo"]}}
enviados = []
NPA.publicar_foto_facebook = lambda jpg, msj: enviados.append((jpg, msj)) or {"id": "9"}
PU.lugar_facebook = lambda reserva=0, **k: None
r = PU.foto_facebook(pieza, "https://sitio/n/x", log=lambda *a: None)
chequear("sale la portada con texto y link", r == {"id": "9", "formato": "foto"} and enviados[0][0] == portada
         and "Texto del posteo" in enviados[0][1] and "/n/x" in enviados[0][1])
chequear("si no le toca, sigue como siempre", PU.foto_facebook(dict(pieza, fb_foto=False), "") is None)
chequear("los reels de datos no pasan por acá", PU.foto_facebook(dict(pieza, datos=True), "") is None)
PU.lugar_facebook = lambda reserva=0, **k: {"omitido": "lleno"}
chequear("con la página llena no publica", PU.foto_facebook(pieza, "", log=lambda *a: None) == {"omitido": "lleno"}
         and len(enviados) == 1)


def _falla(*a):
    raise RuntimeError("caída")


NPA.publicar_foto_facebook, PU.lugar_facebook = _falla, lambda reserva=0, **k: None
chequear("una falla de Facebook no frena lo demás", "error" in PU.foto_facebook(pieza, "", log=lambda *a: None))

print(f"--- {bien}/{bien + mal} correctos ---")
sys.exit(1 if mal else 0)
