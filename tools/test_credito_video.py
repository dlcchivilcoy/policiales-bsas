"""El crédito del medio en el video y no en el texto de los reels de prueba (30/12/2026, reels/credito_video.py)."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
for _k in ("POL_FUENTE", "PRUEBA_CREDITO_VIDEO"):
    os.environ.pop(_k, None)

from aprendiz import datos as AD
from aprendiz import modelo as M
from nacionales import pasada as PA
from nacionales import prueba as NP
from reels import credito_video as CV
from reels import reel_bot as R

BIEN, MAL = [], []


def chequear(nombre, condicion):
    (BIEN if condicion else MAL).append(nombre)
    print(("OK " if condicion else "MAL") + " " + nombre)


chequear("leyenda", CV.texto("Infobae") == "Fuente y video: Infobae")
chequear("leyenda con el video de otro medio", CV.texto("TN", "Clarín") == "Fuente: TN · Video: Clarín")
chequear("sin medio, sin leyenda", CV.texto("") == "")

G = {"titular": "Robo piraña en una heladería", "descripcion": "Un grupo de jóvenes entró a robar.", "bajada": "",
     "hashtags": ["#Quilmes"], "seccion": "Policiales"}
with tempfile.TemporaryDirectory() as t:
    mp4 = Path(t) / "reel.mp4"
    pieza = {"guion": G, "nota": {"fuente": "TN", "url": "https://tn.com.ar/x"}, "video": {"archivo": str(mp4)},
             "url_original": "https://tn.com.ar/x"}
    cap = NP.caption_prueba(pieza)
    v, texto, donde = NP.para_instagram(pieza, cap, poner_fn=lambda a, l, d: d)
    chequear("Instagram: la copia con el crédito y el texto sin la línea",
             v.name == "reel_ig.mp4" and donde == "video" and "Fuente:" not in texto and "🎥" not in texto
             and "#Quilmes" in texto)
    v, texto, donde = NP.para_instagram(pieza, cap, poner_fn=lambda a, l, d: None)
    chequear("si no se pudo estampar, el crédito vuelve al texto", v == mp4 and texto == cap and donde == "texto")
    os.environ["PRUEBA_CREDITO_VIDEO"] = "0"
    chequear("PRUEBA_CREDITO_VIDEO=0 deja todo como antes", NP.para_instagram(pieza, cap) == (mp4, cap, "texto"))
    os.environ.pop("PRUEBA_CREDITO_VIDEO")

    # Lo que sale a cada red, con los publicadores falsos.
    visto = {}
    guardados = PA.dejar_reel_prueba, PA.publicar_reel_prueba_url, NP.publicar_facebook, NP.publicar_short, CV.poner
    PA.dejar_reel_prueba = lambda f, c, m, p="": visto.update(ig=Path(f).name, cap_ig=c) or {"video_url": "u", "caption": c}
    PA.publicar_reel_prueba_url = lambda u, c, p="": visto.update(cap_pub=c) or {"id": "1"}
    NP.publicar_facebook = lambda p, c: visto.update(fb=c, fb_v=Path(p["video"]["archivo"]).name) or {"id": "2"}
    NP.publicar_short = lambda p, a, o: visto.update(yt=Path(p["video"]["archivo"]).name) or {"id": "3"}
    CV.poner = lambda a, l, d: d
    res = NP.publicar_prueba(pieza, cap, "policiales", 0)
    PA.dejar_reel_prueba, PA.publicar_reel_prueba_url, NP.publicar_facebook, NP.publicar_short, CV.poner = guardados
    chequear("a Instagram: la copia y el texto limpio", visto["ig"] == "reel_ig.mp4" and "Fuente" not in visto["cap_ig"]
             and visto["cap_pub"] == visto["cap_ig"] and res["credito"] == "video")
    chequear("Facebook sigue con la línea y el Short con el video de siempre",
             "📰 Fuente: TN" in visto["fb"] and visto["yt"] == visto["fb_v"] == "reel.mp4")

    # El video de verdad, en los dos tamaños.
    ff = R.motor()._ffmpeg()
    for ancho, alto, y in ((1080, 1350, CV.Y_45), (1080, 1920, CV.Y_916)):
        subprocess.run([ff, "-nostdin", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=white:s={ancho}x{alto}:r=30:d=10",
                        "-f", "lavfi", "-i", "sine=d=10", "-shortest", "-preset", "ultrafast", str(mp4)], check=True)
        copia = CV.poner(mp4, CV.texto("La Nación"), Path(t) / f"c{alto}.mp4")
        from PIL import Image
        luz = []
        for seg in (2, 8):
            c = R.motor().frame_at(copia, seg, Path(t) / f"q{seg}.jpg")
            luz.append(Image.open(c).convert("L").crop((CV.X + 20, y + 3, CV.X + 200, y + 9)).resize((1, 1)).getpixel((0, 0)))
        chequear(f"{ancho}x{alto}: la leyenda está durante la nota y no en la placa final", luz[0] < 160 and luz[1] > 240)
        chequear(f"{ancho}x{alto}: conserva el sonido y el tamaño",
                 R.motor().has_audio(copia) and R.dimensiones(copia) == (ancho, alto))
    chequear("un video roto no frena el reel", CV.poner(Path(t) / "no.mp4", "x", Path(t) / "z.mp4") is None)

# El aprendiz
base = {"circuito": "nacional", "prueba_ig": True, "cuando": "2026-12-23T16:00:00-03:00"}
chequear("aprendiz: no cuenta los que llevaban la línea", M.frenado_por_el_texto(base))
chequear("aprendiz: sí los anteriores", not M.frenado_por_el_texto(dict(base, cuando="2026-12-20T16:00:00-03:00")))
chequear("aprendiz: sí los que llevan el crédito en el video", not M.frenado_por_el_texto(dict(base, credito="video")))
chequear("aprendiz: la zona y el agro no cambian", not M.frenado_por_el_texto(dict(base, circuito="zona"))
         and not M.frenado_por_el_texto(dict(base, circuito="agro")))
fila = AD.de_nacional("https://tn.com.ar/x", {"prueba": "policiales", "titular": "Robo", "ig_prueba": {
    "estado": "ok", "id": "9", "cuando": "2026-12-31T16:00:00-03:00", "credito": "video"}})
chequear("aprendiz: el renglón guarda dónde fue el crédito", fila["credito"] == "video" and not M.frenado_por_el_texto(fila))

print(f"\n--- {len(BIEN)}/{len(BIEN) + len(MAL)} correctos ---")
sys.exit(1 if MAL else 0)
