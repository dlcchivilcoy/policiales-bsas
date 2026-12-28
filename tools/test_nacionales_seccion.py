"""La sección de las notas de Chivilcoy que trae la corrida nacional (28/12/2026: la web ya no tiene Nacionales
ni las de variedad). Sin red.  python tools/test_nacionales_seccion.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.stdout.reconfigure(encoding="utf-8")
from nacionales import pasada as PA  # noqa: E402
from reels import web as WEB  # noqa: E402

bien = total = 0


def chequear(que, ok):
    global bien, total
    total += 1
    bien += bool(ok)
    print(("ok   " if ok else "MAL  ") + que)


def sec(titulo):
    return PA.seccion_local({"guion": {"titular": titulo}})


chequear("una fábrica que cierra va a Locales",
         sec("Cierra una fábrica de calzado en Chivilcoy") == WEB.LOCALES_ID)
chequear("el Gordo de Navidad va a Locales", sec("Chivilcoy ganó 100 millones en el Gordo") == WEB.LOCALES_ID)
chequear("los juzgados pedidos van a Locales",
         sec("Reclaman órganos judiciales en Chivilcoy por la suba de causas") == WEB.LOCALES_ID)
chequear("la banda del túnel va a Policiales",
         sec("Cayó el líder de la banda del túnel e investigan un plan de robo en Chivilcoy") == WEB.POLICIALES_ID)
chequear("un choque va a Policiales", sec("Murió un joven en un choque en Chivilcoy") == WEB.POLICIALES_ID)
chequear("la que no es de Chivilcoy queda sin sección a la vista", sec("ANSES: quiénes cobran hoy") == "")

enviado = {}
PA.WEB.publicar = lambda pedir, pieza, yt, respaldo, categorias=None: enviado.update(c=categorias) or {}
base = {"nota": {}, "url_original": "https://x", "foto": {"url": "u", "archivo": "a"}, "portada_web": "p"}
PA.publicar_web(dict(base, guion={"titular": "Chivilcoy, bajo alerta"}))
chequear("publicar_web: Chivilcoy → Locales, y sigue fuera de la portada",
         enviado["c"] == [WEB.LOCALES_ID, WEB.NACIONALES_AUTO_ID])
PA.publicar_web(dict(base, guion={"titular": "Dólar hoy"}))
chequear("publicar_web: el resto, como siempre", enviado["c"] == [WEB.NACIONALES_ID, WEB.NACIONALES_AUTO_ID])
chequear("ningún texto manda a la sección que ya no está", "/seccion/" not in PA.SECCION_WEB
         and "sección Nacionales" not in PA.caption_carrusel(["Uno"], PA.datetime(2026, 12, 29))
         and PA.SECCION_WEB in PA.texto_album_facebook(["Uno"], PA.datetime(2026, 12, 29)))
print(f"--- {bien}/{total} correctos ---")
sys.exit(bien != total)
