# -*- coding: utf-8 -*-
"""Los reels de los informes de FADA (agro/fada.py), sin red: lectura, control de números, ficha y la corrida.

    python tools/test_fada.py
"""
import os
import sys
import tempfile
from datetime import date, datetime
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.stdout.reconfigure(encoding="utf-8")

from agro import fada as F  # noqa: E402

fallas, total = [], 0


def chequear(nombre, condicion):
    global total
    total += 1
    print(("OK " if condicion else "MAL") + " " + nombre)
    if not condicion:
        fallas.append(nombre)


# --- números -------------------------------------------------------------------------------------------
chequear("números: $58, 23%, 4,5 y 1.234", F.numeros("$58 de cada $100, 23% y 4,5 millones, 1.234 t") ==
         {58.0, 100.0, 23.0, 4.5, 1234.0})
fuente = "9 de cada 10 cargas viajan por ruta. Transportar granos es 36% más caro que en EEUU y 10% más que en Brasil."
chequear("un número que está pasa", F.numeros_ausentes(["El 36% más caro"], fuente) == [])
chequear("un número inventado no pasa", len(F.numeros_ausentes(["Es 45% más caro"], fuente)) == 1)
chequear("una comparación dada vuelta no pasa («EEUU 36% más barato» por «36% más caro»)",
         len(F._sentido_dado_vuelta(["Estados Unidos: 36% más barato"], fuente)) == 1
         and not F._sentido_dado_vuelta(["36% más caro que en Estados Unidos"], fuente))
chequear("la unidad «+» se limpia y « %» queda «%»", F._unidad("+") == "" and F._unidad(" %") == "%")

# --- lectura de páginas --------------------------------------------------------------------------------
PAGINA = ('<html><title>Logística agroindustrial – Fundación FADA</title><body>Sumate Informe Logística '
          'agroindustrial 25 noviembre, 2026 Compartir en redes sociales Descargar: '
          '<a href="https://drive.google.com/file/d/ABC_123/view?usp=drive_link">Informe</a> Links #FADAenlos medios '
          '</body></html>')
LISTADO = ('<a href="https://fundacionfada.org/informes/feed/">x</a>'
           '<a href="https://fundacionfada.org/informes/logistica-agroindustrial/">a</a>'
           '<a href="https://fundacionfada.org/informes/logistica-agroindustrial/">a</a>'
           '<a href="https://fundacionfada.org/informes/monitor-ganadero-2026/">b</a>')
chequear("listado: sin repetidos ni el feed", [u.split("/")[-2] for u in F.listar(lambda u: LISTADO)] ==
         ["logistica-agroindustrial", "monitor-ganadero-2026"])
g = F.leer("https://fundacionfada.org/informes/logistica-agroindustrial/", lambda u: PAGINA)
chequear("informe: título, fecha y PDF de Drive", g["titulo"] == "Logística agroindustrial"
         and g["fecha"] == date(2026, 11, 25) and g["pdf"].endswith("export=download&id=ABC_123"))
chequear("PDF de Dropbox con su clave y dl=1",
         F.url_pdf('href="https://www.dropbox.com/scl/fi/xyz/Informe.pdf?rlkey=k1&amp;st=s&amp;dl=0"')
         == "https://www.dropbox.com/scl/fi/xyz/Informe.pdf?rlkey=k1&st=s&dl=1")

# --- la ficha ----------------------------------------------------------------------------------------------
g.update(material=fuente + " Combinar camión y ferrocarril puede bajar 30% el costo del flete. El 70% de la red vial "
                           "está en estado regular o malo. +75% de la Red Vial son caminos de tierra.", slug="logistica")
BUENA = {"apta": True, "titulo": "Cómo viajan los granos", "volanta": "LOGÍSTICA · FADA",
         "pregunta": "¿Cuántas de cada 10 cargas viajan por ruta?", "gancho": "¿Cuántas cargas viajan por ruta?",
         "respuesta": {"numero": 9, "dec": 0, "unidad": "", "texto": "de cada 10 cargas viajan por ruta"},
         "revelacion": "Nueve de cada 10 cargas viajan por ruta.",
         "bloques": [{"volanta": "EEUU", "numero": 36, "unidad": "%", "texto": "más caro que en Estados Unidos",
                      "narracion": "Transportar granos acá es 36% más caro que en Estados Unidos."},
                     {"volanta": "TREN", "numero": 30, "unidad": "%", "texto": "menos de flete con camión y tren",
                      "narracion": "Según FADA, combinar camión y tren puede bajar 30% el flete."},
                     {"volanta": "RUTAS", "numero": 70, "unidad": "%", "texto": "de la red vial, regular o mala",
                      "narracion": "El 70% de la red vial está regular o mala."},
                     {"volanta": "INVENTO", "numero": 45, "unidad": "%", "texto": "dato inventado",
                      "narracion": "Un 45% que no está."},
                     {"volanta": "BRASIL", "titulo": "Más caro que", "filas": [["EEUU", "36%"], ["Brasil", "10%"]],
                      "narracion": "Contra Brasil, 10% más caro."}],
         "cierre": "¿Por dónde sacás la cosecha?", "caption": ["9 de cada 10 cargas viajan por ruta.", "Inventado 99%."],
         "hashtags": ["#Agro", "#Logistica"], "video": "cosecha"}
logs = []
f = F.ficha(g, redactar=lambda s, m: BUENA, log=logs.append)
chequear("ficha: sale con los bloques verificados", not f.get("error") and len(f["bloques"]) == 4)
chequear("el bloque con un número inventado queda afuera", all(b["volanta"] != "INVENTO" for b in f["bloques"])
         and any("INVENTO" in x for x in logs))
chequear("el párrafo del posteo con un número inventado se saca", f["caption"] == ["9 de cada 10 cargas viajan por ruta."])
chequear("la correcta está entre las opciones", f["opciones"][f["correcta"]] == "9")
chequear("marca de agro, sin colaboración y cinco hashtags", f["placa"] == "agro" and f["cuentas"] == "@diarioyradioagro"
         and len(f["hashtags"]) == 5 and f["video_tag"] == "cosecha")
mala = dict(BUENA, respuesta={"numero": 8, "dec": 0, "unidad": "", "texto": "x"}, revelacion="Ocho de cada 10.")
chequear("una respuesta que no está en el informe lo descarta", "error" in F.ficha(g, redactar=lambda s, m: mala))

# --- la corrida (26/11/2026: solo los domingos, hasta 2 informes de la semana) -----------------------------
tmp = Path(tempfile.mkdtemp())
mem = tmp / "fada.json"
publicados, dormido = [], []
informes = [dict(g, slug="logistica", fecha=date(2026, 11, 25), url="https://fundacionfada.org/informes/logistica/"),
            dict(g, slug="ganadero", fecha=date(2026, 11, 27), url="https://fundacionfada.org/informes/ganadero/"),
            dict(g, slug="tributario", fecha=date(2026, 11, 24), url="https://fundacionfada.org/informes/tributario/"),
            dict(g, slug="viejo", fecha=date(2026, 10, 1), url="https://fundacionfada.org/informes/viejo/")]
leer_fn = lambda u: next(x for x in informes if x["url"] == u)  # noqa: E731
kw = dict(ruta_mem=mem, log=lambda *a: None, listar_fn=lambda: [x["url"] for x in informes], leer_fn=leer_fn,
          material_fn=lambda x: x["material"], redactar=lambda s, m: BUENA, dormir=dormido.append,
          armar_video=lambda f_, c, log=print: (c.mkdir(parents=True, exist_ok=True) or
                                                {"archivo": "r.mp4", "portada": "p.jpg", "duracion": 120.0,
                                                 "ancho": 1080, "alto": 1920}),
          publicador=lambda p, log=print: publicados.append(p) or {"instagram": {"id": "1"}, "facebook": {"id": "2"}})
domingo = datetime(2026, 11, 29, 16, 45, tzinfo=F.TZ_AR)
chequear("un jueves no se fija", F.corrida(True, datetime(2026, 11, 26, 16, 45, tzinfo=F.TZ_AR), **kw)["estado"]
         == "otro_dia" and not publicados)
chequear("el domingo fuera de la franja no hace nada",
         F.corrida(True, domingo.replace(hour=10), **kw)["estado"] == "fuera_de_hora")
inf = F.corrida(True, domingo, **kw)
chequear("el domingo publica los dos más nuevos de la semana, en agro y sin colab",
         inf["estado"] == "ok" and [p["id"].split("_")[1].split("-")[0] for p in publicados] == ["ganadero", "logistica"]
         and all(p["colab_diario"] is False for p in publicados))
chequear("entre los dos espera su margen", len(dormido) == 1 and dormido[0] > 0)
m = F.cargar(mem)
chequear("el viejo queda anotado como viejo", m["informes"]["viejo"]["estado"] == "viejo")
chequear("el tercero no sale ese día (tope de 2)", "tributario" not in m["informes"])
chequear("el respaldo del mismo domingo no repite", F.corrida(True, domingo.replace(minute=59), **kw)["estado"]
         == "ya_salio_hoy" and len(publicados) == 2)
mem2 = tmp / "fada2.json"
pub2 = []
tres = lambda f_, g_, c: [dict(f_, clave=f_["clave"] + s_, sub=s_, pieza="video") for s_ in ("_a", "_b", "_c")]  # noqa: E731
kw2 = dict(kw, ruta_mem=mem2, listar_fn=lambda: [informes[1]["url"]], piezas_fn=tres,
           publicador=lambda p, log=print: pub2.append(p["id"]) or {"instagram": {"id": "1"}})
os.environ["FADA_PIEZAS_DIA"] = "2"
r1 = F.corrida(True, domingo, **kw2)
m2 = F.cargar(mem2)
chequear("tope de reels por día: salen 2 de 3 y el informe queda «parcial»",
         len(pub2) == 2 and m2["informes"]["ganadero"]["estado"] == "parcial")
r2 = F.corrida(True, datetime(2026, 12, 6, 16, 45, tzinfo=F.TZ_AR), **kw2)
chequear("el domingo siguiente sale el que faltaba, sin repetir",
         len(pub2) == 3 and len(set(pub2)) == 3 and F.cargar(mem2)["informes"]["ganadero"]["estado"] == "publicado")
os.environ.pop("FADA_PIEZAS_DIA")
os.environ["FADA_DIAS_SEMANA"] = "3"
chequear("FADA_DIAS_SEMANA cambia el día", F.dias_semana() == {3})
os.environ.pop("FADA_DIAS_SEMANA")

# --- sin subtítulos y menos de 1 minuto (26/11/2026) -------------------------------------------------------
from finde import video as V  # noqa: E402
largos = dict(BUENA, bloques=[dict(BUENA["bloques"][2], volanta=f"R{i}") for i in range(14)])
f2 = F.ficha(g, redactar=lambda s, m: largos, log=lambda *a: None)
chequear("sin subtítulos y menos de 1 minuto aunque la IA traiga 14 datos",
         f2["sin_subtitulos"] and V.duracion(f2) <= F.DURACION_TEXTO_MAX and 3 <= len(f2["bloques"]) < 14
         and len(f2["bloques_todos"]) == 14)
chequear("cada dato dura lo que se tarda en leerlo (más texto, más tiempo)",
         V.dur_lectura("bloque", f2, {"numero": 9, "texto": "uno dos"})
         < V.dur_lectura("bloque", f2, {"numero": 9, "texto": "uno dos tres cuatro cinco seis siete ocho nueve diez"}))

# --- los videos del paquete de prensa ------------------------------------------------------------------------
from agro import fada_videos as FV  # noqa: E402
chequear("el link del paquete («Descargá … videos: https://tinyurl…»)",
         FV.link_paquete("<p>📎 Descargá gacetilla, informe, gráficas y videos: https://tinyurl.com/empleofadaoct26🎬 "
                         "Videos</p>") == "https://tinyurl.com/empleofadaoct26")
chequear("el link del paquete en un «acá»",
         FV.link_paquete('Descargá gacetilla, informe, gráficas y videos: <a href="https://bit.ly/abc">acá</a>')
         == "https://bit.ly/abc" and FV.link_paquete("Descargar: Informe Gacetilla") == "")
plano_pag = ("Inicio Videos Eventos " + "x " * 500 + "Descargá …: https://tinyurl.com/x 🎬 Videos 🔹 Lic. Nicolle Pisani Claro - Economista Jefa FADA🔹 Mgter. "
             "Antonella Semadeni - Economista FADA Paquete de este informe")
vs = FV.voceros(plano_pag)
chequear("nombres y cargos de la página, sin «Lic.»", vs == [("Nicolle Pisani Claro", "Economista Jefa FADA"),
                                                           ("Antonella Semadeni", "Economista FADA")])
chequear("quién habla: por el apellido o por el nombre del archivo",
         FV.quien("Antonella Semadeni, Econimista FADA - Oct26.mp4", vs) == ("Antonella Semadeni", "Economista FADA")
         and FV.quien("Juan Pérez, Economista FADA - Oct26.mp4", []) == ("Juan Pérez", "Economista FADA")
         and FV.quien("video1.mp4", vs) == ("", ""))
EMBEBIDA = ('<a href="https://drive.google.com/drive/folders/F1"><div class="flip-entry-title">Gráficas</div></a>'
            '<a href="https://drive.google.com/drive/folders/F2"><div class="flip-entry-title">Videos y audionotas</div></a>'
            '<a href="https://drive.google.com/file/d/P1/view?usp=drive_web"><div class="flip-entry-title">Informe.pdf</div></a>')
SUB = ('<a href="https://drive.google.com/file/d/A1/view"><div class="flip-entry-title">Ana Gómez, Economista FADA.MP3</div></a>'
       '<a href="https://drive.google.com/file/d/V1/view"><div class="flip-entry-title">Ana Gómez, Economista FADA.mp4</div></a>')
vids = FV.videos_del_paquete("https://tinyurl.com/x", get=lambda u: SUB if "F2" in u else EMBEBIDA,
                             final_url=lambda u: "https://drive.google.com/drive/folders/RAIZ")
chequear("de la carpeta, solo los videos (entra a «Videos…», no a «Gráficas»)",
         vids == [{"id": "V1", "nombre": "Ana Gómez, Economista FADA.mp4", "carpeta": False}])
segs = [{"desde": 0.0, "hasta": 4.0, "texto": "La agroindustria genera 4 millones de empleos."},
        {"desde": 4.0, "hasta": 9.5, "texto": "Son 2 de cada 10 puestos de trabajo."},
        {"desde": 9.5, "hasta": 15.0, "texto": "Sin retenciones se podría bajar mucho el desempleo."},
        {"desde": 15.0, "hasta": 30.0, "texto": "Y eso cambia todo en los pueblos del interior del país."}]
videos = [{"ruta": "v0.mp4", "nombre": "Ana Gómez", "cargo": "Economista FADA", "segmentos": segs, "dur": 31.0,
           "energia": None}]
plan = {"secuencia": [{"tipo": "clip", "video": 0, "desde": 0.3, "hasta": 9.2,
                       "dato": {"en": 1.0, "numero": 4, "unidad": "millones", "texto": "de empleos"}},
                      {"tipo": "bloque", "indice": 0}, {"tipo": "bloque", "indice": 0},
                      {"tipo": "clip", "video": 0, "desde": 9.5, "hasta": 29.0,
                       "dato": {"en": 10, "numero": 50, "unidad": "%", "texto": "menos desempleo"}},
                      {"tipo": "clip", "video": 3, "desde": 0, "hasta": 9}]}
sec = FV.verificar(plan, videos, f["bloques"], g["material"], log=lambda *a: None)
chequear("tramos en el borde de la frase, bloque sin repetir, video inexistente afuera",
         [x["tipo"] for x in sec] == ["clip", "bloque", "clip"] and sec[0]["desde"] == 0.0 and sec[0]["hasta"] >= 9.5)
chequear("la tarjeta con el número que dice pasa; la del número que no dijo, no",
         sec[0]["dato"]["numero"] == 4.0 and sec[0]["dato"]["unidad"] == "millones" and sec[2]["dato"] is None)
corto = FV.verificar({"secuencia": [{"tipo": "clip", "video": 0, "desde": 0, "hasta": 9.0, "dato": None}]}, videos,
                     f["bloques"], g["material"], log=lambda *a: None)
chequear("un tramo corto se estira con las frases completas que siguen, hasta el tope de un tramo",
         corto[0]["hasta"] == 30.15 and "pueblos" in corto[0]["dicho"] and "_v" not in corto[0])
from agro import fada_graficas as FG  # noqa: E402
from PIL import Image  # noqa: E402
graf = []
for i in range(4):
    ruta = tmp / f"g{i}.jpg"
    Image.new("RGB", (1080, 1350), (240, 240, 240)).save(ruta)
    graf.append({"id": f"g{i}", "ruta": str(ruta), "titulo": f"Gráfica {i}", "tema": "empleo", "numeros": ["36%"],
                 "partes": [{"etiqueta": "Bovina 519 mil", "caja": [100, 100, 300, 500]}], "densidad": 2,
                 "origen": "paquete de prensa"})
gv = dict(g, paquete="https://tinyurl.com/x", voceros=vs, texto_pdf_largo="")
plan1 = {"titulo": "Cuatro millones", "volanta": "EMPLEO · FADA", "cierre": "¿En tu pueblo se nota?",
         "caption": ["La agroindustria genera 4 millones de empleos.", "Un dato inventado: 77%."],
         "hashtags": ["#Empleo"],
         "secuencia": [plan["secuencia"][0],
                       {"tipo": "grafica", "id": "g1", "foco": "bovina 519 mil", "texto": "La carne lidera", "segundos": 6},
                       {"tipo": "explica", "titulo": "¿Qué es la cadena?", "texto": "Todo lo que va del campo a la góndola."},
                       {"tipo": "explica", "titulo": "Inventada", "texto": "El 88% de algo que no está."},
                       {"tipo": "clip", "desde": 9.5, "hasta": 29.0, "dato": None}]}
vid2 = [dict(videos[0]), dict(videos[0], nombre="Eva Ruiz", cargo="Economista FADA")]
rv = FV.reels_por_video(dict(f, bloques_todos=f["bloques"]), gv, vid2, graf, {"resumen": "x"}, log=lambda *a: None,
                        redactar=lambda s_, m: plan1)
chequear("un reel POR PERSONA, cada uno con su clave, su título y quién habla",
         len(rv) == 2 and rv[0]["clave"] != rv[1]["clave"] and rv[1]["voceros"] == [("Eva Ruiz", "Economista FADA")]
         and rv[0]["titulo"] == "Cuatro millones" and "🎙️ Habla: Ana Gómez" in F.caption(rv[0]))
cortes = [x["bloque"] for x in rv[0]["secuencia"] if x["tipo"] == "bloque"]
chequear("cortes: la gráfica con su parte enmarcada y la explicación; la que inventa una cifra no va",
         any(c.get("grafica") and c["foco"] == [100, 100, 300, 500] for c in cortes)
         and [c["titulo"] for c in cortes if c.get("explica")] == ["¿Qué es la cadena?"])
chequear("si un párrafo del posteo trae una cifra inventada, va el texto ya controlado del informe",
         rv[0]["caption"] == f["caption"])
_segs_l = FV.partir_largos([{"desde": 0.0, "hasta": 4.0, "texto": "uno dos"},
                            {"desde": 4.0, "hasta": 54.0, "texto": " ".join(f"p{i}" for i in range(70))}])
chequear("una «frase» de 50 s se parte en pedazos de ~8 s con todo su texto",
         len(_segs_l) == 8 and all(x["hasta"] - x["desde"] <= 9 for x in _segs_l)
         and " ".join(x["texto"] for x in _segs_l[1:]).split() == [f"p{i}" for i in range(70)])
chequear("una gráfica con texto inventado va sin el texto",
         FV.corte({"tipo": "grafica", "id": "g0", "texto": "El 91% de nada"}, [], graf, g["material"])["texto"] == "")
pg = {"reels": [{"titulo": "Por dónde viaja", "volanta": "LOGÍSTICA", "cierre": "¿Tren o camión?",
                 "caption": ["9 de cada 10 cargas viajan por ruta."], "hashtags": [],
                 "escenas": [{"tipo": "grafica", "id": f"g{i}", "texto": "", "segundos": 6} for i in range(4)]},
                {"titulo": "Pocas", "escenas": [{"tipo": "grafica", "id": "g0"}]}]}
rg = F.reels_de_graficas(dict(f, bloques_todos=f["bloques"]), gv, graf, {}, redactar=lambda s_, m: pg, log=lambda *a: None)
chequear("reel de gráficas: arranca con una cifra, sin pregunta, menos de 1 minuto; el de 1 gráfica no va",
         len(rg) == 1 and rg[0]["directo"] and rg[0]["bloques"][0].get("numero") is not None
         and V.duracion(rg[0]) <= F.DURACION_TEXTO_MAX and V._escenas(rg[0])[0][0] == "bloque")
pzs = F.armar_piezas(dict(f, bloques_todos=f["bloques"]), gv, tmp / "pz", log=lambda *a: None,
                     entender_fn=lambda x: {}, graficas_fn=lambda x, c: graf, videos_fn=lambda x, c: vid2,
                     por_video_fn=lambda *a, **k: rv, redactar=lambda s_, m: pg)
chequear("piezas intercaladas: persona, gráficas, persona (sin el de texto si hay gráficas)",
         [p["pieza"] for p in pzs] == ["video", "graficas", "video"])
im = Image.new("RGBA", (V.W, V.H), (0, 0, 0, 255))
V.escena_bloque(im, 2.0, {}, {"bloque": cortes[0] if cortes[0].get("grafica") else cortes[1], "dur": 6})
V.escena_bloque(im, 2.0, {}, {"bloque": {"explica": True, "titulo": "¿Qué es?", "texto": "Una prueba."}, "dur": 5})
chequear("la gráfica y la explicación se dibujan", True)
b0, b1 = f["bloques"][0], f["bloques"][1]
ent = dict(f, secuencia=[{"tipo": "clip", "video": "a.mp4", "desde": 0, "hasta": 7.0, "nombre": "Ana", "cargo": "x",
                          "dato": None},
                         {"tipo": "bloque", "bloque": b0},
                         {"tipo": "clip", "video": "b.mp4", "desde": 2, "hasta": 24.0, "nombre": "Eva", "cargo": "y",
                          "dato": {"en": 6.0, "numero": 9, "texto": "z"}},
                         {"tipo": "bloque", "bloque": b1}])
pe = V.plan_entrevista(ent)
tipos = [[e[0] for e in tr["ev"]] for tr in pe]
chequear("entrevista: arranca con la cifra y el zócalo, sin pregunta ni cuenta regresiva",
         tipos[0][:2] == ["titular", "zocalo"] and not any("opciones" in x for x in tipos))
chequear("el dato que no entra en un tramo corto pasa al siguiente, y el último cierra",
         "corte" not in tipos[0] and tipos[1].count("corte") == 2 and "cierre" in tipos[1])
solapa = lambda e1, e2: e1[1] < e2[2] and e2[1] < e1[2]  # noqa: E731
chequear("los cortes no pisan el zócalo, el cierre ni la tarjeta del número",
         all(not solapa(x, y) for tr in pe for x in tr["ev"] for y in tr["ev"]
             if x is not y and x[0] == "corte" and y[0] in ("zocalo", "cierre", "dato", "corte")))
chequear("la voz no se corta: los tramos van pegados y dura lo que hablan más la placa",
         pe[1]["t0"] == 7.0 and V.duracion(ent) == round(7.0 + 22.0 + V.PLACA_SEG, 1))
ent2 = dict(ent, secuencia=[dict(ent["secuencia"][2], nombre="Eva"), dict(ent["secuencia"][2], nombre="Eva")])
pe2 = V.plan_entrevista(ent2)
chequear("arranca con la cifra que dice quien abre; si sigue la misma persona, no repite el zócalo",
         pe2[0]["ev"][0][0] == "titular" and pe2[0]["ev"][0][3]["numero"] == 9
         and not any(e[0] == "dato" for e in pe2[0]["ev"]) and not any(e[0] == "zocalo" for e in pe2[1]["ev"]))
chequear("sin dato del informe, el número que dice va a pantalla completa mientras sigue hablando",
         any(e[0] == "corte" and e[3]["numero"] == 9 for e in pe2[1]["ev"]))
rep = FV.verificar({"secuencia": [{"tipo": "clip", "video": 0, "desde": 0, "hasta": 9.0,
                                   "dato": {"en": 1, "numero": 4, "unidad": "millones", "texto": "de empleos"}},
                                  {"tipo": "bloque", "indice": 0}]}, videos,
                   [{"volanta": "X", "numero": 4.1, "unidad": "millones", "texto": "y"}], g["material"] + " 4,1",
                   log=lambda *a: None)
pis = FV.verificar({"secuencia": [{"tipo": "clip", "video": 0, "desde": 0, "hasta": 9.5},
                                  {"tipo": "clip", "video": 0, "desde": 4.0, "hasta": 15.0}]}, videos, [], g["material"],
                   log=lambda *a: None)
chequear("dos tramos del mismo video nunca se pisan (no se repite lo que dijo)",
         len(pis) == 2 and pis[1]["desde"] >= pis[0]["hasta"])
chequear("un dato que repite el número que alguien dice no va", [x["tipo"] for x in rep] == ["clip"])
chequear("sin video para mirar, las placas van abajo (donde no hay cara)",
         V.zona_libre({"video": "no_existe.mp4", "desde": 0, "hasta": 5}) == V.ZONA_DEFECTO)
chequear("sin paquete, no hay videos", FV.preparar_videos(dict(g, paquete=""), tmp, log=lambda *a: None) == [])
chequear("silencio: corta en el punto más callado cerca", abs(FV.silencio_cercano(
    np.array([1.0] * 50 + [0.01] + [1.0] * 50), 0.95) - 1.0) < 0.03)

print(f"\n--- {total - len(fallas)}/{total} correctos ---")
sys.exit(1 if fallas else 0)
