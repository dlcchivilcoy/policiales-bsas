# -*- coding: utf-8 -*-
"""Los policiales se leen al otro día (reels/dia.py): el nombre del día y las alertas vencidas. Sin red.

    venv\\Scripts\\python.exe tools\\test_dia.py
"""
import os
import sys
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.stdout.reconfigure(encoding="utf-8")
os.environ.pop("POL_DIA_NOMBRE", None)
from reels import dia as D  # noqa: E402
from reels import guion as G  # noqa: E402

fallas, total = [], 0


def chequear(nombre, condicion):
    global total
    total += 1
    print(("OK " if condicion else "MAL") + " " + nombre)
    if not condicion:
        fallas.append(nombre)


AR = timezone(timedelta(hours=-3))
MARTES = date(2027, 1, 5)
for antes, despues in {
    "Se prendió fuego una camioneta esta madrugada en Chacabuco": "Se prendió fuego una camioneta en la madrugada del martes en Chacabuco",
    "Esta tarde chocaron dos motos": "En la tarde del martes chocaron dos motos",
    "Ocurrió durante esta mañana": "Ocurrió durante la mañana del martes",
    "Chocaron esta madrugada de martes": "Chocaron en la madrugada de martes",
    "Chocaron este mediodía en Perón y Alem": "Chocaron al mediodía del martes en Perón y Alem",
    "Hoy a la mañana robaron una moto": "Este martes a la mañana robaron una moto",
    "Fue detenido hoy": "Fue detenido este martes",
    "Fue detenido hoy martes a las 8": "Fue detenido este martes a las 8",
    "En la madrugada de hoy": "En la madrugada del martes",
    "Citaron a declarar para hoy": "Citaron a declarar para el martes",
    "Lo asaltaron ayer por la tarde": "Lo asaltaron el lunes por la tarde",
    "En la noche de ayer": "En la noche del lunes",
    "Anoche hubo una pelea": "El lunes a la noche hubo una pelea",
    "Chocaron durante la madrugada de este martes": "Chocaron durante la madrugada de este martes",
    "Sigue prófugo hasta hoy": "Sigue prófugo hasta hoy",
    "Hoy en día vive en Bragado": "Hoy en día vive en Bragado",
    "La víctima dijo: «Hoy volví a nacer»": "La víctima dijo: «Hoy volví a nacer»",
    "Lo hallaron el lunes 30 de diciembre": "Lo hallaron el miércoles 30 de diciembre",
    "Fue el martes 5 de enero de 2027": "Fue el martes 5 de enero de 2027",
    "Juicio desde el lunes 1 de marzo": "Juicio desde el lunes 1 de marzo",
    "Volverá mañana por la mañana": "Volverá mañana por la mañana",
}.items():
    r = D.con_nombre(antes, MARTES)
    chequear(f"«{antes}» → «{r}»", r == despues)
chequear("el domingo: ayer es sábado y el lunes, ayer es domingo",
         D.con_nombre("ayer", date(2027, 1, 3)) == "el sábado" and D.con_nombre("ayer", date(2027, 1, 4)) == "el domingo")
nota = {"publicado": "2027-01-06T01:30:00", "titulo": "Chocaron esta noche", "resumen": "Hoy chocaron dos autos en Bragado."}
chequear("el día sale de la hora argentina de la nota (01:30 UTC del miércoles = martes)", D.dia_de(nota) == MARTES)
chequear("sin fecha, el día de la corrida; a la 01:00 sigue siendo el que terminó",
         D.dia_de({}, datetime(2027, 1, 6, 1, 0, tzinfo=AR)) == MARTES)
g = G._salida_ia({"titular": "Chocaron hoy dos autos", "bajada": "Fue esta tarde en Bragado.", "nota_web": "Fue hoy. " * 30,
                  "laminas": [{"titulo": "Qué pasó hoy", "texto": "Dos autos chocaron esta tarde en el centro de la ciudad."}] * 3,
                  "datos_clave": ["esta tarde"]}, "gemini", dict(nota, localidad="Bragado"))
chequear("titular, bajada, nota, láminas y datos quedan con el nombre del día",
         g["titular"] == "Chocaron este martes dos autos" and g["bajada"] == "Fue en la tarde del martes en Bragado."
         and "hoy" not in g["nota_web"].lower() and g["laminas"][0]["texto"].startswith("Dos autos chocaron en la tarde del martes")
         and g["datos_clave"] == ["en la tarde del martes"])
chequear("a la IA se le avisa qué día es y que se lee al otro", "martes 05/01/2027 (el día anterior fue lunes 04/01" in D.pedido(nota) and "DÍA SIGUIENTE" in D.pedido(nota))

noche = datetime(2027, 1, 5, 23, 40, tzinfo=AR)
v = lambda t, b="", ahora=noche: bool(D.alerta_vencida({"titular": t, "bajada": b}, "", ahora))   # noqa: E731
chequear("alerta del martes: el miércoles ya venció, no sale", v("Rige una alerta amarilla por tormentas para este martes"))
chequear("alerta que sigue el miércoles: sale", not v("Alerta naranja por tormentas", "Rige hasta el miércoles a la noche."))
chequear("alerta por «mañana»: sale; «esta mañana» no alcanza", not v("Alerta amarilla por tormentas", "Seguirá mañana.")
         and v("Alerta amarilla por tormentas", "Se emitió esta mañana.") and v("Alerta amarilla por tormentas", "Se emitió a la mañana."))
chequear("los daños de un temporal sí salen", not v("Temporal en Chacabuco: 55 milímetros de lluvia, evacuados y cortes de luz")
         and not v("Cayó granizo en Chacabuco y sigue la alerta por tormentas"))
chequear("un choque nunca se frena por esto", not v("Volcó una camioneta en la Ruta 5 en plena alerta por tormentas"))
chequear("pasada la medianoche cuenta el mismo día", v("Alerta amarilla por tormentas para este martes", "", datetime(2027, 1, 6, 0, 30, tzinfo=AR)))
os.environ["POL_DIA_NOMBRE"] = "0"
chequear("POL_DIA_NOMBRE=0 lo apaga", D.aplicar({"titular": "hoy"}, {})["titular"] == "hoy" and D.pedido(nota) == ""
         and not v("Rige una alerta amarilla por tormentas para este martes"))
os.environ.pop("POL_DIA_NOMBRE")
print(f"\n{total - len(fallas)}/{total}")
sys.exit(1 if fallas else 0)
