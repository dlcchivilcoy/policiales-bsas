# -*- coding: utf-8 -*-
"""Noticias nacionales (nacionales/), sin red: filtro, guion, placa propia, topes y carrusel.

    venv\\Scripts\\python.exe tools\\test_nacionales.py

Las redes, la IA y el motor de video se reemplazan: lo que se prueba es qué se elige, qué se
publica, dónde y cuántas veces.
"""
import json
import os
os.environ["APRENDIZ"] = "0"   # 11/12/2026: acá se prueban las reglas; el aprendiz tiene sus pruebas (test_aprendiz)
os.environ.setdefault("VIDEO_CONTROL", "0")   # los videos de las pruebas son falsos: el control tiene sus pruebas (test_control_video)
import shutil
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.stdout.reconfigure(encoding="utf-8")     # la consola de Windows es cp1252
from PIL import Image

# Las pruebas de las secciones 1-10 son de la mecánica de antes (carrusel en generales, IA, espectáculos…):
# corren con «todo reel» apagado; la agenda del 20/10/2026 (sección 11) lo prende.
os.environ["NAC_TODO_REEL"] = "0"
# El resumen de la noche es un REEL a las 23 desde el 24/10/2026 (prueba propia al final); lo de antes, carrusel.
os.environ["NAC_RESUMEN_FORMATO"] = "carrusel"
# 10/12/2026: el carrusel de nacionales está APAGADO de fábrica; las pruebas de su mecánica lo prenden.
from nacionales import pasada as _PA0  # noqa: E402
_carrusel_de_fabrica = _PA0.carrusel_activo()
_firma_de_fabrica = _PA0.firma_personal()
os.environ["NAC_CARRUSEL"] = "1"

from nacionales import filtro as F, guion as NG, infobae as IB, pasada as PA, placa as P
from reels import publicador as PUB, turnos as TURNOS, web as WEB

# Las pruebas de la fila y del cupo usan la grilla completa de pasadas de antes (09:05 a 23:35): prueban
# la mecánica, no los horarios. Los horarios reales viven en reels/cupo.py (19/10/2026: 18:05 y 23:35).
from reels import cupo as _CUPO  # noqa: E402
_CUPO.PASADAS_AR = ((9, 5), (12, 5), (15, 5), (18, 5), (21, 5), (23, 35))
_CUPO.PASADAS_FINDE = ()
from reels import turnos as _TUR  # noqa: E402
_TUR.MINUTOS, _TUR.DEMORA_PRIMERO, _TUR.SEPARACION = 15, 15, 2
PUB.PASADAS_AR = _CUPO.PASADAS_AR
from tools import guardar_estado as GE

fallas, total = [], 0


def chequear(nombre, condicion):
    global total
    total += 1
    print(("OK " if condicion else "MAL") + " " + nombre)
    if not condicion:
        fallas.append(nombre)


AHORA = time.time()


def nota(titulo, seccion="politica", cuerpo="", horas=1, slug=None):
    return {"url": f"https://www.infobae.com/{seccion}/2026/10/06/{slug or abs(hash(titulo)) % 10**8}/",
            "seccion_feed": seccion, "titulo": titulo, "resumen": "", "cuerpo": cuerpo or titulo,
            "fecha": AHORA - horas * 3600,
            # Desde el 18/10/2026 una nota sin foto usable ni video no sale: todas traen una por defecto.
            "imagen": f"https://www.infobae.com/resizer/v2/{slug or abs(hash(titulo)) % 10**8}.jpg"}


# --- 1. Filtro ------------------------------------------------------------------------------
p = F.puntuar(nota("Choque en Floresta", "sociedad", "Ocurrió en Avenida Gaona y Chivilcoy, en Floresta."), AHORA)
chequear("filtro: la calle Chivilcoy de Floresta NO es Chivilcoy", p[1] != "Chivilcoy")
p = F.puntuar(nota("Los municipios con más presión tributaria", "politica",
                   "La lista. Al tope aparecen San Pedro y Chivilcoy (0,75%)."), AHORA)
chequear("filtro: Chivilcoy en el cuerpo de la nota la pone primera", p[0] == 100 and p[1] == "Chivilcoy")
chequear("filtro: la Ruta 5 es directa", F.puntuar(nota("Amparo para la autovía de la Ruta 5"), AHORA)[1] == "directa")
chequear("filtro: el subte porteño queda afuera",
         F.puntuar(nota("Paro en la línea A del subte", "sociedad"), AHORA)[0] == 0)
chequear("filtro: lo local de otra provincia queda afuera",
         F.puntuar(nota("Santa Fe prohibió a los cuidacoches", "sociedad"), AHORA)[0] == 0)
chequear("filtro: el exterior sin la Argentina queda afuera",
         F.puntuar(nota("Bolsonaro ganó en Brasil", "politica"), AHORA)[0] == 0)
chequear("filtro: el exterior CON la Argentina entra",
         F.puntuar(nota("Qué impacto tendrá en la Argentina el resultado de Brasil", "politica"), AHORA)[0] > 0)
chequear("filtro: las internas políticas entran (pedido del 06/10)",
         F.puntuar(nota("Crece la puja por la sucesión de Kicillof entre los intendentes"), AHORA)[0] >= F.UMBRAL)
chequear("filtro: los juicios entran",
         F.puntuar(nota("Juicio de los Cuadernos: siguen declarando los testigos", "judiciales"), AHORA)[0] >= F.UMBRAL)
chequear("filtro: ANSES va por el bolsillo",
         F.puntuar(nota("ANSES: cuándo cobro en octubre si mi DNI termina en 4", "economia"), AHORA)[1] == "bolsillo")
chequear("filtro: la salud de revista de afuera queda afuera",
         F.puntuar(nota("Chía con agua o leche: qué cambia en la saciedad", "salud"), AHORA)[0] == 0)
chequear("filtro: lo de hace dos días ya no", F.puntuar(nota("ANSES: cuándo cobro", "economia", horas=40), AHORA)[0] == 0)

lujan = [nota(t, "sociedad", slug=f"lujan{i}") for i, t in enumerate([
    "Peregrinación a Luján: miles de fieles marchan hacia la Basílica",
    "Peregrinación a Luján en vivo: los peregrinos llegan a la Basílica",
    "Peregrinación a Luján: el operativo y las recomendaciones para los peregrinos",
    "Peregrinación a Luján: las mejores fotos de la caminata hacia la Basílica"])]
suelto = nota("Renunció el interventor del ENACOM y el Gobierno designó a su sucesor", slug="enacom")
policial_chico = nota("Robaron una moto en Quilmes", "sociedad/policiales", slug="moto")
c = F.candidatas(lujan + [suelto, policial_chico], AHORA)
tema_lujan = [x for x in c if "Luján" in x["titulo"]]
chequear("cobertura: cuatro notas del mismo tema son UNA candidata", len(tema_lujan) == 1)
chequear("cobertura: ...y el tema grande pasa adelante del suelto",
         tema_lujan and tema_lujan[0]["cobertura"] == 4 and c[0] is tema_lujan[0])
chequear("cobertura: un policial de otro lado sin repercusión no entra",
         not any("Quilmes" in x["titulo"] for x in c))
chequear("ya contado: el mismo tema no se repite",
         F.ya_contado(lujan[1], [{"titulo": "x", "tema": tema_lujan[0]["tema"]}]) != "")
chequear("ya contado: otro tema sí sale",
         F.ya_contado(suelto, [{"titulo": "x", "tema": tema_lujan[0]["tema"]}]) == "")
chequear("filtro: «San Pedro y Chivilcoy» es la ciudad, «Avenida Gaona y Chivilcoy» la calle",
         F.nombra_chivilcoy("Aparecen San Pedro y Chivilcoy.") and
         not F.nombra_chivilcoy("Chocó en Avenida Gaona y Chivilcoy, en Floresta."))

# --- 2. Infobae --------------------------------------------------------------------------------
xml = """<?xml version="1.0"?><rss xmlns:content="http://purl.org/rss/1.0/modules/content/"
xmlns:media="http://search.yahoo.com/mrss/"><channel>
<item><title>Título de prueba</title><link>https://www.infobae.com/politica/2026/10/06/nota/</link>
<pubDate>Tue, 06 Oct 2026 12:00:00 +0000</pubDate><description>Resumen</description>
<content:encoded><![CDATA[<p>Primer párrafo.</p><p>Segundo.</p>]]></content:encoded>
<media:content url="https://www.infobae.com/resizer/v2/FOTO.jpg?auth=x" type="image/jpeg"/>
<media:credit role="author" scheme="urn:ebu">Agustin Marcarian</media:credit></item>
<item><title>Otra</title><link>https://otro.sitio/nota</link></item></channel></rss>"""
ns = IB.notas_del_feed(xml, "politica")
chequear("Infobae: lee título, texto completo y fecha del feed",
         len(ns) == 1 and ns[0]["cuerpo"] == "Primer párrafo. Segundo." and ns[0]["fecha"] > 0)
chequear("Infobae: guarda la foto y el crédito del feed (07/10)",
         ns[0]["imagen"].endswith("FOTO.jpg?auth=x") and ns[0]["credito_feed"] == "Agustin Marcarian")
chequear("agencias: Reuters, AP, EFE, NA en el epígrafe",
         all(IB.es_de_agencia(t) for t in ("(Foto: Reuters)", "Javier Milei (AP)", "(Foto AP/Ettore Chiereguini)",
                                           "REUTERS/Agustin Marcarian", "Foto de archivo EFE", "(NA)")))
chequear("agencias: oficiales, capturas y palabras parecidas NO",
         not any(IB.es_de_agencia(t) for t in ("(Fotos: Consejo de la Magistratura)", "(Prensa ANSES)",
                                               "El NAP del gobierno", "El APOYO de la gente", "Captura de video",
                                               "Una EFEméride", "")))

# --- 3. Guion -----------------------------------------------------------------------------------
BUENO = {"apta": True, "seccion": "Economía", "volanta": "ANSES", "titular": "Los jubilados cobran con bono en octubre",
         "bajada": "El organismo confirmó el calendario.", "descripcion": "Uno. Dos.", "hashtags": ["#Jubilados", "#ANSES"],
         "potencial_viral": 8, "titulo_web": "ANSES: cuándo cobran los jubilados en octubre",
         "nota_web": ("Párrafo uno con datos del calendario de pagos de la ANSES para este mes. " * 3 + "\n\n") * 3,
         # Las láminas del carrusel de Instagram (las generales también van, desde el 18/10/2026).
         "laminas": [{"titulo": f"Lámina {i}", "texto": "Texto explicativo de la lámina con los datos del hecho."}
                     for i in range(1, 5)]}
pedidos = []


def redactar_falso(respuestas):
    def r(system, material):
        pedidos.append((system, material))
        return dict(respuestas.pop(0)), "falso"
    return r


n_anses = nota("ANSES: cuándo cobro en octubre si mi DNI termina en 4", "economia",
               "El calendario de pagos de la ANSES para octubre arranca el lunes con los DNI terminados en cero.")
g = NG.generar(n_anses, redactar_falso([BUENO]))
chequear("guion: sale apto con sus campos", g["apta"] and g["viral"] == 8 and g["seccion"] == "Economía")
chequear("guion: el material NO nombra a Infobae", "infobae" not in pedidos[-1][1].lower())
calcado = dict(BUENO, bajada="El calendario de pagos de la ANSES para octubre arranca el lunes con los DNI terminados en cero.")
pedidos.clear()
g = NG.generar(n_anses, redactar_falso([calcado, BUENO]))
chequear("guion: si calca el original, pide una segunda versión y queda la buena",
         len(pedidos) == 2 and "SEGUNDO PEDIDO" in pedidos[1][0] and g["copia"]["racha"] < 10)
g = NG.generar(n_anses, redactar_falso([dict(BUENO, titular="Según Infobae, los jubilados cobran"),
                                        dict(BUENO, titular="Según Infobae, cobran")]))
chequear("guion: si nombra a Infobae no se publica", not g["apta"])
g = NG.generar(n_anses, redactar_falso([dict(BUENO, nota_web="corta")]))
chequear("guion: sin nota de la web no se publica (Facebook no tendría a dónde mandar)", not g["apta"])
pedidos.clear()
n_chivi = nota("Presión tributaria", "politica", "Arranque. " * 200 + "Al tope aparecen San Pedro y Chivilcoy (0,75%).")
NG.generar(n_chivi, redactar_falso([BUENO]))
chequear("guion: el dato de Chivilcoy (lejos del arranque) le llega a la IA",
         "Lo que dice de Chivilcoy" in pedidos[-1][1] and "0,75%" in pedidos[-1][1])
txt = NG.texto_posteo(dict(BUENO, hashtags=["#Jubilados"]), "https://x/n/a")
chequear("guion: el texto de YouTube cierra con el link de la nota y los hashtags",
         "📲 Leé la nota completa: https://x/n/a" in txt and txt.rstrip().endswith("#Argentina"))
cap_ig = PA.caption_instagram(dict(BUENO, hashtags=["#Jubilados"]))
chequear("Instagram: el texto lleva la web y NUNCA el link de la nota (pedido del 18/10/2026)",
         "📲 Más noticias en www.diariolacampaña.com.ar" in cap_ig and "/n/" not in cap_ig and "http" not in cap_ig)
g_lam = NG.generar(n_anses, redactar_falso([dict(BUENO, laminas=[]), {"laminas": BUENO["laminas"]}]))
chequear("guion: una general sin láminas las pide aparte (va a Instagram como carrusel desde el 18/10/2026)",
         len(g_lam["laminas"]) == 4)

# --- 4. Placa propia ------------------------------------------------------------------------------
tmp = Path(tempfile.mkdtemp(prefix="nac_"))
f1 = P.fondo("Economía", (1080, 1920), 7)
chequear("placa: el fondo es 9:16 y siempre igual para la misma pieza",
         f1.size == (1080, 1920) and f1.tobytes()[:5000] == P.fondo("Economía", (1080, 1920), 7).tobytes()[:5000])
from reels import reel_bot as R
P.guardar_fondo("Política", tmp / "f.jpg")
chequear("placa: el motor la toma como FOTO, no como afiche (si no, no le pone el titular)",
         not R.motor()._es_grafica(tmp / "f.jpg", tmp))
s = P.slide_carrusel("Política", "Interna", "Un titular de prueba para el posteo", "", tmp / "s.jpg", sitio="x")
chequear("placa: la de Facebook es la del carrusel, 4:5, sin número ni flecha",
         Image.open(s).size == (1080, 1350))
c1 = P.slide_carrusel("Economía", "Dólar", "Una nota sin foto en el carrusel", "", tmp / "c1.jpg", sitio="x",
                      idx=1, total=3)
chequear("placa: la diapositiva del carrusel también es 4:5 (sin foto, sobre el fondo propio)",
         Image.open(c1).size == (1080, 1350))
apaisada, parada = tmp / "apaisada.jpg", tmp / "parada.jpg"
Image.new("RGB", (1600, 900), (90, 90, 90)).save(apaisada)
Image.new("RGB", (900, 1200), (90, 90, 90)).save(parada)
chequear("placa: con foto (horizontal o vertical) alternan A y B; solo las sin foto, caja (C) (21/10/2026)",
         P.estilos_carrusel([apaisada, parada, apaisada, None, apaisada]) == ["A", "B", "A", "C", "B"])
c2 = P.slide_carrusel("Política", "Interna", "Titular", "Bajada de la nota", tmp / "c2.jpg", foto=apaisada,
                      idx=2, total=3, estilo="B")
chequear("placa: la diapositiva con foto horizontal es 4:5 y el fondo del panel es grafito",
         Image.open(c2).size == (1080, 1350)
         and max(abs(a - b) for a, b in zip(Image.open(c2).convert("RGB").getpixel((540, 1000)), P.GRAFITO)) < 6)
chequear("placa: la imagen de la web es 1200x675",
         Image.open(P.portada_web("Salud", "Dengue", "Titular", tmp / "w.jpg")).size == (1200, 675))
chequear("placa: la fecha en castellano", P.fecha_larga(datetime(2026, 10, 6)) == "martes 6 de octubre")

# --- 5. La pasada, con todo reemplazado --------------------------------------------------------
AR = timezone(timedelta(hours=-3))
estado_tmp = tmp / "estado"
PA.MEMORIA = estado_tmp / "nacionales.json"
PA.DIST.BUZON = estado_tmp / "buzon_distribuidor.json"      # nunca el buzón real
from reels import auditoria as AU
AU.ARCHIVO = estado_tmp / "auditoria.json"                    # ni la auditoría real
PA.SALIDA = tmp / "salida"
reloj = {"ahora": datetime(2026, 10, 6, 12, 5, tzinfo=AR)}
PA._ahora = lambda: reloj["ahora"]
dormido = []
PA._dormir = lambda s: dormido.append(s) or reloj.__setitem__("ahora", reloj["ahora"] + timedelta(seconds=s))
llamadas = []


fotos_reel = {}


def armar_reel(guion, salida, foto=None, clip=None, **k):
    Path(salida).parent.mkdir(parents=True, exist_ok=True)
    Path(salida).write_bytes(b"mp4")
    fotos_reel[guion["titular"][:20]] = str(foto)
    return {"archivo": str(salida), "duracion": 12.9, "placa": None, "con_video": bool(clip), "con_foto": not clip}


# La foto: el epígrafe por URL y una descarga que deja una foto de verdad (la usa el compositor).
from reels import flujo as FL
FOTO_OK = tmp / "foto_ok.jpg"
Image.new("RGB", (1200, 800), (120, 90, 60)).save(FOTO_OK, "JPEG")
EPIGRAFES = {}
bajadas = []
IB.credito_foto = lambda url, cliente=None: (EPIGRAFES.get(url, ""), url not in ("ROTA",))


def bajar_falsa(url, destino):
    bajadas.append(url)
    shutil.copy(FOTO_OK, destino)
    return Path(destino)


FL._bajar_foto = bajar_falsa


R.armar = armar_reel
PUB.publicar_youtube = lambda pieza, mp4, meta=None: llamadas.append(("youtube", meta["snippet"]["description"])) or {
    "id": f"yt{len(llamadas)}", "url": "https://youtube.com/shorts/x"}
PUB.subir_a_release = lambda ruta, nombre: llamadas.append(("release", nombre)) or f"https://gh/{nombre}"
web_falla = {"si": False}


imagenes_web = {}


def web_falsa(pedir, pieza, yt, foto_respaldo="", categorias=None):
    llamadas.append(("web", tuple(categorias or ()), yt))
    imagenes_web[pieza["guion"]["titular"][:20]] = (pieza.get("imagen_url"), bool(foto_respaldo))
    if web_falla["si"]:
        raise WEB.FalloWeb("Wix caído")
    slug = WEB.slug_de(pieza)
    return {"id": "w", "slug": slug, "url": WEB.link(slug)}


WEB.publicar = web_falsa
PA.publicar_foto_facebook = lambda jpg, msg: llamadas.append(("facebook", msg)) or {"id": "fb"}
PA.publicar_album_facebook = lambda jpgs, msg: llamadas.append(("facebook_album", msg)) or {"id": "album"}
PA._yt_cambiar_descripcion = lambda vid, meta: llamadas.append(("yt_desc", meta["snippet"]["description"]))
PUB._contenedor_listo = lambda uid, tok, params: llamadas.append(("ig_contenedor", params.get("media_type") or "hijo")) or "c"
PUB._publicar_contenedor = lambda uid, tok, cid, cap: llamadas.append(("ig_publicar", cap)) or "media"
PA._lugar_ig = lambda: None                                     # el cupo de Instagram: sin red
PA._shorts_hoy = lambda mem, dia: 0

notas = [nota(f"ANSES: cuándo cobran los jubilados con el bono {i}", "economia", slug=f"anses{i}") for i in range(1)] + [
    nota("Paro general: la CGT confirmó la fecha y qué servicios se ven afectados", "politica", slug="paro"),
    nota("Feriado del 12 de octubre: cuándo es el fin de semana largo", "sociedad", slug="lujan"),
    nota("Juicio de los Cuadernos: siguen declarando los testigos", "judiciales", slug="cuadernos"),
    nota("Crece la puja por la sucesión de Kicillof entre los intendentes", "politica", slug="interna")]
TODAS = list(notas)
virales = {"anses0": 9, "paro": 8, "lujan": 7, "cuadernos": 5, "interna": 4}
# ANSES trae una foto oficial; el paro, una de Reuters (18/10/2026: sin foto usable la nota NO sale); las
# demás, fotos propias del portal.
notas[0]["imagen"] = "https://www.infobae.com/resizer/v2/ANSES.jpg"
EPIGRAFES[notas[0]["url"]] = "La ANSES confirmó el calendario (Prensa ANSES)"
notas[1]["imagen"] = "https://www.infobae.com/resizer/v2/PARO.jpg"
EPIGRAFES[notas[1]["url"]] = "La marcha de la CGT (Foto: Reuters)"
for _n in notas[2:]:
    EPIGRAFES[_n["url"]] = "(Foto: Infobae)"


def redactar_por_nota(system, material):
    titulo = material.split("Titular original: ")[1].split("\n")[0]
    clave = next(n["url"].rstrip("/").rsplit("/", 1)[1] for n in TODAS if n["titulo"].startswith(titulo[:30]))
    return dict(BUENO, titular=titulo[:80], potencial_viral=virales[clave],
                titulo_web=f"{titulo[:60]} nota web"), "falso"


inf = PA.pasada(True, redactar=redactar_por_nota, notas=notas)
mem = json.loads(PA.MEMORIA.read_text(encoding="utf-8"))
redes = [l[0] for l in llamadas]
chequear("pasada: 3 nacionales generales por pasada", len(inf["piezas"]) == 3 and len(mem["piezas"]) == 3)
sin_release = [r for r in redes if r != "release"]
chequear("pasada: orden por pieza YouTube → web → Facebook",
         sin_release[:3] == ["youtube", "web", "facebook"])
chequear("pasada: la nota va a Nacionales + la categoría interna de las automáticas",
         all(l[1] == (WEB.NACIONALES_ID, WEB.NACIONALES_AUTO_ID) for l in llamadas if l[0] == "web"))
chequear("pasada: la web lleva el Short adentro", all(l[2] for l in llamadas if l[0] == "web"))
chequear("pasada: Facebook solo 2 por pasada, de potencial viral 7 o más (18/10/2026: se decide en su turno)",
         redes.count("facebook") == 2 and all(p["viral"] >= 7 for p in inf["piezas"] if p.get("facebook")))
desc_yt = [l[1] for l in llamadas if l[0] == "youtube"][0]
url_nota = [p["web"]["url"] for p in inf["piezas"]][0]
chequear("pasada: el Short sale con el link de SU nota (el slug se sabe antes)", url_nota in desc_yt)
chequear("pasada: el posteo de Facebook es título + link a la nota",
         all("📲 Leé la nota completa: https://www.diariolacampaña.com.ar/n/" in l[1] for l in llamadas if l[0] == "facebook"))
chequear("fila: un turno cada 15 minutos desde las 12:20; dos generales nunca seguidas (la otra espera un turno)",
         dormido == [900] * 5 and [p["turno"] for p in inf["piezas"]] == ["12:20", "12:50", "13:20"]
         and inf["fila"]["turnos"][0] == "12:20" and len(inf["fila"]["turnos"]) == 12)
chequear("pasada: no hay carrusel de las 22 (apagado el 18/10/2026)", "carrusel" not in inf and not mem["carruseles"])
caps_ig = [l[1] for l in llamadas if l[0] == "ig_publicar"]
chequear("Instagram: las generales también salen, una por una, sin el link de la nota",
         len(caps_ig) == 3 and all("/n/" not in c and "www.diariolacampaña.com.ar" in c for c in caps_ig)
         and all((p.get("instagram") or {}).get("estado") == "ok" for p in inf["piezas"]))
t_anses, t_paro = notas[0]["titulo"][:20], notas[1]["titulo"][:20]
chequear("foto: la nota con foto oficial arma el Short con SU foto",
         fotos_reel.get(t_anses, "").endswith("_foto.jpg") and bajadas[:1] == [notas[0]["imagen"]])
chequear("foto: la de Reuters NO se baja ni se usa, y la nota NO sale (18/10/2026: sin foto no se publica)",
         t_paro not in fotos_reel and notas[1]["imagen"] not in bajadas and notas[1]["url"] not in mem["piezas"])
chequear("foto: todas las que salieron llevan una foto de verdad (nunca la placa propia)",
         fotos_reel and all(v.endswith("_foto.jpg") for v in fotos_reel.values()))
chequear("foto: la web importa la foto original y tiene la placa de respaldo",
         imagenes_web.get(t_anses) == (notas[0]["imagen"], True))
chequear("foto: la memoria guarda la foto (para el carrusel)",
         mem["piezas"][notas[0]["url"]]["foto_url"] == notas[0]["imagen"])
_sin = PA.armar(dict(nota("Una nota sin ninguna foto", "politica", slug="sinfoto"), imagen=""), tmp / "sinfoto",
                redactar=lambda *a: (_ for _ in ()).throw(AssertionError("no tenía que gastar la IA")),
                leer_pagina=lambda u: {})
chequear("foto: una nota sin foto usable ni video NO sale y no gasta la IA",
         _sin["guion"]["apta"] is False and "sin imagen" in _sin["guion"]["motivo"])
chequear("foto: si la página no deja leer el epígrafe, va la placa (ante la duda, sin foto)",
         "no se pudo leer" in PA.foto_de_la_nota({"url": "ROTA", "imagen": "https://x/f.jpg"}, tmp / "r.jpg")["motivo"])

llamadas.clear()
reloj["ahora"] = datetime(2026, 10, 6, 15, 5, tzinfo=AR)
inf2 = PA.pasada(True, redactar=redactar_por_nota, notas=notas)
mem = json.loads(PA.MEMORIA.read_text(encoding="utf-8"))
chequear("pasada siguiente: no repite lo publicado y sigue con lo que quedaba (el paro, sin foto, no sale)",
         len(inf2["piezas"]) == 1 and len(mem["piezas"]) == 4)
chequear("pasada siguiente: a Facebook solo las de potencial viral 7 o más (estas son 5 y 4)",
         [l[0] for l in llamadas].count("facebook") == 0)

# Si la web falla, el Short no puede quedar con un link roto.
llamadas.clear()
web_falla["si"] = True
reloj["ahora"] = datetime(2026, 10, 6, 18, 5, tzinfo=AR)
otra = [nota("Aumentan las tarifas de luz y gas desde noviembre: cuánto suben", "economia", slug="tarifas")]
TODAS += otra
virales["tarifas"] = 9
inf3 = PA.pasada(True, redactar=redactar_por_nota, notas=otra)
chequear("web caída: el Short cambia su link por el de la sección",
         any(l[0] == "yt_desc" and PA.SECCION_WEB in l[1] for l in llamadas))
chequear("web caída: Facebook manda a la sección, no a una nota que no existe",
         any(l[0] == "facebook" and PA.SECCION_WEB in l[1] for l in llamadas))
chequear("web caída: la falla queda en el informe (y la corrida avisa)", any("web" in f for f in inf3["fallas"]))
web_falla["si"] = False

# El carrusel de las 22: APAGADO desde el 18/10/2026 (las generales van una por una a Instagram).
llamadas.clear()
bajadas.clear()
reloj["ahora"] = datetime(2026, 10, 6, 21, 5, tzinfo=AR)
inf4 = PA.pasada(True, solo_carrusel=False, esperar_carrusel="22:00", redactar=redactar_por_nota, notas=notas)
chequear("carrusel: la pasada de las 21:05 ya no espera ni lo publica", "carrusel" not in inf4
         and reloj["ahora"].hour == 21)
# A mano (--solo-carrusel) todavía sale, por si se vuelve a prender.
reloj["ahora"] = datetime(2026, 10, 6, 22, 0, tzinfo=AR)
llamadas.clear()
inf4 = PA.pasada(True, solo_carrusel=True, redactar=redactar_por_nota, notas=notas)
mem = json.loads(PA.MEMORIA.read_text(encoding="utf-8"))
c = inf4.get("carrusel") or {}
chequear("carrusel a mano: se sigue pudiendo sacar", c.get("estado") == "ok")
hijos = [l for l in llamadas if l[0] == "ig_contenedor"]
chequear("carrusel: una diapositiva por nota con web, sin tapa (la de Wix caída no va)",
         len(hijos) == 4 + 1 and hijos[-1][1] == "CAROUSEL")
chequear("carrusel: cada diapositiva vuelve a bajar SU foto",
         bajadas == [n["imagen"] for n in notas if n is not notas[1]])
cap = [l[1] for l in llamadas if l[0] == "ig_publicar"][0]
chequear("carrusel: el texto arranca con «Noticias nacionales de hoy» (lo que se busca)",
         cap.startswith("Noticias nacionales de hoy, martes 6 de octubre de 2026"))
llamadas.clear()
reloj["ahora"] = datetime(2026, 10, 6, 23, 35, tzinfo=AR)
inf5 = PA.pasada(True, solo_carrusel=True, redactar=redactar_por_nota, notas=notas)
chequear("carrusel: no se repite en el día", (inf5.get("carrusel") or {}).get("estado") == "ya_estaba"
         and not any(l[0] == "ig_publicar" for l in llamadas))

# Simulación: no toca la memoria.
antes = PA.MEMORIA.read_text(encoding="utf-8")
llamadas.clear()
feriado = [nota("Aguinaldo de diciembre: cuándo se cobra y cómo se calcula", "economia", slug="feriado")]
TODAS += feriado
virales["feriado"] = 6
PA.pasada(False, redactar=redactar_por_nota, notas=feriado)
chequear("simulación: no publica nada ni anota", not llamadas and PA.MEMORIA.read_text(encoding="utf-8") == antes)

# --- 6. La memoria compartida con el trabajo de policiales ---------------------------------------
vieja = {"piezas": {"a": {"cuando": "2026-10-06T09:00"}}, "descartadas": {}, "carruseles": {}}
nueva = {"piezas": {"a": {"cuando": "2026-10-06T09:00"}, "b": {"cuando": "2026-10-06T12:00"}},
         "descartadas": {}, "carruseles": {"2026-10-06": {"estado": "ok", "cuando": "2026-10-06T22:01"}}}
m = GE.combinar_nacionales(vieja, nueva)
chequear("memoria: la copia VIEJA de policiales no pisa lo nuevo de nacionales",
         set(m["piezas"]) == {"a", "b"} and m["carruseles"])

# --- 7. Categorías nuevas: deportes, espectáculos, cine y series, IA aplicada (17/10/2026) --------
from nacionales import categorias as CAT
T = AHORA


def nota_cat(titulo, seccion, slug, resumen="", horas=1):
    return dict(nota(titulo, seccion, slug=slug), resumen=resumen, fecha=T - horas * 3600)


pc = lambda n: CAT.puntuar(n, T)[0]   # noqa: E731
chequear("deportes: con un equipo o un jugador argentino, sí",
         pc(nota_cat("Boca le ganó a Racing y es puntero del Clausura", "deportes", "d1")) > 0)
chequear("deportes: sin protagonista argentino, no",
         pc(nota_cat("El Real Madrid goleó al Getafe en la Liga de España", "deportes", "d2")) == 0)
chequear("deportes: un «en vivo» no (el resultado todavía no es final)",
         pc(nota_cat("River vs Boca EN VIVO: minuto a minuto del superclásico", "deportes", "d3")) == 0)
chequear("espectáculos: una galería de fotos no",
         pc(nota_cat("Fotos: el look de los famosos en la alfombra roja", "teleshow", "e1")) == 0)
chequear("cine y series: un estreno suma más que otra nota de cine",
         pc(nota_cat("Netflix estrena en noviembre la serie de Mafalda", "que-puedo-ver", "c1"))
         > pc(nota_cat("Cómo se filmó la serie de Mafalda en Netflix", "que-puedo-ver", "c2")) > 0)
chequear("cine y series: un videojuego no",
         pc(nota_cat("El nuevo videojuego de Batman llega a PlayStation", "que-puedo-ver", "c3")) == 0)
chequear("IA: con un uso práctico para comercios en el título, sí",
         pc(nota_cat("Cómo usar la IA para responder clientes por WhatsApp en un comercio", "tecno", "t1")) > 0)
chequear("IA: una pelea entre empresas de IA, no",
         pc(nota_cat("OpenAI acusa a Apple de obtener información secreta con su IA", "tecno", "t2")) == 0)
chequear("cine y series mira 72 h (los estrenos se anuncian con días); deportes, 24",
         pc(nota_cat("Disney+ estrena la temporada final de la serie", "que-puedo-ver", "c4", horas=50)) > 0
         and pc(nota_cat("Boca le ganó a Racing en el Clausura", "deportes", "d4", horas=30)) == 0)
os.environ["NAC_CUPO_DEPORTES"] = "1"
chequear("rotación: sin cupo hoy, la categoría no va; la que hace más que no sale, primero",
         CAT.orden_de_rotacion([{"categoria": "deportes"}], {"espectaculos": "2026-10-07T10:00",
                                                             "cine_series": "2026-10-05T10:00"})
         == ["tecnologia_ia", "internacionales", "virales", "cine_series", "espectaculos"])
os.environ.pop("NAC_CUPO_DEPORTES")
chequear("web: cada categoría va a su sección (Deportes, Espectáculos, Cine y series, Tecnología)",
         CAT.seccion_web("deportes") == "094f631e-1b56-485f-8777-6e167802455e"
         and CAT.seccion_web("espectaculos") == "973d6c3f-8893-4d88-92fe-78c91ab6d1ce"
         and CAT.seccion_web("cine_series") == "03a75413-7258-4eca-b163-2f931193635c"
         and CAT.seccion_web("tecnologia_ia") == "5b9d1e36-6d94-48ab-b5f6-6f9cb1b8fcaf")
os.environ["WIX_CAT_ESPECTACULOS"] = "otra"
chequear("web: WIX_CAT_<CATEGORIA> la pisa", CAT.seccion_web("espectaculos") == "otra")
os.environ.pop("WIX_CAT_ESPECTACULOS")

# La pasada con variedad: la fila de 15 minutos, una categoría distinta en cada turno.
PA.MEMORIA = estado_tmp / "nacionales_cat.json"
reloj["ahora"] = datetime.fromtimestamp(T, AR)
# Desde acá la hora es la de verdad (las notas son de hace 1 h): la grilla, 12 turnos a partir de ahora.
TURNOS.grilla = lambda pid: [reloj["ahora"] + timedelta(minutes=15 * (k + 1)) for k in range(12)]
llamadas.clear()
sistemas = []


def redactar_cat(system, material):
    sistemas.append(system)
    titulo = material.split("Titular original: ")[1].split("\n")[0]
    return dict(BUENO, titular=titulo[:80], potencial_viral=5, titulo_web=f"{titulo[:60]} nota web"), "falso"


generales = [nota_cat("Aumentan las tarifas de luz y gas desde noviembre en todo el país", "economia", "g1"),
             nota_cat("La CGT anunció un paro general para fin de mes", "politica", "g2"),
             nota_cat("El Senado aprobó la ley de financiamiento universitario", "politica", "g3")]
variadas = [nota_cat("Boca le ganó a Racing y quedó puntero del Torneo Clausura", "deportes", "v1"),
            nota_cat("MasterChef Junior volvió a la pantalla con Vero Lozano", "teleshow", "v2")]
sin_pagina = lambda url: {"video": "", "imagen": ""}      # noqa: E731 — nunca la red en las pruebas
inf = PA.pasada(True, redactar=redactar_cat, notas=generales, notas_variedad=variadas, leer_pagina=sin_pagina)
cats = [p.get("categoria") for p in inf["piezas"]]
chequear("pasada: 3 nacionales + 2 de variedad (cupo propio, no le quita a las nacionales)",
         len(inf["piezas"]) == 5)
seguidas = [(a, b) for a, b in zip(inf["piezas"], inf["piezas"][1:])
            if (datetime.strptime(b["turno"], "%H:%M") - datetime.strptime(a["turno"], "%H:%M")).seconds == 900]
chequear("fila: nunca dos de la misma categoría en turnos seguidos",
         all((a.get("categoria") or "") != (b.get("categoria") or "") for a, b in seguidas)
         and sorted(cats, key=str) == sorted(["", "", "", "deportes", "espectaculos"], key=str))
chequear("fila: con variedad para alternar, las 5 salen en 5 turnos seguidos (cada 15 minutos)",
         cats[0::2] == ["", "", ""] or len(seguidas) == 4)
chequear("pasada: la nota de deportes va a la sección Deportes de la web",
         ("094f631e-1b56-485f-8777-6e167802455e", WEB.NACIONALES_AUTO_ID) in [l[1] for l in llamadas if l[0] == "web"])
chequear("guion: a la IA le llegan las reglas de la categoría (resultado final, confirmado…)",
         sum(1 for s in sistemas if "CATEGORÍA DEPORTES" in s) >= 1)
mem = json.loads(PA.MEMORIA.read_text(encoding="utf-8"))
chequear("guion: la sección la fija la categoría, no la IA",
         any(p.get("seccion") == "Deportes" and p.get("categoria") == "deportes" for p in mem["piezas"].values()))
buzon = json.loads(PA.DIST.BUZON.read_text(encoding="utf-8"))["eventos"]
chequear("Buffer: cada pieza publicada va al buzón como «nacionales», para X y TikTok (19/10/2026)",
         len([e for e in buzon if e["origen"] == "nacionales"]) >= 3
         and all(e["plataformas"] == ["x", "tiktok"] and e["video_url"].startswith("https://gh/") for e in buzon
                 if e["origen"] == "nacionales")
         and any(e.get("categoria") == "Deportes" for e in buzon))
# 18/10/2026: con VIDEO original → reel en Instagram; sin video → carrusel explicativo; viral sin video → no.
reloj["ahora"] += timedelta(hours=3)
FL._bajar_video = lambda url, destino: (Path(destino).write_bytes(b"video-original"), Path(destino))[1]
LAMINAS = [{"titulo": f"Lámina {i}", "texto": "Texto explicativo de la lámina con los datos del hecho y su contexto."}
           for i in range(1, 5)]


def redactar_lam(system, material):
    datos, via = redactar_cat(system, material)
    return dict(datos, laminas=LAMINAS), via


variadas2 = [dict(nota_cat("Elecciones en Estados Unidos: qué votan este martes", "america", "v3"), categoria="internacionales"),
             dict(nota_cat("El video del perro que aprendió a abrir la heladera", "virales", "v4"), categoria="virales"),
             dict(nota_cat("Cómo usar la IA para responder clientes por WhatsApp", "tecno", "v5"), categoria="tecnologia_ia")]
paginas = {variadas2[0]["url"]: {"video": "https://cdn.jwplayer.com/videos/abc.mp4", "imagen": ""},
           variadas2[1]["url"]: {"video": "", "imagen": ""}, variadas2[2]["url"]: {"video": "", "imagen": ""}}
antes_ia = len(sistemas)
llamadas.clear()
os.environ["NAC_VARIEDAD_POR_PASADA"] = "3"
inf2 = PA.pasada(True, redactar=redactar_lam, notas=[], notas_variedad=variadas2, leer_pagina=lambda u: paginas[u])
os.environ.pop("NAC_VARIEDAD_POR_PASADA")
por_cat = {p.get("categoria"): p for p in inf2["piezas"]}
chequear("viral SIN su video original: no sale, y no se gasta la IA",
         "virales" not in por_cat and any("virales sin el video original" in d["motivo"] for d in inf2["descartadas"]))
chequear("internacional CON video original: reel en Instagram con ese video",
         por_cat.get("internacionales", {}).get("formato") == "reel"
         and (por_cat["internacionales"].get("instagram") or {}).get("estado") == "ok"
         and por_cat["internacionales"].get("video_original") == "https://cdn.jwplayer.com/videos/abc.mp4")
chequear("IA sin video: carrusel explicativo (portada + 4 láminas) en Instagram",
         por_cat.get("tecnologia_ia", {}).get("formato") == "carrusel"
         and sum(1 for l in llamadas if l == ("ig_contenedor", "hijo")) >= 5
         and ("ig_contenedor", "CAROUSEL") in llamadas)
chequear("la IA se usó solo para las dos que salen", len(sistemas) - antes_ia == 2)
mem = json.loads(PA.MEMORIA.read_text(encoding="utf-8"))
chequear("carrusel «Noticias nacionales de hoy»: sin deportes ni espectáculos",
         not any(p.get("categoria") for _u, p in PA.para_el_carrusel(mem)))
print("   categorías de las pasadas:", cats, [p.get("categoria") for p in inf2["piezas"]])

# La fila compartida con policiales: los turnos que reservó policiales no los usa nacionales.
reloj["ahora"] += timedelta(hours=3)
PA.MEMORIA = estado_tmp / "nacionales_fila.json"
fila = TURNOS.Fila("2026-10-06T12:05", token="")
fila.tomar(1, "policiales", "policial", "Choque en la Ruta 5")
fila.tomar(4, "policiales", "policial", "Robo en Chivilcoy")
gen_f = [nota_cat("Aumentan las tarifas de luz y gas desde diciembre en todo el país", "economia", "f1"),
         nota_cat("La CGT anunció un nuevo paro general para diciembre", "politica", "f2")]
var_f = [nota_cat("River le ganó a Boca en el Monumental y es líder", "deportes", "fv1"),
         nota_cat("Murió un histórico conductor de la televisión argentina", "teleshow", "fv2")]
turnos_f = TURNOS.grilla("x")
inf_f = PA.pasada(True, redactar=redactar_lam, notas=gen_f, notas_variedad=var_f, leer_pagina=sin_pagina, fila=fila)
usados = [p["turno"] for p in inf_f["piezas"]]
chequear("fila: nacionales no usa los turnos de policiales y los demás salen cada 15 minutos",
         usados == [f"{turnos_f[k]:%H:%M}" for k in (0, 2, 3, 5)] and len(inf_f["fila"]["ajenos"]) == 2)
chequear("fila: cada turno de nacionales queda anotado en la fila con su categoría",
         {k: d["quien"] for k, d in fila.ocupados().items()} == {0: "nacionales", 1: "policiales", 2: "nacionales",
                                                                 3: "nacionales", 4: "policiales", 5: "nacionales"})

# --- 8. Todos los portales del PDF + puntaje de impacto (18/10/2026) -----------------------------
from nacionales import impacto as IM, portales as PO, senales as SE

chequear("ranking: el orden del PDF entre las ACTIVAS (EFE, Reuters y AP no leen: no ocupan lugar)",
         PO.ranking("internacionales") == ["BBC Mundo", "Infobae", "La Nación", "TN", "Clarín", "Ámbito"]
         and PO.ranking("deportes")[:5] == ["TyC Sports", "ESPN", "Olé", "AFA", "Liga Profesional"]
         and PO.ranking("tecnologia_ia")[:2] == ["Zapier", "Google Workspace"])
chequear("ranking: la primera del PDF vale más que la segunda, y así; una de afuera, casi nada",
         IM.puntos_fuente("TyC Sports", "deportes") == 20 > IM.puntos_fuente("ESPN", "deportes")
         > IM.puntos_fuente("Olé", "deportes") > IM.puntos_fuente("Ámbito", "deportes") == 6
         and IM.puntos_fuente("Página 12", "deportes") == 4)
chequear("fuente: sale del dominio si la nota no la trae",
         PO.fuente_de({"url": "https://www.ole.com.ar/boca/x.html"}) == "Olé"
         and PO.fuente_de({"url": "https://blog.hubspot.com/sales/x"}) == "HubSpot")
espn = json.dumps({"articles": [
    {"headline": "Vélez le ganó a Gimnasia", "description": "Partidazo en Liniers", "published": "2026-10-18T02:00:00Z",
     "images": [{"url": "https://a.espncdn.com/foto.jpg"}],
     "links": {"web": {"href": "https://www.espn.com.ar/futbol/argentina/nota/_/id/1/velez?x=1"}}},
    {"headline": "Clip", "links": {"web": {"href": "https://www.espn.com.ar/video/clip/_/id/2/clip"}}}]})
ne = PO.notas_espn(espn, "deportes", "ESPN")
chequear("ESPN: la API en JSON da titular, bajada, foto y link (los clips sueltos no)",
         len(ne) == 1 and ne[0]["titulo"] == "Vélez le ganó a Gimnasia" and ne[0]["imagen"].endswith("foto.jpg")
         and ne[0]["url"].endswith("/velez") and ne[0]["fecha"] > 0)
pagina = ('<html><head><meta property="og:title" content="Boca ganó el clásico | TyC Sports">'
          '<meta property="og:image" content="https://x/foto.jpg"><meta property="og:description" content="Bajada">'
          '<script type="application/ld+json">{"@type":"NewsArticle","datePublished":"2026-10-18T10:00:00-03:00",'
          '"articleBody":"' + "Texto completo de la nota. " * 30 + '"}</script></head><body>'
          '<script>var v="https://cdn.jwplayer.com/videos/AbC123.mp4"</script></body></html>')
f = PO.ficha(pagina)
chequear("página: título sin el «| TyC Sports», foto, fecha, texto completo y el video del reproductor",
         f["titulo"] == "Boca ganó el clásico" and f["imagen"] == "https://x/foto.jpg" and f["fecha"] > 0
         and len(f["texto"]) > 500 and f["video"] == "https://cdn.jwplayer.com/videos/AbC123.mp4")
f2 = PO.ficha('<meta property="og:title" content="Primera C: se juega la permanencia"><p>Publicado el 14/10/2026</p>'
              '<article><p>' + "El partido se juega en Rosario y define quién se queda en la categoría. " * 3
              + '</p></article>')
chequear("página sin articleBody (Olé, BBC, AFA): los párrafos de la nota y la fecha dd/mm/aaaa",
         len(f2["texto"]) > 150 and datetime.fromtimestamp(f2["fecha"], AR).date().isoformat() == "2026-10-14")
chequear("listado (TyC, AFA, Shopify): los links de notas, en orden y sin repetir",
         PO.links_de_lista('<a href="/futbol/a-id1.html"></a><a href="/futbol/a-id1.html"></a>'
                           '<a href="https://www.tycsports.com/boca/b-id2.html"></a><a href="/x.html"></a>',
                           r'href="((?:https://www\.tycsports\.com)?/[a-z0-9-]+/[a-z0-9-]+-id\d+\.html)"',
                           "https://www.tycsports.com/", 10)
         == ["https://www.tycsports.com/futbol/a-id1.html", "https://www.tycsports.com/boca/b-id2.html"])
ml = SE.mas_leidas_de('<h2>Las más leídas</h2><div class="most-read__list">'
                      '<a href="https://www.ambito.com/deportes/dibu-martinez-fue-operado-tras-el-golpazo-n6334968">1</a>'
                      '<a href="https://www.ambito.com/economia/dolar-hoy-cuanto-cotiza-n6334993">2</a></div>',
                      "Ámbito", "https://www.ambito.com/", r"most-read__list", r'href="(https://www\.ambito\.com/[^"]+-n\d+)"', 10)
chequear("más leídas: el puesto y las palabras del link",
         [(x["puesto"], x["texto"]) for x in ml] == [(1, "dibu martinez fue operado tras el golpazo"),
                                                     (2, "dolar hoy cuanto cotiza")])
tr = SE.tendencias_de('<rss xmlns:ht="https://trends.google.com/trending/rss"><channel><item><title>racing independiente</title>'
                      '<ht:approx_traffic>50.000+</ht:approx_traffic><ht:news_item><ht:news_item_title>Racing e Independiente'
                      ' juegan el clásico de Avellaneda</ht:news_item_title></ht:news_item></item></channel></rss>')
chequear("Google Trends: la búsqueda, su volumen y los titulares asociados",
         tr == [{"consulta": "racing independiente", "trafico": 50000,
                 "titulos": ["Racing e Independiente juegan el clásico de Avellaneda"]}])
gn = SE.google_news_de('<rss><channel><item><title>Operaron a Dibu Martínez - Olé</title><source>Olé</source>'
                       '<description>&lt;ol&gt;&lt;li&gt;&lt;a href="x"&gt;Operaron a Dibu Martínez&lt;/a&gt;&amp;nbsp;'
                       '&lt;font color="#6f6f6f"&gt;Olé&lt;/font&gt;&lt;/li&gt;&lt;li&gt;&lt;a href="y"&gt;Dibu, operado'
                       '&lt;/a&gt;&lt;font color="#6f6f6f"&gt;TN&lt;/font&gt;&lt;/li&gt;&lt;/ol&gt;</description></item>'
                       '</channel></rss>', "deportes")
chequear("Google News: el puesto, los titulares y los medios del tema",
         gn and gn[0]["puesto"] == 1 and set(gn[0]["medios"]) == {"Olé", "TN"} and "Operaron a Dibu Martínez" in gn[0]["titulos"])

T8 = AHORA


def nv(titulo, fuente, cat="deportes", horas=1, url=None, **k):
    dom = {"TyC Sports": "tycsports.com", "Infobae": "infobae.com", "Olé": "ole.com.ar", "Clarín": "clarin.com",
           "La Nación": "lanacion.com.ar", "ESPN": "espn.com.ar", "Zapier": "zapier.com"}.get(fuente, "x.com")
    n = PO.nota_nueva(url or f"https://www.{dom}/{cat}/{abs(hash(titulo + fuente)) % 10**8}-id1.html", cat, fuente,
                      titulo, cuerpo=titulo, fecha=T8 - horas * 3600, imagen="https://x/f.jpg")
    return dict(n, **k)


dibu = [nv("Operaron a Dibu Martínez tras el golpazo en el Chelsea", "Infobae"),
        nv("Dibu Martínez fue operado tras el golpazo con el Chelsea", "TyC Sports"),
        nv("Dibu Martínez operado: el golpazo en el Chelsea", "Olé")]
solo = [nv("Lanús le ganó a Platense como visitante en el Torneo Clausura", "TyC Sports")]
senales = dict(SE.vacias(), mas_leidas=[{"medio": "Clarín", "puesto": 2, "url": "u",
                                         "texto": "operaron dibu martinez golpazo chelsea"}],
               tendencias=[{"consulta": "dibu martinez", "trafico": 20000, "titulos": []},
                           {"consulta": "serie a", "trafico": 200, "titulos": []}],
               youtube=[{"titulo": "Dibu Martínez: el golpazo en el Chelsea", "vistas": 900000, "me_gusta": 30000,
                         "comentarios": 2000}])
pc8 = CAT.candidatas(dibu + solo, T8, senales)["deportes"]
chequear("impacto: el mismo tema en 3 portales es UNA candidata, contada desde la mejor fuente del PDF (TyC)",
         len(pc8) == 2 and PO.fuente_de(pc8[0]) == "TyC Sports" and pc8[0]["cobertura"] == 3
         and set(pc8[0]["fuentes"]) == {"Infobae", "TyC Sports", "Olé"})
d8 = pc8[0]["impacto_desglose"]
chequear("impacto: cobertura + más leída + búsqueda en Google + YouTube suben al tema leído y buscado",
         pc8[0]["impacto"] > pc8[1]["impacto"] and d8["cobertura"] == 12 and d8["lectores"] == 9
         and d8["busquedas"] > 0 and d8["youtube"] > 0)
chequear("impacto: cada componente deja su razón",
         any("más leída de Clarín" in r for r in pc8[0]["impacto_razones"])
         and any("dibu martinez" in r for r in pc8[0]["impacto_razones"]))
chequear("impacto: los otros portales del tema quedan para buscar el video (por orden del PDF)",
         pc8[0]["otras_urls"][0] == dibu[2]["url"])
series = CAT.candidatas([nv("Netflix estrena la serie argentina de Mafalda", "Infobae", "cine_series")], T8, senales)
chequear("búsquedas: «serie a» (una sola palabra) no se pega a una nota de series",
         series["cine_series"][0]["impacto_desglose"]["busquedas"] == 0)
chequear("clasificar: espectáculos se parte en cine y series",
         CAT.clasificar(nv("Netflix estrena la serie de Mafalda", "Clarín", "espectaculos+cine"))["categoria"] == "cine_series"
         and CAT.clasificar(nv("Murió un actor de la tele", "Clarín", "espectaculos+cine"))["categoria"] == "espectaculos")
chequear("clasificar: de una sección general solo quedan los virales",
         CAT.clasificar(nv("El video viral del perro que abre la heladera", "Clarín", "general"))["categoria"] == "virales"
         and CAT.clasificar(nv("El insólito video del gato que toca el piano", "Clarín", "general"))["categoria"] == "virales"
         and CAT.clasificar(nv("Aumentan las tarifas de luz", "Clarín", "general"))["categoria"] == "")
chequear("clasificar: un policial NUNCA pasa a viral (PDF: no saltar el radio de 100 km)",
         CAT.clasificar(nv("El video viral del robo a un kiosco", "Clarín", "general"))["categoria"] == ""
         and CAT.puntuar(nv("Video viral: la cámara de seguridad captó el asalto", "Infobae", "virales"), T8)[0] == 0)
blogs = [nv("The best AI tools for small business customer support", "Zapier", "tecnologia_ia"),
         nv("How to use AI agents for customer support in a small business", "HubSpot", "tecnologia_ia")]
pb = CAT.candidatas(blogs, T8)["tecnologia_ia"]
chequear("blogs: cada guía es su propio tema (no se juntan por «best» o «guide»)", len(pb) == 2)
chequear("blogs: miran 14 días (una guía no vence en horas)",
         CAT.puntuar(nv("How to use AI to answer customers on WhatsApp", "Zapier", "tecnologia_ia", horas=24 * 10), T8)[0] > 0)
por = {"deportes": [{"impacto_senal": 40}], "espectaculos": [{"impacto_senal": 30}], "virales": []}
chequear("orden: primero la categoría con el tema de más impacto; sin candidatas, no va",
         CAT.orden_por_impacto(por, [], {}) == ["deportes", "espectaculos"])
chequear("orden: 12 puntos menos por pieza que ya salió hoy (para que haya variedad)",
         CAT.orden_por_impacto(por, [{"categoria": "deportes"}], {}) == ["espectaculos", "deportes"])

# Nacionales generales: Infobae arma; los otros 4 portales del PDF y las señales suben al tema grande.
gen = [dict(nota("Aumentan las tarifas de luz y gas desde noviembre", "economia"), puntos=50),
       dict(nota("El Senado aprobó la ley de financiamiento universitario", "politica"), puntos=55)]
otras_gen = [nv("Tarifas: aumentan la luz y el gas desde noviembre", "Clarín", "nacionales"),
             nv("Luz y gas: aumentan las tarifas desde noviembre", "La Nación", "nacionales")]
sen_gen = dict(SE.vacias(), mas_leidas=[{"medio": "Ámbito", "puesto": 1, "url": "u",
                                         "texto": "aumentan las tarifas de luz y gas desde noviembre"}])
rg = IM.realzar_generales(gen, otras_gen, sen_gen, T8)
chequear("nacionales generales: el tema que cubren 3 portales y es el más leído pasa adelante",
         rg[0]["titulo"].startswith("Aumentan las tarifas") and rg[0]["impacto_extra"] > 0
         and rg[1].get("impacto_extra", 0) == 0)

# La pasada: el tema de TyC sin video toma el VIDEO de otro portal y el TEXTO completo de su página.
reloj["ahora"] += timedelta(hours=3)
mat8 = []


def redactar_8(system, material):
    mat8.append(material)
    return redactar_lam(system, material)


tyc = nv("Messi hizo dos goles y el Inter Miami ganó el clásico de Florida", "TyC Sports", cuerpo="")
ib = nv("Messi y dos goles: Inter Miami ganó el clásico de Florida", "Infobae")
paginas8 = {tyc["url"]: {"video": "", "imagen": "", "texto": "TEXTO COMPLETO DE TYC. " * 40},
            ib["url"]: {"video": "https://cdn.jwplayer.com/videos/messi.mp4", "imagen": "", "texto": ""}}
os.environ["NAC_VARIEDAD_POR_PASADA"] = "1"
inf8 = PA.pasada(True, redactar=redactar_8, notas=[], notas_variedad=[tyc, ib], leer_pagina=lambda u: paginas8[u],
                 senales=SE.vacias())
os.environ.pop("NAC_VARIEDAD_POR_PASADA")
p8 = inf8["piezas"][0] if inf8["piezas"] else {}
chequear("pasada: la nota de TyC (1.ª del PDF) sale como reel con el video que trae Infobae del mismo tema",
         p8.get("medio_origen") == "TyC Sports" and p8.get("formato") == "reel"
         and p8.get("video_original") == "https://cdn.jwplayer.com/videos/messi.mp4")
chequear("pasada: el guion recibe el TEXTO completo de la página (el RSS traía solo el titular)",
         any("TEXTO COMPLETO DE TYC" in m for m in mat8))
chequear("pasada: la pieza guarda su impacto, sus razones y los portales del tema",
         p8.get("impacto") and p8.get("fuentes") == ["TyC Sports", "Infobae"])
chequear("pasada: el ranking de cada categoría queda en el informe", inf8.get("ranking_variedad", {}).get("deportes"))
chequear("guion: no nombrar el portal de origen, como palabra entera («Olé» no salta en «colegio»; la AFA "
         "es fuente oficial y se puede nombrar)",
         not NG._nombra_infobae({"nota_web": "El colegio y el boleto"}, "Olé")
         and NG._nombra_infobae({"nota_web": "Según Olé, se va"}, "Olé")
         and not NG._nombra_infobae({"nota_web": "Fondos de la Nación"}, "La Nación")
         and not NG._nombra_infobae({"nota_web": "La AFA confirmó la fecha"}, "AFA"))

# --- 9. Notas de LISTA: nunca la promesa sin la información (18/10/2026, el posteo de Netflix) -----------
chequear("lista: lo que promete el titular (con número, en letras o sin número)",
         NG.promesa_de_lista("Las cinco películas para maratonear este fin de semana en Netflix") == 5
         and NG.promesa_de_lista("Los 10 estrenos de la semana") == 10
         and NG.promesa_de_lista("Qué ver en Netflix: las mejores películas y series") == 3
         and NG.promesa_de_lista("Boca ganó 3 a 1") == 0 and NG.promesa_de_lista("Murieron dos personas") == 0)
PELIS = [{"nombre": f"Película {i}", "detalle": f"Drama de 2026, {90 + i} minutos."} for i in range(1, 6)]
n_lista = nota("Las cinco películas para maratonear este fin de semana en Netflix", "que-puedo-ver",
               "El catálogo suma cinco películas. " * 20, slug="pelis")
n_lista["categoria"] = "cine_series"
pedidos.clear()
g = NG.generar(n_lista, redactar_falso([dict(BUENO, lista=PELIS[:2]), dict(BUENO, lista=PELIS)]))
chequear("lista: si la pieza nombra menos de las que promete, pide otra versión con TODAS",
         g["apta"] and len(g["lista"]) == 5 and len(pedidos) == 2 and "FALTA LA LISTA" in pedidos[1][0])
g_mal = NG.generar(n_lista, redactar_falso([dict(BUENO, lista=[]), dict(BUENO, lista=PELIS[:1])]))
chequear("lista: si igual no las nombra, NO sale (mejor nada que la promesa vacía)",
         not g_mal["apta"] and "lista incompleta" in g_mal["motivo"])
cap_lista = PA.caption_instagram(g)
chequear("lista: el texto de Instagram las nombra todas, numeradas, con su dato (y sin link de la nota)",
         all(f"{v} Película {i}: Drama" in cap_lista for i, v in zip(range(1, 6), ("1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣")))
         and "/n/" not in cap_lista)
pz = PA.armar(n_lista, tmp / "lista", redactar_falso([dict(BUENO, lista=PELIS)]),
              leer_pagina=lambda u: {"video": "https://cdn.jwplayer.com/videos/trailer.mp4", "texto": ""})
chequear("lista: sale como CARRUSEL, una lámina por elemento, aunque la nota traiga video",
         pz.get("formato") == "carrusel" and len(pz.get("slides") or []) == 6 and not pz.get("video_original"))

# --- 10. Videos que explotan en La Nación, Infobae, TN y Clarín (18/10/2026) --------------------------
from datetime import datetime as _dt
_hace = lambda h: _dt.fromtimestamp(T8 - h * 3600, timezone.utc).isoformat().replace("+00:00", "Z")  # noqa: E731
yt_items = [
    {"id": "a", "snippet": {"title": "Crisis en Francia: protestas, saqueos y detenidos", "publishedAt": _hace(22)},
     "statistics": {"viewCount": "159000"}, "contentDetails": {"duration": "PT1M5S"}},
    {"id": "b", "snippet": {"title": "AVALANCHA EN CHILE: 4 MUERTOS Y 4 HERIDOS", "publishedAt": _hace(20)},
     "statistics": {"viewCount": "60000"}, "contentDetails": {"duration": "PT45S"}},
    {"id": "c", "snippet": {"title": "EN VIVO: Bolsonaro habla antes del debate", "publishedAt": _hace(2)},
     "statistics": {"viewCount": "3000"}, "contentDetails": {"duration": "P0D"}},
    {"id": "d", "snippet": {"title": "Un video viejo", "publishedAt": _hace(100)},
     "statistics": {"viewCount": "900000"}, "contentDetails": {"duration": "PT30S"}}]
vids = SE.videos_de(yt_items, "La Nación", T8)
chequear("videos: vistas por hora, segundos y solo los de las últimas 72 h",
         [v["id"] for v in vids] == ["a", "b", "c"] and vids[0]["por_hora"] == 7227 and vids[0]["segundos"] == 65
         and vids[2]["segundos"] == 0)
sen_v = dict(SE.vacias(), videos_medios=vids)
francia = [nv("Protestas en Francia: fuertes choques con la Policía y más de 150 detenidos", "La Nación",
              "internacionales")]
canada = [nv("Explosión en una base militar de Canadá: hay siete muertos y decenas de heridos", "Infobae",
             "internacionales")]
bolso = [nv("Lula y Flávio Bolsonaro, cara a cara en el debate", "Infobae", "internacionales")]
ev_f = IM.evaluar(francia, "internacionales", sen_v, T8)
chequear("videos: el tema de un video que explota suma fuerte (y deja la razón)",
         ev_f["desglose"]["video"] >= 18 and any("video que explota en La Nación" in r for r in ev_f["razones"]))
chequear("videos: «muertos» y «heridos» solos no hacen el mismo tema (Canadá no es la avalancha de Chile)",
         IM.evaluar(canada, "internacionales", sen_v, T8)["desglose"]["video"] == 0)
chequear("videos: un vivo no cuenta como video viral",
         IM.evaluar(bolso, "internacionales", sen_v, T8)["desglose"]["video"] == 0)
chequear("Mundo: TN es fuente (después de La Nación) y su sección no exige «gran tema»",
         PO.fuente_de({"url": "https://tn.com.ar/internacional/2026/10/18/x/"}) == "TN"
         and PO.ranking("internacionales").index("TN") == PO.ranking("internacionales").index("La Nación") + 1
         and CAT.puntuar(dict(nv("Un sacerdote murió aplastado por una cruz en Ecuador", "TN", "internacionales"),
                              medio="TN"), T8)[0] > 0)
tn_html = ('<script>Fusion.globalContent={"promo_items":{"basic":{"subtype":"genoa","embed":{"config":'
           '{"content_type":"video","highQuality":"https://vod.vodgc.net/gid1/vod/Artear/TN/1-14-abc_360P.mp4"}}}},'
           '"content_elements":[]};Fusion.globalContentConfig={};</script>'
           '<script>{"highQuality":"https://vod.vodgc.net/gid1/vod/Artear/TN/1-14-OTRA_360P.mp4"}</script>')
chequear("TN: el video PROPIO de la nota (el de su portada), no los de otras notas de la página",
         PO.ficha(tn_html)["video"].endswith("1-14-abc_360P.mp4"))


class _JW:
    """La API pública de JW: un «Loop» de 6 s de cabecera y el video de la nota, vertical."""
    datos = {"LOOP1234": {"title": "Loop. Un sacerdote murió aplastado por una cruz", "playlist": [
        {"duration": 6, "sources": [{"type": "video/mp4", "file": "https://cdn/loop.mp4", "width": 720, "height": 1280}]}]},
             "NOTA5678": {"title": "Un sacerdote murió aplastado por una cruz", "playlist": [
        {"duration": 31, "sources": [
            {"type": "video/mp4", "file": "https://cdn/180.mp4", "width": 180, "height": 320},
            {"type": "video/mp4", "file": "https://cdn/720.mp4", "width": 720, "height": 1280},
            {"type": "video/mp4", "file": "https://cdn/1080.mp4", "width": 1080, "height": 1920},
            {"type": "application/vnd.apple.mpegurl", "file": "https://cdn/x.m3u8"}]}]}}

    def get(self, url):
        i = url.rsplit("/", 1)[1]
        return type("R", (), {"raise_for_status": lambda s: None, "json": lambda s: self.datos[i]})()


chequear("JW: el video de la nota (no el «loop» de cabecera), en 720 del lado corto (vertical 720x1280)",
         PO.video_jw(["LOOP1234", "NOTA5678"], "Un sacerdote murió en misa aplastado por una cruz", _JW())
         == "https://cdn/720.mp4")

cola_m = [{"url": "italia", "impacto": 79}, {"url": "papa", "impacto": 76, "otras_urls": ["papa-tn"]},
          {"url": "cura", "impacto": 74}]
pag_m = {"italia": {}, "papa": {}, "papa-tn": {"video": "https://cdn/papa.mp4"}, "cura": {"video": "https://cdn/c.mp4"}}
chequear("Mundo: va primero el tema con VIDEO (aunque esté en otro portal) si está cerca del primero",
         PA.adelantar_con_video(cola_m, lambda c: True, pag_m.get) and [c["url"] for c in cola_m][0] == "papa")
cola_m2 = [{"url": "italia", "impacto": 79}, {"url": "cura", "impacto": 60}]
chequear("Mundo: ...pero no si está a más de 10 puntos",
         not PA.adelantar_con_video(cola_m2, lambda c: True, pag_m.get) and cola_m2[0]["url"] == "italia")

# --- Ningún reel con un video de más de 3 minutos (21/10/2026) ---------------------------------------
# Una copia aparte de reels/flujo.py: más arriba las pruebas reemplazan su _bajar_video por uno falso.
import importlib.util as _ilu  # noqa: E402
_spec = _ilu.spec_from_file_location("flujo_copia", Path(__file__).resolve().parent.parent / "reels" / "flujo.py")
_FL = _ilu.module_from_spec(_spec)
_spec.loader.exec_module(_FL)
_dur = {"v": 0.0}
_orig_dura = _FL._dura_demasiado
_FL._dura_demasiado = lambda video: _dur["v"] > _FL.max_video_seg()


class _Stream:
    status_code = 200

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def iter_bytes(self, n):
        yield b"x" * 20000


_orig_stream = _FL.httpx.stream
_FL.httpx.stream = lambda *a, **k: _Stream()
try:
    _dest = Path(tempfile.mkdtemp()) / "clip_prueba.mp4"
    _dur["v"] = 95.0
    _ok_corto = _FL._bajar_video("https://x/v.mp4", _dest) == _dest
    _dur["v"] = 240.0
    _no_largo = _FL._bajar_video("https://x/v.mp4", _dest) is None and not _dest.exists()
finally:
    _FL.httpx.stream, _FL._dura_demasiado = _orig_stream, _orig_dura
chequear("video del medio: uno de 1:35 se usa; uno de 4 minutos no se baja (tope 3 min)", _ok_corto and _no_largo)
chequear("tope de 3 minutos de fábrica", _FL.max_video_seg() == 180)

shutil.rmtree(tmp, ignore_errors=True)
_OK_WEB = lambda p: (p.get("web") or {}).get("estado") in ("ok", "simulado")   # noqa: E731
_ok_red = lambda p, r: (p.get(r) or {}).get("estado") in ("ok", "simulado")      # noqa: E731
# --- 11. La AGENDA propia de nacionales. v8 (24/10/2026): 04 solo web, 22 el carrusel del día ------------
from nacionales import agenda as AGE
os.environ["NAC_TODO_REEL"] = "1"
os.environ["NAC_WEB_COMPLETA"] = "1"      # las cantidades de antes del 28/12/2026; las nuevas, en test_nacionales_web10.py
_lun = lambda h, m=0: datetime(2026, 10, 19, h, m, tzinfo=AR)      # noqa: E731 — lunes
_sab = lambda h, m=0: datetime(2026, 10, 24, h, m, tzinfo=AR)      # noqa: E731 — sábado
_WEB = {"politica": 5, "economia": 5, "sociedad": 5, "espectaculos": 5, "cine_series": 5, "tecnologia_ia": 5,
        "internacionales": 5, "virales": 5, "": 10, "virales_short": 5, "servicios": 4}
chequear("agenda v8: a las 4, 5 de cada categoría y las 10 generales del día para la web (también el sábado)",
         AGE.topes(_lun(4)) == AGE.topes(_sab(4)) == _WEB and AGE.modo(_lun(4)) == AGE.modo(_sab(4)) == "web")
chequear("agenda v8: a las 22, el carrusel con las 10 generales del día (también el sábado)",
         AGE.topes(_lun(22)) == AGE.topes(_sab(22)) == {"": 10} and AGE.modo(_sab(22)) == "carrusel")
chequear("agenda v8: ninguna otra corrida (ni las 18 y 21 de antes ni las 10 y 14 del finde)",
         all(not AGE.topes(_lun(h)) and not AGE.topes(_sab(h)) for h in (10, 14, 18, 21)))
chequear("agenda v8: deportes ya no sale",
         "deportes" not in AGE.topes(_lun(4)) and "deportes" not in AGE.topes(_sab(4)))
os.environ["NAC_WEB_VIRALES"] = "2"
os.environ["NAC_CARRUSEL_NOTAS"] = "8"
chequear("agenda v8: NAC_WEB_<CAT> y NAC_CARRUSEL_NOTAS cambian cuántas",
         AGE.topes(_lun(4))["virales"] == 2 and AGE.topes(_lun(22)) == {"": 8})
os.environ.pop("NAC_WEB_VIRALES")
os.environ.pop("NAC_CARRUSEL_NOTAS")
os.environ["NAC_WEB_GENERALES"] = "0"
chequear("agenda v11: NAC_WEB_GENERALES=0 saca las generales de la web de las 4", "" not in AGE.topes(_lun(4)))
os.environ.pop("NAC_WEB_GENERALES")
chequear("agenda: a qué corrida pertenece cada hora (cron-job.org puede llegar unos minutos antes)",
         AGE.corrida(_lun(3, 55)) == _lun(4) and AGE.corrida(_lun(4, 20)) == _lun(4)
         and AGE.corrida(_lun(12)) == _lun(4) and AGE.corrida(_lun(22, 5)) == _lun(22)
         and AGE.corrida(_lun(2)) == _lun(22) - timedelta(days=1))
chequear("agenda: la sección de cada general; para las redes, lo provincial o local no es nacional",
         [AGE.subgeneral({"url": f"https://www.infobae.com/{x}/2026/10/20/n/"}) for x in
          ("politica", "judiciales", "economia", "sociedad", "salud")]
         == ["politica", "sociedad", "economia", "sociedad", "sociedad"]
         and AGE.subgeneral({"url": "https://www.infobae.com/politica/2026/10/20/n/", "nivel": "provincia"}) == "")
chequear("agenda: en la web de las 4, lo provincial también entra",
         AGE.subgeneral({"url": "https://www.infobae.com/politica/2026/10/20/n/", "nivel": "provincia"},
                        solo_nacional=False) == "politica")
chequear("mundo: internacionales con violencia, conflicto o algo policial, sí; lo demás, no",
         AGE.es_mundo({"titulo": "Francia: toques de queda tras violentas protestas y saqueos"})
         and AGE.es_mundo({"titulo": "Tiroteo en una escuela de Texas: hay tres heridos"})
         and AGE.es_mundo({"titulo": "Detuvieron al líder de un cártel narco en México"})
         and not AGE.es_mundo({"titulo": "El papa León XIV recibió a artistas en el Vaticano"})
         and not AGE.es_mundo({"titulo": "Elecciones en Estados Unidos: qué votan este martes"}))


def _nv(titulo, seccion, slug, cat, cuando):
    return dict(nota_cat(titulo, seccion, slug), categoria=cat, fecha=cuando.timestamp() - 3600)


VIDEO = {"video": "https://cdn.jwplayer.com/videos/v.mp4", "imagen": ""}
SIN = {"video": "", "imagen": ""}
FOTO_OK.parent.mkdir(parents=True, exist_ok=True)
Image.new("RGB", (1200, 800), (120, 90, 60)).save(FOTO_OK, "JPEG")

# Lunes 04:00: SOLO WEB. Las generales (también la provincial), los virales sin video, el mundo que no es
# violento… todo a la web; deportes no; nada a las redes.
PA.MEMORIA = estado_tmp / "nacionales_agenda.json"
reloj["ahora"] = _lun(4, 2)
_gen = [dict(nota_cat("Aumentan las tarifas de luz y gas desde noviembre en todo el país", "economia", "ag1"),
             fecha=_lun(3).timestamp()),
        dict(nota_cat("La CGT anunció un paro general para fin de mes", "politica", "ag2"), fecha=_lun(3).timestamp()),
        dict(nota_cat("El Senado aprobó la ley de financiamiento universitario", "politica", "ag3"),
             fecha=_lun(3).timestamp()),
        dict(nota_cat("Vacunación antigripal: amplían la campaña a los mayores de 50", "sociedad", "ag4"),
             fecha=_lun(3).timestamp())]
_var = [_nv("El video del perro que aprendió a abrir la heladera", "virales", "av1", "virales", _lun(4)),
        _nv("Elecciones en Estados Unidos: qué votan este martes", "america", "av2", "internacionales", _lun(4)),
        _nv("Netflix estrena en noviembre la serie de Mafalda", "que-puedo-ver", "av5", "cine_series", _lun(4)),
        _nv("Boca le ganó a Racing y quedó puntero del Torneo Clausura", "deportes", "av4", "deportes", _lun(4))]
llamadas.clear()
inf_a = PA.pasada(True, redactar=redactar_lam, notas=_gen, notas_variedad=_var, agenda=True,
                  leer_pagina=lambda u: SIN)
_titulos = " ".join(p["titulo_original"] for p in inf_a["piezas"])
_redes = {l[0] for l in llamadas} - {"web", "release"}
chequear("agenda 04: todo a la web y NADA a las redes (ni Short, ni Facebook, ni Instagram)",
         inf_a["piezas"] and all(p.get("formato") == "web" and _OK_WEB(p) for p in inf_a["piezas"])
         and not _redes and not any(k in p for p in inf_a["piezas"] for k in ("youtube", "facebook", "instagram")))
chequear("agenda 04: las 4 generales, el viral sin video, el mundo no violento y la serie; deportes no",
         len(inf_a["piezas"]) == 7 and "Boca" not in _titulos and "perro" in _titulos and "Elecciones" in _titulos,
         )
if len(inf_a["piezas"]) != 7:
    print("   ", [p["titulo_original"][:30] for p in inf_a["piezas"]], inf_a["descartadas"], inf_a["fallas"])
chequear("agenda 04: sin turnos ni esperas (en la web no hace falta espaciar)", not inf_a.get("fila"))
chequear("agenda 04 (v11): las generales no repiten lo que ya salió en política, economía y sociedad",
         inf_a.get("por_categoria", {}).get("") == 0)

# v11 (25/10/2026): con 1 de política, 1 de economía y 1 de sociedad, la general que sobra entra igual por
# «generales» (lo que antes subía la corrida de las 22).
_mem_agenda = PA.MEMORIA
for _k in ("POLITICA", "ECONOMIA", "SOCIEDAD"):
    os.environ[f"NAC_WEB_{_k}"] = "1"
PA.MEMORIA = estado_tmp / "nacionales_v11.json"
inf_g = PA.pasada(False, redactar=redactar_lam, notas=_gen, notas_variedad=[], agenda=True,
                  leer_pagina=lambda u: SIN)
_pc = inf_g.get("por_categoria", {})
chequear("agenda 04 (v11): la general que no entró en su sección sale por «generales»",
         len(inf_g["piezas"]) == 4 and _pc.get("") == 1
         and sum(_pc.get(s, 0) for s in ("politica", "economia", "sociedad")) == 3)
if len(inf_g["piezas"]) != 4:
    print("   ", _pc, [p["titulo_original"][:30] for p in inf_g["piezas"]], inf_g["descartadas"], inf_g["fallas"])
for _k in ("POLITICA", "ECONOMIA", "SOCIEDAD"):
    os.environ.pop(f"NAC_WEB_{_k}")

# v12 (25/10/2026, noche): 5 virales más, con su video, como Short + web. Sin Facebook ni Instagram; la viral
# sin video no va al Short pero sí a la web.
PA.MEMORIA = estado_tmp / "nacionales_v12.json"
_vir = [_nv(t, "virales", f"vs{i}", "virales", _lun(4)) for i, t in enumerate((
    "Un gato se subió al techo de un colectivo y recorrió la ciudad",
    "La reacción de una abuela al probar sushi por primera vez",
    "Un bebé imitó a su padre tocando la batería en un recital",
    "El loro que canta el himno nacional en un balcón de Rosario",
    "Una novia llegó a su boda en tractor y sorprendió a los invitados",
    "El perro bombero que rescató a un cachorro de una inundación",
    "Un nene de 6 años armó un cohete de cartón que voló diez metros",
    "La tortuga más vieja del zoológico festejó 120 años con torta"))]
_con_video = {v["url"] for v in _vir[:6]}
llamadas.clear()
inf_s = PA.pasada(True, redactar=redactar_lam, notas=[], notas_variedad=_vir, agenda=True,
                  leer_pagina=lambda u: VIDEO if u in _con_video else SIN)
_pc = inf_s.get("por_categoria", {})
_shorts = [p for p in inf_s["piezas"] if _ok_red(p, "youtube")]
chequear("agenda 04 (v12): 5 virales con Short + web y las que siguen, solo web",
         _pc.get("virales_short") == 5 and _pc.get("virales") == 3 and len(_shorts) == 5
         and all(_OK_WEB(p) for p in inf_s["piezas"]))
if _pc.get("virales_short") != 5 or _pc.get("virales") != 3:
    print("   ", _pc, inf_s["descartadas"], inf_s["fallas"])
chequear("agenda 04 (v12): el Short va adentro de la nota de la web, y nada a Facebook ni al feed de Instagram",
         sum(1 for l in llamadas if l[0] == "web" and l[2]) == 5
         and not {l[0] for l in llamadas} & {"facebook"}
         and not any(k in p for p in inf_s["piezas"] for k in ("facebook", "instagram")))
# 10/11/2026: cada viral con Short sale además como reel de PRUEBA en Instagram. Desde el 12/11/2026 va a la
# FILA ÚNICA: la de las 4 deja el video en el Release y el reel «pendiente»; la fila publica uno cada 30 minutos
# desde las 17, primero las virales y después los policiales, y solo reels hechos con VIDEO.
_prueba = [p for p in inf_s["piezas"] if (p.get("ig_prueba") or {}).get("estado") == "pendiente"]
chequear("virales (12/11/2026): a las 4 las 5 con Short (con video) dejan su reel de PRUEBA en la fila, sin publicar",
         len(_prueba) == 5 and all(p.get("youtube") for p in _prueba)
         and all(p["ig_prueba"].get("video_url", "").startswith("https://gh/prueba_") for p in _prueba)
         and all(p["ig_prueba"].get("para") == "fila de las 18" for p in _prueba)
         and not any(l[0] == "ig_publicar" for l in llamadas))
chequear("virales: las solo web no llevan reel de prueba",
         not any("ig_prueba" in p for p in inf_s["piezas"] if not p.get("youtube")))
# Los policiales de la fila viven en la memoria de policiales: un ledger de prueba.
_ledger_antes = PUB.LEDGER
PUB.LEDGER = estado_tmp / "publicados_fila.json"
_dia_v = _lun(4).date()
_utc = lambda h: (datetime.combine(_dia_v, datetime.strptime(h, "%H:%M").time(), PA.TZ_AR)  # noqa: E731
                  .astimezone(timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds"))
PUB.guardar_ledger({
    "pol1": {"titular": "Choque en la ruta 5", "ultimo": datetime.now().isoformat(timespec="seconds"),
             "ig_prueba": {"estado": "pendiente", "cuando": _utc("19:40"), "video_url": "https://gh/pol1.mp4",
                           "caption": "Choque", "ubicacion": "123"}},
    "pol0": {"titular": "Robo en Bragado", "ultimo": datetime.now().isoformat(timespec="seconds"),
             "ig_prueba": {"estado": "pendiente", "cuando": _utc("19:10"), "video_url": "https://gh/pol0.mp4",
                           "caption": "Robo"}}})
_ig_params = []
_cl_antes, _pc_antes, _ahora_antes = PUB._contenedor_listo, PUB._publicar_contenedor, PA._ahora
PUB._contenedor_listo = lambda uid, tok, params: _ig_params.append(dict(params)) or "c"
PUB._publicar_contenedor = lambda uid, tok, cid, cap: f"m{len(_ig_params)}"


def _turno_a_las(h):
    PA._ahora = lambda: datetime.combine(_dia_v, datetime.strptime(h, "%H:%M").time(), PA.TZ_AR)
    return PA.corrida_ig_prueba(True)


# 14/11/2026: DOS FRANJAS. Virales a las 18:00, 18:30, 19:00 y 19:30; policiales de 20:00 a 22:00.
_inf_1750 = _turno_a_las("17:50")
chequear("fila: antes de las 18 no sale nada", not _ig_params and "todavía no" in _inf_1750["turno"])
_inf_1802 = _turno_a_las("18:02")
chequear("fila: a las 18 sale UNA viral, como reel de PRUEBA sin colab",
         len(_ig_params) == 1 and _ig_params[0]["video_url"].startswith("https://gh/prueba_")
         and json.loads(_ig_params[0]["trial_params"]) == {"graduation_strategy": "SS_PERFORMANCE"}
         and "collaborators" not in _ig_params[0] and _inf_1802["pendientes"] == 7
         and _inf_1802["franja"] == "viral")
_turno_a_las("18:15")
chequear("fila: la corrida de las 18:15 no publica (el turno de las 18:00 ya tiene su reel)", len(_ig_params) == 1)
for _h in ("18:31", "19:00", "19:30"):
    _turno_a_las(_h)
chequear("fila: 18:30, 19 y 19:30 → otras 3 virales, de a una",
         len(_ig_params) == 4 and all(x["video_url"].startswith("https://gh/prueba_") for x in _ig_params))
_inf_1945 = _turno_a_las("19:45")
chequear("fila: la quinta viral NO sale a las 19:45 (las virales tienen 4 turnos, de 18 a 19:30)",
         len(_ig_params) == 4 and "19:30 ya tiene" in _inf_1945["turno"])
_inf_2001 = _turno_a_las("20:01")
chequear("fila: a las 20 sale el policial que espera hace más (la viral que sobró no le gana)",
         len(_ig_params) == 5 and _ig_params[4]["video_url"] == "https://gh/pol0.mp4"
         and "location_id" not in _ig_params[4] and _inf_2001["franja"] == "policial")
_led = PUB.cargar_ledger()
chequear("fila: el policial queda publicado en la memoria de policiales",
         _led["pol0"]["ig_prueba"]["estado"] == "ok" and _led["pol1"]["ig_prueba"]["estado"] == "pendiente")
_turno_a_las("20:16")
chequear("fila: la corrida de las 20:16 no publica (el turno de las 20:00 ya tiene el suyo)", len(_ig_params) == 5)
_turno_a_las("20:31")
chequear("fila: el turno de las 20:30 → el otro policial, con la ubicación del hecho",
         len(_ig_params) == 6 and _ig_params[5]["video_url"] == "https://gh/pol1.mp4"
         and _ig_params[5].get("location_id") == "123")
_inf_vacia = _turno_a_las("21:01")
chequear("fila: sin policiales en la fila no se publica nada, aunque quede una viral",
         len(_ig_params) == 6 and _inf_vacia["pendientes"] == 1)
PUB._contenedor_listo, PUB._publicar_contenedor, PA._ahora = _cl_antes, _pc_antes, _ahora_antes
PUB.LEDGER = _ledger_antes
# Los turnos, sueltos: 11 por día como mucho; virales de 18 a 19:30 y policiales de 20 a 22; lo vencido no se intenta.
_a = lambda h: datetime.combine(_dia_v, datetime.strptime(h, "%H:%M").time(), PA.TZ_AR)  # noqa: E731
_pol = [(_a(h), "policial") for h in ("20:00", "20:30", "21:00", "21:30")]
chequear("turnos: con 11 hoy ya no sale otro; a las 23 tampoco; a las 22:10 se recupera el de las 22, a las 22:20 ya no",
         "tope 11" in PA.turno_ig_prueba(_a("21:59"), [(_a("18:00"), "viral")] * 11)
         and "último turno" in PA.turno_ig_prueba(_a("23:00"), [])
         and PA.turno_ig_prueba(_a("22:10"), _pol) == ""
         and "último turno" in PA.turno_ig_prueba(_a("22:20"), _pol))
chequear("turnos: las virales publicadas no le ocupan el turno a los policiales (y al revés)",
         PA.turno_ig_prueba(_a("20:25"), [(_a(h), "viral") for h in ("18:00", "18:30", "19:00", "19:30")]) == ""
         and PA.turno_ig_prueba(_a("18:40"), [(_a("18:00"), "viral")]) == ""
         and "ya tiene" in PA.turno_ig_prueba(_a("18:40"), [(_a("18:00"), "viral"), (_a("18:30"), "viral")]))
chequear("turnos: franja de las virales hasta las 19:59, de los policiales desde las 20:00",
         PA.franja_ig_prueba(_a("19:59")) == "viral" and PA.franja_ig_prueba(_a("20:00")) == "policial")
_, _fila_v, _venc = PA.fila_ig_prueba(
    {"piezas": {"vieja": {"dia": (_dia_v - timedelta(days=1)).isoformat(),
                          "ig_prueba": {"estado": "pendiente", "video_url": "https://gh/v",
                                        "cuando": _a("04:00").isoformat()}}}},
    {"polvieja": {"ig_prueba": {"estado": "pendiente", "video_url": "https://gh/p", "cuando": _utc("19:00")}}},
    _a("17:00") + timedelta(days=1))
chequear("fila: la viral de ayer y el policial de hace 22 h están vencidos (el Release los borra a las 24 h)",
         not _fila_v and len(_venc) == 2)
_c = PA.ig_prueba_virales()
os.environ["NAC_IG_PRUEBA_VIRALES"] = "0"
chequear("virales: hasta 11 a la fila por día de fábrica; NAC_IG_PRUEBA_VIRALES=0 los apaga",
         _c == 11 and PA.ig_prueba_virales() == 0 and PA.ig_prueba_por_dia() == 11)
os.environ.pop("NAC_IG_PRUEBA_VIRALES")
_mem_p = {"piezas": {f"u{i}": {"dia": "2026-11-10", "ig_prueba": {"estado": "ok" if i % 2 else "pendiente"}}
                     for i in range(5)}}
chequear("virales: cuenta las de hoy (publicadas o en la fila)",
         PA._ig_prueba_hoy(_mem_p, "2026-11-10") == 5 and PA._ig_prueba_hoy(_mem_p, "2026-11-11") == 0)
os.environ["NAC_IG_PRUEBA_HORA"] = "20:30"
chequear("fila: NAC_IG_PRUEBA_HORA cambia el primer turno (18:00 de fábrica; una hora mal escrita no rompe)",
         PA.ig_prueba_hora() == "20:30")
os.environ["NAC_IG_PRUEBA_HORA"] = "a la noche"
chequear("...", PA.ig_prueba_hora() == "18:00" and PA.ig_prueba_virales_fin() == "19:30"
         and PA.ig_prueba_pol_hora() == "20:00" and PA.ig_prueba_fin() == "22:00")
os.environ.pop("NAC_IG_PRUEBA_HORA")
os.environ["NAC_SHORT_VIRALES"] = "0"
chequear("agenda v12: NAC_SHORT_VIRALES=0 saca los Shorts de las virales", "virales_short" not in AGE.topes(_lun(4)))
os.environ.pop("NAC_SHORT_VIRALES")
PA.MEMORIA = _mem_agenda

# 26/10/2026: la IA marca los virales entre las últimas noticias generales (las secciones de virales casi no
# publican). Un policial no se le pasa nunca, ni lo que ya tiene categoría.
_ahora_v = _lun(4).timestamp()
_gen_v = [dict(url=f"https://tn.com.ar/sociedad/2026/10/19/g{i}/", titulo=t, categoria="", fecha=_ahora_v - 3600)
          for i, t in enumerate(("Una pareja construyó una casa con 1100 neumáticos",
                                 "El Gobierno anunció una baja de retenciones",
                                 "Robaron una moto en la puerta de una casa",
                                 "El perro que esperó a su dueño diez años en la estación"))]
_gen_v.append(dict(url="https://www.infobae.com/deportes/2026/10/19/x/", titulo="Boca ganó el clásico",
                   categoria="", fecha=_ahora_v - 3600))
_gen_v.append(dict(url="https://tn.com.ar/sociedad/2026/10/15/vieja/", titulo="Un gato que toca el piano",
                   categoria="", fecha=_ahora_v - 5 * 86400))
_vistos = []


def _ia_virales(system, material):
    _vistos.append(material)
    return {"virales": [1, 3, 3, 99]}, "falsa"


_n_v = CAT.marcar_virales_ia(_gen_v, _ahora_v, redactar=_ia_virales)
chequear("virales por IA: marca las que elige la IA, sin repetir ni salirse de la lista",
         _n_v == 2 and [n["categoria"] for n in _gen_v[:4]] == ["virales", "", "", "virales"]
         and all(n.get("viral_ia") for n in _gen_v if n["categoria"] == "virales"))
chequear("virales por IA: ni policiales, ni lo que ya tiene sección (deportes), ni lo viejo llegan a la IA",
         "Robaron" not in _vistos[0] and "Boca" not in _vistos[0] and "piano" not in _vistos[0])
os.environ["NAC_VIRALES_IA"] = "0"
chequear("virales por IA: NAC_VIRALES_IA=0 la apaga",
         CAT.marcar_virales_ia([dict(_gen_v[1], categoria="")], _ahora_v, redactar=_ia_virales) == 0)
os.environ.pop("NAC_VIRALES_IA")

# Una nota que Gemini se niega a redactar (contenido bloqueado) es un descarte, no una falla de la corrida.
PA.MEMORIA = estado_tmp / "nacionales_bloqueo.json"
reloj["ahora"] = _lun(4, 2)


def _bloqueada(system, material):
    raise RuntimeError("gemini: Gemini devolvió algo inesperado: {'promptFeedback': {'blockReason': "
                       "'PROHIBITED_CONTENT'}}")


inf_b = PA.pasada(True, redactar=_bloqueada, notas=_gen[:1], notas_variedad=[], agenda=True,
                  leer_pagina=lambda u: SIN)
chequear("contenido bloqueado por la IA: va a descartadas y la corrida no queda en rojo",
         not inf_b["fallas"] and any("contenido bloqueado" in d["motivo"] for d in inf_b["descartadas"]))
PA.MEMORIA = _mem_agenda

# Lunes 22:00: el carrusel con las 10 más importantes del día (las de la web de las 4 + lo nuevo de la noche,
# que también queda en la web). Instagram + álbum de Facebook.
reloj["ahora"] = _lun(22, 1)
_noche = [dict(nota_cat("El Gobierno anunció una baja de retenciones al trigo y al maíz", "economia", "ag5"),
               fecha=_lun(21).timestamp()),
          dict(nota_cat("Récord de turistas en el fin de semana largo de noviembre", "sociedad", "ag6"),
               fecha=_lun(21).timestamp())]
llamadas.clear()
_album = []
PA.publicar_album_facebook = lambda jpgs, msg: _album.append((len(jpgs), msg)) or {"id": "album", "fotos": len(jpgs)}
_foto_fb = []
_o_foto = PA.publicar_foto_facebook
PA.publicar_foto_facebook = lambda jpg, msg: _foto_fb.append((str(jpg), msg)) or {"id": "foto"}
inf_c = PA.pasada(True, redactar=redactar_lam, notas=_noche, notas_variedad=[], agenda=True,
                  leer_pagina=lambda u: SIN)
_c = inf_c.get("carrusel") or {}
_hijos = [l for l in llamadas if l[0] == "ig_contenedor"]
chequear("agenda 22: un carrusel con las generales de hoy (4 de la web de las 4 + 2 nuevas)",
         _c.get("estado") == "ok" and len(_c.get("piezas") or []) == 6
         and len(_hijos) == 6 + 1 and _hijos[-1][1] == "CAROUSEL")
if _c.get("estado") != "ok" or len(_c.get("piezas") or []) != 6:
    print("   ", _c, inf_c.get("elegidas_carrusel"), inf_c["descartadas"], inf_c["fallas"])
chequear("agenda 22: lo nuevo de la noche también queda como nota en la web",
         sum(1 for l in llamadas if l[0] == "web") == 2
         and {e["de"] for e in inf_c.get("elegidas_carrusel") or []} == {"web de hoy", "nueva"})
chequear("agenda 22: las de la web de las 4 que no son generales (viral, mundo, serie) no van al carrusel",
         not any(t in " ".join(e["titular"] for e in inf_c.get("elegidas_carrusel") or [])
                 for t in ("perro", "Elecciones", "Mafalda")))
chequear("agenda 22 (28/11/2026): en Facebook, sin álbum: UNA foto con el link a la sección",
         not _album and len(_foto_fb) == 1 and _foto_fb[0][0].endswith("carrusel_01.jpg")
         and PA.SECCION_WEB in _foto_fb[0][1] and (_c.get("facebook") or {}).get("estado") == "ok")
PA.publicar_foto_facebook = _o_foto
chequear("agenda 22: ni Short ni reels", not any(l[0] == "youtube" for l in llamadas))
chequear("carrusel: el texto numera hasta 10",
         "🔟 Diez" in PA.caption_carrusel([f"T{i}" for i in range(9)] + ["Diez"], _lun(22)))
os.environ["NAC_TODO_REEL"] = "0"

# --- 24/10/2026 (noche): el resumen de las 10 del día es un REEL que se publica a las 23:00 ---
os.environ.pop("NAC_RESUMEN_FORMATO")
chequear("resumen: de fábrica es CARRUSEL desde el 25/10/2026 (NAC_RESUMEN_FORMATO=reel vuelve al reel)",
         PA.resumen_formato() == "carrusel")
os.environ["NAC_RESUMEN_FORMATO"] = "reel"
_mar = lambda h, m=0: datetime(2026, 10, 20, h, m, tzinfo=AR)      # noqa: E731 — martes
reloj["ahora"] = _mar(22, 1)
_noche2 = [dict(nota_cat("El Banco Central bajó la tasa de interés por segunda vez en el mes", "economia", "bm1"),
                fecha=_mar(21).timestamp()),
           dict(nota_cat("Diputados aprobó la ley de financiamiento universitario", "politica", "bm2"),
                fecha=_mar(21).timestamp()),
           dict(nota_cat("Vacunación antigripal: amplían la campaña a mayores de 50", "sociedad", "bm3"),
                fecha=_mar(20).timestamp())]
llamadas.clear()
_reels, _fb_reels = [], []
_pub_reel0, _pub_fb0 = PA.publicar_reel_instagram, PUB.publicar_facebook
PA.publicar_reel_instagram = lambda mp4, cap, marca, portada="": _reels.append(
    (Path(mp4), cap, Path(portada), reloj["ahora"])) or {"id": "reel23"}
PUB.publicar_facebook = lambda pieza, mp4, url_web="": _fb_reels.append((pieza, Path(mp4))) or {"id": "fbreel"}
try:
    inf_r = PA.pasada(True, redactar=redactar_lam, notas=_noche2, notas_variedad=[], agenda=True,
                      leer_pagina=lambda u: SIN)
finally:
    PA.publicar_reel_instagram, PUB.publicar_facebook = _pub_reel0, _pub_fb0
_c = inf_r.get("carrusel") or {}
chequear("resumen 22→23: la corrida de las 22 espera y el reel sale a las 23:00",
         len(_reels) == 1 and _reels[0][3].hour == 23 and _reels[0][3].minute == 0 and _c.get("formato") == "reel")
if _reels:
    from PIL import Image as _ImR
    import subprocess as _sp, imageio_ffmpeg as _iff
    _info = _sp.run([_iff.get_ffmpeg_exe(), "-i", str(_reels[0][0])], capture_output=True, text=True).stderr
    chequear("resumen: un video vertical 1080x1920 con una placa cada 5 segundos, portada 9:16",
             "1080x1920" in _info and _ImR.open(_reels[0][2]).size == (1080, 1920)
             and f"Duration: 00:00:{5 * (_c.get('diapositivas') or 0):02d}" in _info)
    chequear("resumen: el texto del reel es el del resumen (sin carrusel de Instagram)",
             _reels[0][1].startswith("Noticias nacionales de hoy") and not any(l == ("ig_contenedor", "CAROUSEL")
                                                                                for l in llamadas))
chequear("resumen: el mismo reel sale en Facebook con el link a la sección",
         len(_fb_reels) == 1 and PA.SECCION_WEB in _fb_reels[0][0]["descripcion_tiktok"]
         and (_c.get("facebook") or {}).get("estado") == "ok")

os.environ.pop("NAC_RESUMEN_FORMATO")

# --- 25/10/2026: el resumen vuelve a CARRUSEL, igual a las 23:00 ---
_mie = lambda h, m=0: datetime(2026, 10, 21, h, m, tzinfo=AR)      # noqa: E731 — miércoles
reloj["ahora"] = _mie(22, 1)
_noche3 = [dict(nota_cat("Aumentan los peajes de la autopista Acceso Oeste desde noviembre", "economia", "cm1"),
                fecha=_mie(21).timestamp()),
           dict(nota_cat("Paro docente de SUTEBA: no habrá clases el lunes", "sociedad", "cm2"),
                fecha=_mie(21).timestamp())]
_hora_car = []
_pc0 = PA.publicar_carrusel
PA.publicar_carrusel = lambda jpgs, cap, marca, *_: _hora_car.append(reloj["ahora"]) or {"id": "car23", "diapositivas": len(jpgs)}
try:
    inf_k = PA.pasada(True, redactar=redactar_lam, notas=_noche3, notas_variedad=[], agenda=True,
                      leer_pagina=lambda u: SIN)
finally:
    PA.publicar_carrusel = _pc0
chequear("resumen carrusel: la corrida de las 22 lo publica a las 23:00 en Instagram",
         len(_hora_car) == 1 and (_hora_car[0].hour, _hora_car[0].minute) == (23, 0)
         and (inf_k.get("carrusel") or {}).get("estado") == "ok")

# --- 25/10/2026: cercanía con Chivilcoy (peajes, SUTEBA, Cuenta DNI…) le gana a la política general ---
_ah = time.time()
_pt = lambda t, sec: F.puntuar({"titulo": t, "resumen": "", "cuerpo": "", "fecha": _ah,  # noqa: E731
                                "url": f"https://www.infobae.com/{sec}/2026/10/25/x/"}, _ah)[0]
chequear("cercanía: peajes del Acceso Oeste, paro de SUTEBA y Cuenta DNI pasan a la interna política",
         min(_pt("Aumentan los peajes de la autopista Acceso Oeste desde noviembre", "economia"),
             _pt("Paro docente de SUTEBA: no habrá clases el lunes", "sociedad"),
             _pt("Cuenta DNI: los descuentos de noviembre en supermercados", "economia"))
         > _pt("Tensa negociación en el Senado por promesas incumplidas de la Casa Rosada", "politica") + 20)
chequear("cercanía: lo de afuera sigue afuera aunque nombre un tema cercano",
         _pt("Paro de transporte en Brasil: protestas en San Pablo", "politica") == 0)

# v14 (30/10/2026): notas de servicio (ANSES, jubilaciones, dólar) primeras en la web, con firma intercalada.
for _t in ("ANSES: cuándo cobran los jubilados en noviembre", "Dólar hoy: a cuánto cotiza este jueves",
           "Aguinaldo de diciembre: quiénes lo cobran", "Jubilados: el haber mínimo sube en noviembre",
           "Plazo fijo: cuánto paga el banco por $1.000.000"):
    chequear(f"servicio: «{_t}»", AGE.es_servicio({"titulo": _t}))
for _t in ("Le robaron los dólares a un jubilado en Mercedes", "Milei habló en el Congreso",
           "Boca ganó el clásico"):
    chequear(f"no es servicio: «{_t}»", not AGE.es_servicio({"titulo": _t}))
os.environ["NAC_WEB_SERVICIOS"] = "0"
chequear("NAC_WEB_SERVICIOS=0 apaga la fila de servicio", "servicios" not in AGE.topes(_lun(4)))
os.environ.pop("NAC_WEB_SERVICIOS")

chequear("10/12: de fábrica, sin carrusel de nacionales y sin firma personal en las notas de servicio",
         _carrusel_de_fabrica is False and _firma_de_fabrica is False)
_m_f = {}
_firmas = [PA._firma_servicio(_m_f, True) for _ in range(5)]
chequear("firma intercalada: Matías, Eduardo, Matías…",
         _firmas == ["Matías Zucchi", "Eduardo Beltramo", "Matías Zucchi", "Eduardo Beltramo", "Matías Zucchi"])
_m_s = {"firma_servicio": "Matías Zucchi"}
chequear("simulando no se gasta el turno de la firma",
         PA._firma_servicio(_m_s, False) == "Eduardo Beltramo" and _m_s["firma_servicio"] == "Matías Zucchi")
_pz = {"web": {"titulo": "ANSES: cuándo cobran", "cuerpo": "Primer párrafo.\n\nSegundo."}}
PA.firmar(_pz, "Eduardo Beltramo")
chequear("la firma va al pie del cuerpo de la web (la lee diario_web)",
         _pz["web"]["cuerpo"].endswith("\n\nPor Eduardo Beltramo.") and _pz["firma"] == "Eduardo Beltramo")

_vistas = []
_orig_upw, _orig_elegir = PA._una_pieza_web, PA.elegir
PA._una_pieza_web = lambda c, *a, **k: _vistas.append((c["titulo"], k.get("con_firma"), k.get("con_short"))) or {}
PA.elegir = lambda *a, **k: True
try:
    PA.corrida_web({"servicios": [{"titulo": "ANSES paga", "url": "s1"}, {"titulo": "Dólar hoy", "url": "s2"}],
                    "politica": [{"titulo": "Política", "url": "p1"}],
                    "virales_short": [{"titulo": "Viral", "url": "v1"}]},
                   {"servicios": 2, "politica": 1, "virales_short": 1}, {}, False, Path("."), _lun(4), "x",
                   None, lambda u: {}, {})
finally:
    PA._una_pieza_web, PA.elegir = _orig_upw, _orig_elegir
chequear("corrida web: las de servicio salen PRIMERAS y firmadas; las demás sin firma",
         _vistas[:2] == [("ANSES paga", True, False), ("Dólar hoy", True, False)]
         and all(not f for _t, f, _s in _vistas[2:]))
_ts = _lun(4).timestamp()
_cola_s = PA.cola_servicios(
    [{"titulo": "Jubilaciones: cuánto cobran en noviembre", "url": "g1", "puntos": 90, "fecha": _ts - 3600},
     {"titulo": "Milei viajó a Brasil", "url": "g2", "puntos": 99, "fecha": _ts - 3600}],
    [{"titulo": "ANSES: quiénes cobran hoy, lunes 19 de octubre", "url": "https://www.infobae.com/economia/a/",
      "fecha": _ts - 1800},
     {"titulo": "Dólar hoy: a cuánto cotiza", "url": "https://www.infobae.com/economia/b/", "fecha": _ts - 600},
     {"titulo": "Robaron dólares de una casa", "url": "https://www.infobae.com/sociedad/policiales/c/",
      "fecha": _ts - 600},
     {"titulo": "ANSES: quiénes cobran hoy, jueves 15 de octubre", "url": "https://www.infobae.com/economia/v/",
      "fecha": _ts - 4 * 86400}], _ts)
chequear("cola de servicio: las generales de servicio primero y las «de todos los días» de Infobae después "
         "(sin policiales ni lo viejo)",
         [c["url"] for c in _cola_s] == ["g1", "https://www.infobae.com/economia/b/",
                                          "https://www.infobae.com/economia/a/"])

# --- 16/12/2026: los videos propios de Crónica (su reproductor, HLS) ---------------------------------------
import base64 as _b64  # noqa: E402
from nacionales import portales as _PO  # noqa: E402


def _reproductor(titulo, seg, hls="https://vod/x/Playlist.m3u8"):
    d = {"asset": {"metadata": {"title": titulo, "duration": str(seg)}, "publishPoints": {"hls": hls}}}
    return '<script>f(JSON.parse(atob("%s")))</script>' % _b64.b64encode(
        json.dumps(d, ensure_ascii=False).encode()).decode()


_PAG = ('<html><head><meta charset="ISO-8859-1"><meta property="og:title" content="¡VIDEO! Un comerciante enfrentó a '
        'los ladrones" /></head><body>'
        + "".join('<iframe src="//vmf.edge-apps.net/embed/vod?vid=%d&amp;hash=ab-%d"></iframe>' % (i, i)
                  for i in (1, 2, 3, 3)) + "</body></html>")
_REPRO = {"vid=1&": _reproductor("El gol de Messi en la final del Mundial", 40),
          "vid=2&": _reproductor("Comerciante enfrentó a ladrones", 300, "https://vod/largo/Playlist.m3u8"),
          "vid=3&": _reproductor("Comerciante enfrentó a los ladrones", 110, "https://vod/bueno/Playlist.m3u8")}


class _RespCR:
    def __init__(self, t, tipo="text/html"):
        self.content, self.headers = t.encode("latin-1", "replace"), {"content-type": tipo}
        self.text = self.content.decode("utf-8", "replace")

    def raise_for_status(self):
        pass


class _CliCR:
    def get(self, url, **k):
        return _RespCR(next((v for c, v in _REPRO.items() if c in url), _PAG))


_f = _PO.leer("https://www.cronica.com.ar/policiales/x/", _CliCR())
chequear("Crónica: los acentos del título, aunque el servidor no diga la codificación", "enfrentó" in _f["titulo"])
chequear("Crónica: cada reproductor una sola vez", len(_f["cronica"]) == 3)
chequear("Crónica: el video de la nota, no el de otra ni el de más de 3 minutos",
         _f["video"] == "https://vod/bueno/Playlist.m3u8")
chequear("Crónica: el título del video viaja para el control", "Comerciante enfrentó" in _f["video_nombre"])
_REPRO = {k: "<html></html>" for k in _REPRO}
chequear("Crónica: si el reproductor no contesta lo esperado, sin video y sin romper",
         _PO.leer("https://www.cronica.com.ar/policiales/x/", _CliCR())["video"] == "")
chequear("Crónica: el texto en UTF-8 adentro de una página ISO se arregla, y lo sano no se toca",
         _PO._sin_mojibake("últimas".encode().decode("latin-1")) == "últimas" and _PO._sin_mojibake("último año") == "último año")
_M3U = ("#EXTM3U\n#EXT-X-STREAM-INF:BANDWIDTH=6800000\nalto.m3u8\n#EXT-X-STREAM-INF:BANDWIDTH=2428000\nmedio.m3u8\n"
        "#EXT-X-STREAM-INF:BANDWIDTH=278000\nbajo.m3u8\n")
chequear("HLS: la mejor versión que no pasa el tope",
         FL._variante_hls(_M3U, "https://vod/a/Playlist.m3u8?t") == "https://vod/a/medio.m3u8")
chequear("HLS: sin lista de versiones, la misma dirección", FL._variante_hls("#EXTM3U\n#EXTINF:4\n1.ts", "https://v/x.m3u8")
         == "https://v/x.m3u8")
chequear("HLS: solo los .m3u8", FL._es_hls("https://v/P.m3u8?a=1") and not FL._es_hls("https://v/x.mp4"))

print(f"\n--- {total - len(fallas)}/{total} correctos ---")
sys.exit(1 if fallas else 0)
