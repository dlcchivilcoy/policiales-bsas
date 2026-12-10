# -*- coding: utf-8 -*-
"""10/12/2026, el editor: «los reels sin audio de voz ni subtítulos, y que tengan sentido: si habla de abigeato o
robos no pongas imágenes de una cosechadora; si pegás videos, que hablen de la misma temática». Sin red.

    python tools/test_coherencia.py
"""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.stdout.reconfigure(encoding="utf-8")
for v in ("FOTO_CONTROL", "FINDE_SUBTITULOS", "FINDE_CON_VOZ", "AGRO_FADA_VOZ", "VIDEO_CONTROL"):
    os.environ.pop(v, None)

from agro import banco_video as BV  # noqa: E402
from agro import fada as FA  # noqa: E402
from agro import imagen as IMG  # noqa: E402
from agro import pasada as PA  # noqa: E402
from finde import video as V  # noqa: E402
from reels import control_video as CV  # noqa: E402

fallas, total = [], 0


def chequear(nombre, condicion):
    global total
    total += 1
    print(("OK  " if condicion else "MAL ") + nombre)
    if not condicion:
        fallas.append(nombre)


# --- sin voz ni subtítulos -------------------------------------------------------------------------
chequear("subtítulos apagados de fábrica", not V.subtitulos())
os.environ["FINDE_SUBTITULOS"] = "1"
chequear("FINDE_SUBTITULOS=1 los vuelve", V.subtitulos())
os.environ.pop("FINDE_SUBTITULOS")
chequear("voz apagada de fábrica (finde y FADA)",
         (os.environ.get("FINDE_CON_VOZ") or "0") != "1" and FA._var("AGRO_FADA_VOZ", "0") != "1")

# --- el video de fondo de los informes, solo si es del tema -----------------------------------------
chequear("informe de impuestos: sin cosechadora de fondo",
         FA.video_coherente("cosecha", "Cuánto se lleva el Estado de cada 100 pesos de impuestos") == "")
chequear("precio del tomate: sin «campo» de fondo", FA.video_coherente("campo", "El tomate, 5 veces más caro en góndola") == "")
chequear("precio de la carne: vacas", FA.video_coherente("ganado", "El precio de la carne vacuna subió 4%") == "ganado")
chequear("la leche: tambo", FA.video_coherente("tambo", "El tambero cobra 400 pesos por litro de leche") == "tambo")
chequear("«ninguno» o algo raro: fondo liso", FA.video_coherente("ninguno", "x") == "" and FA.video_coherente(None, "x") == "")
chequear("el pedido a la IA exige un solo tema", "UN SOLO TEMA" in FA.SISTEMA and '"ninguno"' in FA.SISTEMA)

# --- el banco de videos ilustrativos: nunca debajo de un policial ------------------------------------
chequear("abigeato: ningún video ilustrativo", BV.tags_de("Abigeato: robaron 40 vacas en un campo de Alberti", "ganaderia") == [])
chequear("robo de maquinaria: ninguno", BV.tags_de("Detuvieron a dos hombres por el robo de una sembradora", "maquinaria") == [])
chequear("una cosecha récord sí lleva cosecha", BV.tags_de("Récord de cosecha de trigo en la zona", "agro")[0] == "cosecha")

# --- el banco de imágenes: nunca de otro tema ---------------------------------------------------------
with tempfile.TemporaryDirectory() as d:
    real = IMG.BANCO
    try:
        IMG.BANCO = Path(d)
        (IMG.BANCO / "maquinaria").mkdir()
        (IMG.BANCO / "maquinaria" / "cosechadora.jpg").write_bytes(b"x")
        chequear("subtema sin imágenes: ninguna (antes, la de otro tema)", IMG.del_banco("ganaderia", "x") == "")
        chequear("del subtema sí", IMG.del_banco("maquinaria", "x").endswith("cosechadora.jpg"))
    finally:
        IMG.BANCO = real

# --- la foto: que muestre el tema ---------------------------------------------------------------------
no = lambda f, t, x: {"corresponde": False, "que_muestra": "una cosechadora en un lote"}  # noqa: E731
si = lambda f, t, x: {"corresponde": True, "que_muestra": "vacas en un corral"}  # noqa: E731
r = CV.foto_del_tema("f.jpg", "Robaron 40 vacas", "", mirar_fn=no)
chequear("la cosechadora en un abigeato se descarta", not r["ok"] and "cosechadora" in r["motivo"])
chequear("las vacas en un abigeato pasan", CV.foto_del_tema("f.jpg", "Robaron 40 vacas", "", mirar_fn=si)["ok"])


def caida(*a):
    raise RuntimeError("cuota")


chequear("si la IA no contesta, pasa (y queda anotado)", CV.foto_del_tema("f.jpg", "x", "", mirar_fn=caida)["ok"])
os.environ["FOTO_CONTROL"] = "0"
chequear("FOTO_CONTROL=0 lo apaga", CV.foto_del_tema("f.jpg", "x", "", mirar_fn=no)["ok"])
os.environ.pop("FOTO_CONTROL")

with tempfile.TemporaryDirectory() as d:
    destino = Path(d) / "img.jpg"

    def bajar(url, foto):
        from PIL import Image
        Image.new("RGB", (1400, 900), (90, 120, 60)).save(foto)
        return True

    rep = {"id": "a1", "titulo": "Robaron 40 vacas en Alberti", "fuente": "Un medio", "tipo_fuente": "medio"}
    os.environ["AGRO_IMAGEN_IA"] = "0"
    r = IMG.elegir(rep, "https://medio/foto.jpg", "", destino, bajar=bajar, mirar=lambda f: False,
                   tema_fn=lambda *a: {"ok": False, "motivo": "la foto no muestra el tema de la nota: una cosechadora"})
    chequear("agro: la foto original de otro tema no sale (la pieza busca otra o no sale)",
             not r.get("archivo") and "cosechadora" in r["motivo"])
    r = IMG.elegir(rep, "https://medio/foto.jpg", "", destino, bajar=bajar, mirar=lambda f: False,
                   tema_fn=lambda *a: {"ok": True})
    chequear("agro: la foto del tema sale", r.get("origen") == "fuente")
    os.environ.pop("AGRO_IMAGEN_IA")

# --- el video de la nota en los reels de agro: controlado --------------------------------------------
llamado = {}
_orig = (CV.controlar,)
CV.controlar = lambda clip, *a, **k: llamado.setdefault("si", True) and {"ok": False, "motivo": "de otra nota"}
import reels.flujo as FL  # noqa: E402
import reels.reel_bot as RB  # noqa: E402

_bv, _mt = FL._bajar_video, RB.motor


class _M:
    def duration_seconds(self, c):
        return 20.0


with tempfile.TemporaryDirectory() as d:
    def bajar_video(url, destino):
        Path(destino).write_bytes(b"x" * 100)
        return Path(destino)

    FL._bajar_video, RB.motor = bajar_video, lambda: _M()
    clip = PA._clip_de_la_fuente({"titulo": "Robaron 40 vacas"}, {"video": "https://medio/v.mp4", "cuerpo": "..."},
                                 Path(d) / "base")
    chequear("agro: el video de otra nota se descarta (antes no se controlaba)", clip is None and llamado.get("si"))
FL._bajar_video, RB.motor = _bv, _mt
CV.controlar = _orig[0]

print(f"\n--- {total - len(fallas)}/{total} correctos ---")
sys.exit(1 if fallas else 0)
