# -*- coding: utf-8 -*-
"""La franja de 00:00 a 02:00 de policiales: escala de importancia, un lugar distinto por carrusel y horarios. Sin red.

    venv\\Scripts\\python.exe tools\\test_escala.py
"""
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.stdout.reconfigure(encoding="utf-8")
for _k in ("POL_ESCALA", "POL_POR_LUGAR", "MAX_POLICE_REELS_PER_PASS", "FILA_POR_PASADA"):
    os.environ.pop(_k, None)

from reels import cupo as CUPO  # noqa: E402
from reels import escala as E  # noqa: E402
from reels import flujo as FL  # noqa: E402
from reels import publicador as PUB  # noqa: E402
from reels import turnos as T  # noqa: E402
from scraper import run as SR  # noqa: E402

fallas, total = [], 0


def chequear(nombre, condicion):
    global total
    total += 1
    print(("OK " if condicion else "MAL") + " " + nombre)
    if not condicion:
        fallas.append(nombre)


AR = timezone(timedelta(hours=-3))
CASOS = {
    "Hallaron asesinado a un hombre de 78 años en Pehuajó": "asesinato",
    "Una mujer de 33 años fue asesinada por su expareja que tenía restricción": "asesinato",
    "Detuvieron a la madre, la abuela y un tío por la muerte de una niña": "asesinato",
    "Murió un hombre de 76 años tras una feroz pelea familiar en el Barrio San Cayetano": "asesinato",
    "Murió de un disparo accidental mientras carneaban un chancho": "muerte",
    "Un jubilado de 87 años murió tras ser atacado por tres perros pitbull en Chacabuco": "muerte",
    "Hallaron sin vida a un vecino de 33 años en una vivienda de Chacabuco": "muerte",
    "Murió un motociclista al chocar contra una columna en el Acceso Hipólito Yrigoyen": "accidente_fatal",
    "Piden seis años de prisión para Francisco Stechina por la muerte de Ramiro Albornoz": "causa_judicial",
    "Sigue preso el único acusado por el crimen del productor rural": "causa_judicial",
    "Femicidio: trasladaron a General Alvear al acusado por el crimen de Tamara Peralta": "causa_judicial",
    "Detuvieron al acusado por el crimen de un jubilado": "asesinato",
    "Video del ataque de un enfermero drogado a su compañera en el hospital": "ataque",
    "Profundo pesar por el fallecimiento del periodista": "otro",
    "Enfermero drogado intentó apuñalar a su compañera en un hospital de Mercedes": "ataque",
    "Dos allanamientos por intento de homicidio y daño": "ataque",
    "Demoraron a un hombre de 53 años por violar una perimetral y amenazar a su expareja": "violencia_genero",
    "Junín: buscan desesperadamente a una mujer de 53 años y a un adolescente": "desaparecido",
    "Volcó una camioneta en la Ruta 5 bajo la lluvia y el chofer fue hospitalizado": "accidente",
    "Felipe Fort volcó con su camioneta en la Ruta 5 entre 9 de Julio y Carlos Casares": "accidente",
    "Emiten alerta naranja por tormentas fuertes para la madrugada del domingo": "clima",
    "Dos aprehendidos por tenencia de marihuana y una moto incautada": "narcotrafico",
    "Se prendió fuego un auto en plena marcha en Chacabuco": "incendio",
    "Tres detenidos con armas de fuego en un campo de Bragado": "operativo",
    "Mataron dos terneros de 240 kilos en un campo ubicado sobre el camino Fantasma": "robo",
    "Robaron la moto del Globo de la Muerte a un circo": "robo",
    "Robaron una moto Rouser en la zona de Levalle al 100": "robo",
    "Aprehendieron a un joven de 18 años tras esclarecer un hurto domiciliario": "hurto",
    "Detuvieron en Junín a un hombre de 41 años acusado de abuso sexual": "abuso_sexual",
    "Cinco detenidos por robos, violación de domicilio y desobediencia": "robo",
    "Usurpando la identidad del sobrino, intentaron estafar a su padre": "estafa",
}
for titular, esperada in CASOS.items():
    sub = E.subcategoria(titular)
    chequear(f"{esperada}: «{titular[:62]}»" + ("" if sub == esperada else f" (dio {sub})"), sub == esperada)
chequear("si el titular no dice qué pasó, se mira la bajada",
         E.subcategoria("Detuvieron a un hombre en Junín", "Tenía cocaína para la venta") == "narcotrafico")
orden = sorted(E.ESCALA, key=E.puntos, reverse=True)
chequear("la escala: el asesinato primero; robo y hurto, últimos (después solo el suicidio, por cuidado)",
         orden[0] == "asesinato" and orden[-3:] == ["robo", "hurto", "suicidio"])
chequear("cada subcategoría tiene su nombre", set(E.NOMBRES) == set(E.ESCALA))


def pz(n, lugar, titular, viral=5, **k):
    return {"url_original": f"https://a/{n}", "orden": n, "viral": viral, "guion": {"titular": titular},
            "geo": {"nombre": lugar}, **k}


def sale(lote, n=5, ledger=None, reservadas=frozenset()):
    entran, fuera = PUB.solo_las_que_entran([(p, "") for p in lote], ledger or {}, n, frozenset(), reservadas)
    return [p["orden"] for p, _m in entran], fuera


NOCHE = [pz(1, "Chacabuco", "Robaron una moto en Chacabuco", 9, tenia_video=True, video_seg=40),
         pz(2, "Bragado", "Se prendió fuego un auto en Bragado"),
         pz(3, "Alberti", "Chocaron dos motos en Alberti"),
         pz(4, "Mercedes", "Mataron a un hombre a tiros en Mercedes", 3),
         pz(5, "Suipacha", "Allanaron una casa por venta de drogas en Suipacha"),
         pz(6, "Chacabuco", "Apuñalaron a un joven en Chacabuco", 4),
         pz(7, "Navarro", "Hurtaron herramientas en un galpón de Navarro", 10)]
chequear("cinco lugares distintos, del asesinato para abajo (y de Chacabuco, el ataque y no el robo con video)",
         sale(NOCHE)[0] == [4, 6, 5, 3, 2])
s, fuera = sale([NOCHE[0], NOCHE[5], NOCHE[1], pz(8, "Chacabuco", "Robaron una bicicleta en Chacabuco")])
chequear("con pocos lugares se completa: hasta 2 del mismo y nunca seguidos si queda otro", s == [6, 2, 1] and len(fuera) == 1)
os.environ["POL_POR_LUGAR"] = "1"
chequear("POL_POR_LUGAR=1: un solo hecho por lugar", sale([NOCHE[0], NOCHE[5], NOCHE[1]])[0] == [6, 2])
os.environ.pop("POL_POR_LUGAR")
chequear("una sola ciudad: salen 2 y no 5", len(sale([pz(i, "Chacabuco", "Robaron una moto") for i in range(1, 6)])[0]) == 2)
chequear("el mismo lugar no va dos veces seguidas mientras quede otro",
         E.en_orden([(9, "a1"), (8, "a2"), (7, "b1")], lambda x: x[0]) == ["a1", "b1", "a2"])
hecho = {r: {"estado": "ok"} for r in ("instagram", "facebook", "youtube")}
s, _f = sale(NOCHE, 3, {PUB._clave(NOCHE[3]): hecho}, frozenset({PUB._clave(NOCHE[3])}))
chequear("corrida repetida: el lugar que ya salió esa noche no se repite", s == [4, 6, 5, 3])
os.environ["POL_ESCALA"] = "0"
chequear("POL_ESCALA=0: vuelve el orden de antes", not E.activa() and sale(NOCHE)[0] == sorted(sale(NOCHE)[0]))
os.environ.pop("POL_ESCALA")
base = {"imagen": "x", "score_keywords": 20}
chequear("al armar: el asesinato con foto le gana al robo con video",
         FL._puntaje(dict(base, titulo="Mataron a un hombre a tiros")) > FL._puntaje(dict(base, titulo="Robaron una moto", video="v")))

pid = CUPO.pasada_id(CUPO.PASADAS_AR, datetime(2027, 1, 4, 23, 31, tzinfo=AR))
fila = T.Fila(pid, token="")
hm = lambda ts: [f"{t:%H:%M}" for _k, t in ts]   # noqa: E731
chequear("turnos: 00:00, 00:30, 01:00, 01:30 y 02:00",
         hm(T.plan_policiales(fila, 5, datetime(2027, 1, 4, 23, 45, tzinfo=AR))) == ["00:00", "00:30", "01:00", "01:30", "02:00"])
chequear("si la corrida arranca tarde salen menos, y nunca después de las 02:00",
         hm(T.plan_policiales(fila, 5, datetime(2027, 1, 5, 1, 10, tzinfo=AR))) == ["01:30", "02:00"]
         and T.plan_policiales(fila, 5, datetime(2027, 1, 5, 2, 40, tzinfo=AR)) == [])
chequear("a la 01:00 sigue siendo la pasada de anoche",
         CUPO.pasada_id(CUPO.PASADAS_AR, datetime(2027, 1, 5, 1, 0, tzinfo=AR)) == pid == "2027-01-04T23:30")


def en_hoy(ahora, publicado):
    real, SR._ahora_ar = SR._ahora_ar, lambda: ahora
    try:
        return SR._en_ventana(publicado.isoformat(), "hoy")
    finally:
        SR._ahora_ar = real


tarde, ayer = datetime(2027, 1, 4, 18, 0, tzinfo=AR), datetime(2027, 1, 3, 23, 50, tzinfo=AR)
chequear("noticias de «hoy» a las 23:30: las del día y no las de ayer",
         en_hoy(datetime(2027, 1, 4, 23, 30, tzinfo=AR), tarde) and not en_hoy(datetime(2027, 1, 4, 23, 30, tzinfo=AR), ayer))
chequear("noticias de «hoy» a las 00:40: siguen valiendo las del día que terminó, y las de recién",
         en_hoy(datetime(2027, 1, 5, 0, 40, tzinfo=AR), tarde) and not en_hoy(datetime(2027, 1, 5, 0, 40, tzinfo=AR), ayer)
         and en_hoy(datetime(2027, 1, 5, 0, 40, tzinfo=AR), datetime(2027, 1, 5, 0, 20, tzinfo=AR)))
with open(os.path.join(SR.RAIZ, ".github", "workflows", "reels.yml"), encoding="utf-8") as _f:
    yml = _f.read()
chequear("el respaldo de GitHub está a las 23:30 (02:30 UTC) y el workflow pasa los interruptores",
         '- cron: "30 2 * * *"' in yml and "vars.POL_POR_LUGAR" in yml and yml.count("vars.POL_ESCALA") == 2)

print(f"\n{total - len(fallas)}/{total}")
sys.exit(1 if fallas else 0)
