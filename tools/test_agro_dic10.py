# -*- coding: utf-8 -*-
"""Los cambios de agro del 10/12/2026 (análisis del 14/11 al 8/12), sin red: Facebook solo con datos y sucesos, el
reel de lluvia no repetido en Facebook, El campo hoy como historia en Instagram y el perfil de partidos apagado.

    python tools/test_agro_dic10.py
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.stdout.reconfigure(encoding="utf-8")
for v in ("AGRO_FB_SOLO_DATOS", "AGRO_DATOS_IG_FEED", "AGRO_PERFIL", "AGRO_VIRALES_FB"):
    os.environ.pop(v, None)

from agro import perfil as PF  # noqa: E402
from agro import publicar as PUB  # noqa: E402
from agro import reel_datos as RD  # noqa: E402
from agro import virales as VI  # noqa: E402

fallas, total = [], 0


def chequear(nombre, condicion):
    global total
    total += 1
    print(("OK  " if condicion else "MAL ") + nombre)
    if not condicion:
        fallas.append(nombre)


noticia = {"score": {"subtema": "ganaderia", "tema_doc": "ganaderia"}, "guion": {"titular": "Récord de exportación de carne"}}
suceso = {"score": {"policial_rural": True}, "guion": {"titular": "Robaron 40 vacas en un campo de Alberti"}}
insolito = {"score": {"suceso": True}, "guion": {"titular": "Un tornado volteó un galpón"}}
datos = {"imagen": {"origen": "datos"}, "guion": {"titular": "¿Quién tiene el mejor trigo de la zona?"}}
chequear("Facebook: la noticia común no va", not PUB.va_a_facebook(noticia))
chequear("Facebook: sucesos y reels de datos sí", PUB.va_a_facebook(suceso) and PUB.va_a_facebook(insolito)
         and PUB.va_a_facebook(datos) and PUB.va_a_facebook({"datos": True}))
os.environ["AGRO_FB_SOLO_DATOS"] = "0"
chequear("AGRO_FB_SOLO_DATOS=0 sube todo", PUB.va_a_facebook(noticia))
os.environ.pop("AGRO_FB_SOLO_DATOS")
chequear("los virales no van a Facebook", not VI.a_facebook())

lluvia = {"guion": {"titular": "¿Cuándo llueve en Chivilcoy y la zona?"}}
chequear("reconoce el reel de lluvia", PUB.es_de_lluvia(lluvia) and PUB.es_de_lluvia({"guion": {"titular": "¿A qué hora llueve en Chivilcoy?"}})
         and PUB.es_de_lluvia({"guion": {"titular": "Tormenta en Chivilcoy: ¿a qué hora llega?"}}) and not PUB.es_de_lluvia(datos))
chequear("lluvia reciente en Facebook: lo que diga la lectura (y si no se puede leer, publica)",
         PUB.lluvia_reciente_en_facebook(lambda: True) and not PUB.lluvia_reciente_en_facebook(lambda: False))

chequear("El campo hoy: en Instagram, historia (no feed)", not RD.ig_feed())
os.environ["AGRO_DATOS_IG_FEED"] = "1"
chequear("AGRO_DATOS_IG_FEED=1 lo vuelve al feed", RD.ig_feed())
os.environ.pop("AGRO_DATOS_IG_FEED")

# publicar(): con historia, Instagram no arma el reel del feed y Facebook sigue.
llamadas = []


class _Cred:
    def __enter__(self):
        os.environ.setdefault("INSTAGRAM_USER_ID", "x")
        os.environ.setdefault("INSTAGRAM_ACCESS_TOKEN", "x")

    def __exit__(self, *a):
        return False


_orig = (PUB.credenciales_agro, RD._historia_instagram, PUB.lugar_facebook)
PUB.credenciales_agro = lambda: _Cred()
RD._historia_instagram = lambda mp4, log=print: llamadas.append("historia ig") or {"id": "h1", "formato": "historia"}
PUB.lugar_facebook = lambda *a, **k: None
from reels import publicador as PB  # noqa: E402

_pf = PB.publicar_facebook
PB.publicar_facebook = lambda pp, mp4, *a: llamadas.append("reel fb") or {"id": "f1"}
res = RD.publicar(Path("x.mp4"), "texto", None, log=lambda *a: None)
chequear("El campo hoy: historia en Instagram y reel en Facebook",
         llamadas == ["historia ig", "reel fb"] and res["instagram"]["formato"] == "historia" and res["facebook"]["id"] == "f1")
PUB.credenciales_agro, RD._historia_instagram, PUB.lugar_facebook = _orig
PB.publicar_facebook = _pf

chequear("perfil de partidos apagado de fábrica", not PF.activo())

print(f"\n--- {total - len(fallas)}/{total} correctos ---")
sys.exit(1 if fallas else 0)
