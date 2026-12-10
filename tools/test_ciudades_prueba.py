# -*- coding: utf-8 -*-
"""10/12/2026, sin red: las ciudades elegidas para policiales (hasta 71 km, sin San Andrés de Giles) y los
policiales de la zona como reel de prueba en Instagram, con el cupo de prueba repartido (6 zona + 5 nacionales).

    python tools/test_ciudades_prueba.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.stdout.reconfigure(encoding="utf-8")
for v in ("POL_PARTIDOS", "POL_IG_PRUEBA", "NAC_PRUEBA_TOTAL", "NAC_PRUEBA_POLICIALES_CUANTOS", "NAC_PRUEBA_CUANTOS",
          "NAC_PRUEBA_TARDE_CUANTOS", "NAC_PRUEBA_VIRALES_CUANTOS"):
    os.environ.pop(v, None)

from nacionales import prueba as PR  # noqa: E402
from reels import geografia as GEO  # noqa: E402
from reels import publicador as PB  # noqa: E402

fallas, total = [], 0


def chequear(nombre, condicion):
    global total
    total += 1
    print(("OK  " if condicion else "MAL ") + nombre)
    if not condicion:
        fallas.append(nombre)


def entra(lugar):
    return GEO.de_localidad(lugar)["elegible"]


chequear("entran las 10 elegidas", all(entra(x) for x in (
    "Chivilcoy", "Alberti", "Suipacha", "Bragado", "Chacabuco", "Mercedes", "Carmen de Areco", "25 de Mayo",
    "Navarro", "Salto")))
chequear("y los pueblos de esos partidos (Moquehuá, Rawson)", entra("Moquehuá") and entra("Rawson"))
chequear("San Andrés de Giles queda afuera", not entra("San Andrés de Giles"))
chequear("lo de 75 a 100 km también (Junín, Lobos, Luján, 9 de Julio)",
         not any(entra(x) for x in ("Junín", "Lobos", "Luján", "9 de Julio")))
os.environ["POL_PARTIDOS"] = "todos"
chequear("POL_PARTIDOS=todos: solo el radio de 100 km", entra("Junín") and entra("San Andrés de Giles"))
os.environ["POL_PARTIDOS"] = "Chivilcoy,Junín"
chequear("POL_PARTIDOS con otra lista", entra("Junín") and not entra("Bragado"))
os.environ.pop("POL_PARTIDOS")
chequear("los nacionales de prueba priorizan solo las ciudades elegidas",
         PR._zona_cerca().search("robo en bragado") and not PR._zona_cerca().search("robo en san andres de giles"))

# Policiales de la zona → reel de prueba en Instagram.
chequear("de fábrica, policiales en Instagram como reel de prueba", PB.pol_ig_prueba())
llamadas = []
PB.publicar_reel_prueba_instagram = lambda pz, mp4, n: llamadas.append("prueba") or {"id": "1", "prueba": {}}
PB.publicar_instagram = lambda pz, mp4, n: llamadas.append("carrusel") or {"id": "2"}
from pathlib import Path  # noqa: E402

res = PB._publicar_red("instagram", {}, Path("x.mp4"), Path("."), "")
chequear("Instagram sale como reel de prueba, no como carrusel",
         llamadas == ["prueba"] and res.get("formato") == "reel de prueba")
os.environ["POL_IG_PRUEBA"] = "0"
llamadas.clear()
PB._publicar_red("instagram", {}, Path("x.mp4"), Path("."), "")
chequear("POL_IG_PRUEBA=0 vuelve al carrusel", llamadas == ["carrusel"])
os.environ.pop("POL_IG_PRUEBA")

# El cupo de prueba: 6 de la zona + 5 nacionales (3 a la tarde y 2 a las 20).
mem = {"piezas": {}}
chequear("nacionales de prueba: 5 por día (3 a la tarde, 2 a las 20)",
         PR.total_dia() == 5 and PR.cuantos_de("tarde", mem, "2026-12-10") == 3
         and PR.cuantos_de("policiales", mem, "2026-12-10") >= 2)
_hechos = PR.hechos_hoy
PR.hechos_hoy = lambda m, g, d: 3 if g == "tarde" else 0
chequear("con los 3 de la tarde hechos, a las 20 salen 2", PR.cuantos_de("policiales", mem, "2026-12-10") == 2)
PR.hechos_hoy = lambda m, g, d: 1 if g == "tarde" else 0
chequear("si a la tarde salió 1, a las 20 completan 4", PR.cuantos_de("policiales", mem, "2026-12-10") == 4)
PR.hechos_hoy = _hechos

print(f"\n--- {total - len(fallas)}/{total} correctos ---")
sys.exit(1 if fallas else 0)
