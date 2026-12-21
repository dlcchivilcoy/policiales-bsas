"""La fuente de la nota y de la foto o el video en el texto de los policiales (21/12/2026, reels/fuente.py)."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.pop("POL_FUENTE", None)

from nacionales import prueba as NP
from reels import fuente as FUENTE
from reels import publicador as PUB

BIEN, MAL = [], []


def chequear(nombre, condicion):
    (BIEN if condicion else MAL).append(nombre)
    print(("OK " if condicion else "MAL") + " " + nombre)


TEXTO = ("Detuvieron a un hombre tras una persecución en Bragado.\n\nLa Policía lo encontró con una moto robada."
         "\n\n📲 Más noticias de Bragado en www.diariolacampaña.com.ar\n\n#Bragado #Policiales #BuenosAires")
PIEZA = {"medio": "www.bragadoinforma.com.ar", "tenia_video": True, "tenia_foto": True,
         "descripcion_tiktok": TEXTO, "guion": {"titular": "Detuvieron a un hombre"}}

ig = PUB.texto_del_posteo(PIEZA, "instagram")
chequear("reel en Instagram: fuente y video del medio, sin «www.»",
         "📰 Fuente: bragadoinforma.com.ar\n🎥 Video: bragadoinforma.com.ar" in ig)
chequear("la fuente va antes del link y de los hashtags, después del texto",
         ig.index("📰") > ig.index("moto robada") and ig.index("📰") < ig.index("📲") < ig.index("#Bragado"))
fb = PUB.texto_del_posteo(PIEZA, "facebook", "https://www.diariolacampaña.com.ar/n/x")
chequear("reel en Facebook: también, con el link de la nota", "🎥 Video: bragadoinforma" in fb and "/n/x" in fb)
chequear("YouTube sin la fuente", "📰" not in PUB.texto_del_posteo(PIEZA, "youtube", "https://x"))
car = PUB.texto_carrusel(PIEZA, "instagram")
chequear("carrusel: «📷 Foto», no video", "📷 Foto: bragadoinforma.com.ar" in car and "🎥" not in car)
chequear("carrusel: «Deslizá» antes de la fuente", car.index("👉") < car.index("📰") < car.index("📲"))
chequear("posteo de foto en Facebook: «📷 Foto»",
         "📷 Foto:" in PUB.texto_del_posteo(PIEZA, "facebook", "", como_foto=True))
chequear("sin video del medio: «📷 Foto»",
         "📷 Foto:" in PUB.texto_del_posteo(dict(PIEZA, tenia_video=False), "instagram"))
chequear("el video no se pudo usar: «📷 Foto»",
         "📷 Foto:" in PUB.texto_del_posteo(dict(PIEZA, avisos=["El video del medio no se pudo usar (x); va la foto."]),
                                            "instagram"))
chequear("sin medio, el texto queda igual", PUB.texto_del_posteo(dict(PIEZA, medio=""), "instagram") == TEXTO)
chequear("no se repite", FUENTE.poner(ig, FUENTE.linea("Otro", "foto")) == ig)
os.environ["POL_FUENTE"] = "0"
chequear("POL_FUENTE=0 la apaga", PUB.texto_del_posteo(PIEZA, "instagram") == TEXTO)
os.environ.pop("POL_FUENTE")

g = {"titular": "Robo piraña en una heladería", "descripcion": "Un grupo de jóvenes entró a robar a una heladería.",
     "bajada": "", "hashtags": ["#Quilmes"], "seccion": "Policiales"}
cap = NP.caption_prueba({"guion": g, "nota": {"fuente": "TN", "url": "https://tn.com.ar/policiales/x"}})
chequear("reel de prueba nacional: fuente y video del medio", "📰 Fuente: TN\n🎥 Video: TN" in cap)
chequear("reel de prueba nacional: sin link de la nota", "/n/" not in cap and "tn.com.ar" not in cap)
cap2 = NP.caption_prueba({"guion": g, "nota": {"url": "https://www.infobae.com/sociedad/policiales/x"}})
chequear("sin «fuente», sale del dominio", "📰 Fuente: Infobae" in cap2)
fb_nac = PUB.texto_del_posteo(dict(descripcion_tiktok=cap, medio="TN", tenia_video=True), "facebook",
                              como_foto=True)
chequear("en Facebook no se duplica", fb_nac.count("📰 Fuente:") == 1)

print("\nEjemplo (carrusel de Instagram):\n" + car)
print(f"\n--- {len(BIEN)}/{len(BIEN) + len(MAL)} correctos ---")
sys.exit(1 if MAL else 0)
