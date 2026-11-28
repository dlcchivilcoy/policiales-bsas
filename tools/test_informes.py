# -*- coding: utf-8 -*-
"""El monitoreo de informes (informes/), sin red: conectores, registro sin duplicados, inventario, selección y cola.

    python tools/test_informes.py
"""
import os
import sys
import tempfile
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.stdout.reconfigure(encoding="utf-8")

from informes import conectores as C  # noqa: E402
from informes import fuentes as FU  # noqa: E402
from informes import monitor as M  # noqa: E402

fallas, total = [], 0


def chequear(nombre, condicion):
    global total
    total += 1
    print(("OK  " if condicion else "MAL ") + nombre)
    if not condicion:
        fallas.append(nombre)


chequear("URL canónica: sin #, sin utm, sin barra final",
         C.canonica("https://x.org/a/b/?utm_source=fb#top") == "https://x.org/a/b")
RSS = ("<rss><channel><item><title><![CDATA[Semáforo de economías regionales]]></title>"
       "<link>https://www.coninagro.org.ar/semaforo-de-economias-regionales-x/</link>"
       "<pubDate>Tue, 24 Nov 2026 10:00:00 +0000</pubDate></item>"
       "<item><title>Jóvenes</title><link>https://www.coninagro.org.ar/jovenes/</link></item></channel></rss>")
lst = C.listar(FU.por_id("coninagro"), get=lambda u: RSS)
chequear("RSS: con el filtro de la fuente, la fecha y el título", lst == [
    {"url": "https://www.coninagro.org.ar/semaforo-de-economias-regionales-x", "titulo": "Semáforo de economías regionales",
     "fecha": "2026-11-24"}])
HTML = ('<a href="/documentos/informes/811-precios-de-alimentos-en-la-provincia">Precios de alimentos en la provincia'
        '</a><a href="/documentos/informes/811-precios-de-alimentos-en-la-provincia">x</a><a href="/otra">y</a>')
lh = C.listar(FU.por_id("cepa"), get=lambda u: HTML)
chequear("HTML: el patrón de la fuente, sin repetidos y con el texto del enlace",
         len(lh) == 1 and lh[0]["url"] == "https://centrocepa.com.ar/documentos/informes/811-precios-de-alimentos-en-la-provincia"
         and lh[0]["titulo"] == "Precios de alimentos en la provincia")
try:
    C.listar(FU.por_id("ciara"))
    chequear("CIARA pendiente: lanza", False)
except RuntimeError as e:
    chequear("CIARA pendiente: lanza con el motivo", "JavaScript" in str(e))
chequear("fecha en el texto: «24 de noviembre de 2026» y «24/11/2026»",
         C.fecha_en("Publicado el 24 de noviembre de 2026") == "2026-11-24" and C.fecha_en("x 24/11/2026") == "2026-11-24")

f_ = FU.por_id("came")
p1, t1, _ = M.puntaje({"titulo": "La brecha de precios entre productor y consumidor", "texto_pdf": "x" * 2000,
                       "fecha": "2026-11-27"}, f_, hoy=date(2026, 11, 28))
p2, t2, _ = M.puntaje({"titulo": "Webinar de liquidación de sueldos", "fecha": "2026-08-01"}, f_, hoy=date(2026, 11, 28))
chequear("selección: alimentos y bolsillo nuevos arriba; lo viejo y sin material, abajo", p1 > p2 and "alimentos" in t1)
p3, _, m3 = M.puntaje({"titulo": "La brecha de precios entre productor y consumidor", "texto_pdf": "x" * 2000,
                       "fecha": "2026-11-27"}, f_, recientes=[{"temas": ["alimentos"]}, {"temas": ["alimentos"]}],
                      hoy=date(2026, 11, 28))
chequear("variedad: el mismo tema que los últimos reels baja", p3 < p1 and "repetido" in m3)

# --- la corrida: inventario la primera vez, después solo lo nuevo, sin duplicados -----------------------------
tmp = Path(tempfile.mkdtemp())
reg, cola = tmp / "reg.json", tmp / "cola.json"
hoy_items = {"came": [{"url": "https://www.redcame.org.ar/novedades/1/la-brecha-de-precios", "titulo": "Brecha de precios", "fecha": ""}]}


def listar_fn(f):
    if f["id"] == "ciara":
        raise RuntimeError("pendiente: JavaScript")
    return list(hoy_items.get(f["id"], []))


def leer_fn(it):
    return dict(it, pagina="", texto_pdf="Los precios de los alimentos subieron. " * 60, pdf="", hash="h_" + it["url"][-12:],
                fecha="2026-11-27", material="m")


armados = []
kw = dict(log=lambda *a: None, listar_fn=listar_fn, leer_fn=leer_fn, ruta_reg=reg, ruta_cola=cola,
          armar_fn=lambda it, f, c, log=print: armados.append(it["url"]) or {"clave": "k", "titulo": it["titulo"],
                                                                             "carpeta": str(c), "duracion": 40.0})
inf = M.corrida(ahora=datetime(2026, 11, 28, 9, 0, tzinfo=M.TZ_AR), **kw)
chequear("primera corrida: INVENTARIO (nada como «nuevo»), propone temas y a la cola solo lo de la última semana",
         inf["primera"] and not inf["nuevos"] and armados == ["https://www.redcame.org.ar/novedades/1/la-brecha-de-precios"]
         and inf["propuestas"] and "ERROR" in inf["fuentes"]["ciara"])
hoy_items["came"].append({"url": "https://www.redcame.org.ar/novedades/2/ventas-minoristas-pymes", "titulo": "Ventas minoristas pymes", "fecha": ""})
hoy_items["idesa"] = [{"url": "https://idesa.org/reproduce", "titulo": "Lo mismo en otro sitio", "fecha": ""}]
_leer_orig = leer_fn


def leer_fn2(it):
    d = _leer_orig(it)
    if "reproduce" in it["url"]:
        d["hash"] = "h_" + "/2/ventas-minoristas-pymes"[-12:]          # el mismo estudio, en otro sitio
    return d


kw["leer_fn"] = leer_fn2
inf2 = M.corrida(ahora=datetime(2026, 11, 29, 9, 0, tzinfo=M.TZ_AR), **kw)
chequear("después: solo lo NUEVO va a la cola (lo del inventario no se repite)",
         len(armados) == 2 and armados[1].endswith("ventas-minoristas-pymes") and inf2["estado"] == "ok")
r = M._cargar(reg, {})
chequear("el mismo estudio reproducido en otro sitio queda agrupado como duplicado",
         any(v.get("estado") == "duplicado" for v in r["informes"].values()))
inf3 = M.corrida(ahora=datetime(2026, 11, 30, 9, 0, tzinfo=M.TZ_AR), **kw)
chequear("sin nada nuevo: «sin novedades relevantes»", inf3["estado"] == "sin novedades relevantes" and len(armados) == 2)
chequear("la cola guarda la pieza con su institución y enlace",
         M._cargar(cola, {})["piezas"][1]["url"].endswith("ventas-minoristas-pymes"))

# --- publicación: 1 por día en @diarioyradioagro a las 20:05 (28/11/2026) -------------------------------------
chequear("todas las fuentes van a @diarioyradioagro", all(f["cuenta"] == "agro" for f in FU.FUENTES))
import json as _json  # noqa: E402

carp = tmp / "pieza"
carp.mkdir()
(carp / "ficha.json").write_text(_json.dumps({"clave": "inf_x", "titulo": "T", "caption": ["c"], "fuentes": [{"url": "u"}],
                                              "institucion": "IDESA", "voceros": [], "cierre": "¿?", "hashtags": [],
                                              "anio_txt": "IDESA · T"}), encoding="utf-8")
(carp / "reel.mp4").write_bytes(b"x")
cola2 = tmp / "cola2.json"
M._guardar(cola2, {"piezas": [
    {"id": "a", "titulo": "Vieja", "estado": "lista", "creada": "2026-11-10T09:00", "carpeta": str(carp),
     "archivo": str(carp / "reel.mp4"), "portada": "p.jpg", "duracion": 40, "fuente": "idesa", "url": "u1"},
    {"id": "b", "titulo": "Nueva", "estado": "lista", "creada": "2026-11-28T19:40", "carpeta": str(carp),
     "archivo": str(carp / "reel.mp4"), "portada": "p.jpg", "duracion": 40, "fuente": "idesa", "url": "u2",
     "institucion": "IDESA"}]})
pubs, esperas = [], []
pkw = dict(log=lambda *a: None, ruta_cola=cola2, dormir=esperas.append,
           publicador=lambda pz, log=print: pubs.append(pz) or {"instagram": {"id": "1"}, "facebook": {"id": "2"}})
chequear("a las 15 no publica", M.publicar_del_dia(datetime(2026, 11, 28, 15, 0, tzinfo=M.TZ_AR), **pkw)["estado"]
         == "fuera_de_hora" and not pubs)
r1 = M.publicar_del_dia(datetime(2026, 11, 28, 19, 50, tzinfo=M.TZ_AR), **pkw)
chequear("a las 19:50 espera hasta las 20:05 y publica la más nueva de la cola, sin colab",
         r1["estado"] == "ok" and r1["titulo"] == "Nueva" and esperas and abs(esperas[0] - 900) < 1
         and pubs[0]["colab_diario"] is False and pubs[0]["rep"]["fuente"] == "IDESA")
chequear("el respaldo del mismo día no repite",
         M.publicar_del_dia(datetime(2026, 11, 28, 20, 20, tzinfo=M.TZ_AR), **pkw)["estado"] == "ya_salio_hoy"
         and len(pubs) == 1)
chequear("lo de hace más de una semana no sale (cola vacía)",
         M.publicar_del_dia(datetime(2026, 11, 29, 20, 5, tzinfo=M.TZ_AR), **pkw)["estado"] == "cola_vacia")

# --- entregables -----------------------------------------------------------------------------------------------
lineas = M.textos_en_pantalla({"bloques": [{"volanta": "PRECIOS", "numero": 3.79, "dec": 2, "unidad": "veces",
                                            "texto": "multiplica el precio del productor"}],
                               "cierre": "¿Cuánto pagás el kilo?", "placa": "diario", "pregunta": "¿Cuántas veces?",
                               "opciones": ["2", "3,79", "5"], "correcta": 1, "respuesta": {"texto": "veces"}},
                              [("gancho", 0, 3), ("opciones", 3, 5), ("revelacion", 8, 4), ("bloque", 12, 4),
                               ("cierre", 16, 4), ("placa", 20, 2)])
chequear("guion/SRT: un texto por escena, con la cifra y el cierre", len(lineas) == 6 and "3,79" in lineas[3][2]
         and "comentarios" in lineas[4][2])
chequear("SRT con tiempos", M._srt([(0, 2.5, "hola")]).startswith("1\n00:00:00,000 --> 00:00:02,500\nhola"))

print(f"\n--- {total - len(fallas)}/{total} correctos ---")
sys.exit(1 if fallas else 0)
