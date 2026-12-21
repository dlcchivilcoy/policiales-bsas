# -*- coding: utf-8 -*-
"""Pruebas sin red (14/12/2026): los 11 reels de prueba del día de @diarioyradioagro (agro/prueba.py) y su aprendiz
(aprendiz/agro.py).

    python tools/test_agro_prueba.py
"""
import json
import math
import os
import random
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("VIDEO_CONTROL", "0")   # los videos de las pruebas son falsos
for v in ("AGRO_GRILLA_DIA", "AGRO_CORRIDAS", "AGRO_AGENDA", "AGRO_VIRALES", "AGRO_PRUEBA_TANDAS", "AGRO_PARTICIPA",
          "AGRO_REEL_DATOS", "AGRO_PRUEBA_CUANTOS", "AGRO_PRUEBA_HORAS", "APRENDIZ", "APRENDIZ_AGRO",
          "AGRO_VIRALES_PRUEBA", "AGRO_PRUEBA_FOTO", "AGRO_PRUEBA_SIN_TECNICAS"):
    os.environ.pop(v, None)

from agro import agenda as AG  # noqa: E402
from agro import pasada as PA  # noqa: E402
from agro import prueba as PR  # noqa: E402
from agro import virales as VI  # noqa: E402
from aprendiz import agro as AA  # noqa: E402
from aprendiz import modelo as M  # noqa: E402

bien = mal = 0
TZ = timezone(timedelta(hours=-3))
tmp = Path(tempfile.mkdtemp())


def chequear(nombre, cond):
    global bien, mal
    if cond:
        bien += 1
    else:
        mal += 1
        print("FALLA:", nombre)


# Memorias de prueba (nunca la real) y sin modelo.
PR.MEMORIA = tmp / "agro.json"
PA.MEMORIA = tmp / "mem_sim.json"
PA.MEMORIA_REAL = tmp / "agro.json"
AA.ARCHIVO_MODELO = tmp / "modelo_agro.json"
AA._cache.clear()

# ---- La agenda: 9 turnos de prueba (21/12/2026: Instagram no deja más de ~10 en 24 h), fuera del feed ----
ag = AG.agenda()
pruebas = [(h, m) for h, m, t in ag if t == "prueba"]
chequear("sin modelo: 9 reels de prueba por día, los primeros de los horarios de siempre",
         len(pruebas) == 9 and pruebas == PR._horas(PR.HORAS_DEFECTO)[:9])
os.environ["AGRO_PRUEBA_CUANTOS"] = "11"
chequear("AGRO_PRUEBA_CUANTOS=11 vuelve a los 11", len([1 for _, _, t in AG.agenda() if t == "prueba"]) == 11)
os.environ.pop("AGRO_PRUEBA_CUANTOS")
chequear("los de prueba no cuentan para el margen del feed", not AG.cuenta_para_el_margen("prueba")
         and "prueba" in AG.FUERA_DEL_FEED)
feed = [h * 60 + m for h, m, t in ag if AG.cuenta_para_el_margen(t)]
chequear("el feed no cambia (los mismos 15 posteos de la grilla)", len(feed) == 15)
lug = set(PR.lugares())
chequear("los horarios de siempre caen en lugares libres (lejos del feed y dentro de su corrida)",
         all(h in lug for h in pruebas))
ocup = PR._ocupados()
chequear("ningún lugar está a menos de 12 minutos de un posteo del feed",
         all(abs(h * 60 + m - o) >= PR.MARGEN_FEED_MIN for h, m in lug for o in ocup))
corr = {}
for h, m in pruebas:
    t = datetime(2026, 12, 15, h, m, tzinfo=TZ)
    inicio = max(datetime(2026, 12, 15, a, b, tzinfo=TZ) for a, b in AG.corridas() if (a, b) <= (h, m))
    corr[(h, m)] = inicio
    _, _, turnos = AG.corrida(inicio)
    if (t, "prueba") not in turnos:
        chequear(f"el de las {h:02d}:{m:02d} está en la corrida de las {inicio:%H:%M}", False)
chequear("cada uno se publica en una corrida que ya existe, a 80 min o menos de su arranque",
         all((datetime(2026, 12, 15, h, m, tzinfo=TZ) - corr[(h, m)]).total_seconds() <= 80 * 60 for h, m in pruebas))
os.environ["AGRO_PRUEBA_CUANTOS"] = "0"
chequear("AGRO_PRUEBA_CUANTOS=0 los apaga", not [t for _, _, t in AG.agenda() if t == "prueba"])
os.environ.pop("AGRO_PRUEBA_CUANTOS")
os.environ["AGRO_PRUEBA_HORAS"] = "08:50,21:00"
chequear("AGRO_PRUEBA_HORAS los fija a mano", PR.horas_del_dia(datetime(2026, 12, 15).date()) == [(8, 50), (21, 0)])
os.environ.pop("AGRO_PRUEBA_HORAS")

# ---- La lista del día queda fija en la memoria ----
dia = datetime(2026, 12, 15).date()
PR.horas_del_dia(dia, guardar=True)
mem = json.loads(PR.MEMORIA.read_text(encoding="utf-8"))
chequear("la primera corrida deja los horarios del día en la memoria", mem["prueba_horas"]["2026-12-15"]
         == [list(x) for x in PR._horas(PR.HORAS_DEFECTO)[:PR.cuantos()]])
mem["prueba_horas"]["2026-12-15"] = [[9, 0], [21, 10]]
PR.MEMORIA.write_text(json.dumps(mem), encoding="utf-8")
chequear("después, aunque cambie el modelo, valen los que quedaron fijos", PR.horas_del_dia(dia) == [(9, 0), (21, 10)])

# ---- El aprendiz de agro: de la memoria a renglones ----
mem_ej = {
    "elegidas": [{"id": "a", "cuando": "2026-12-01T07:00-03:00", "turno": "2026-12-01T07:00:00-03:00",
                  "titulo_original": "Cayó una banda de cuatreros en Bragado", "titular": "Cuatreros detenidos en Bragado",
                  "fuente": "Infobae", "url": "https://i/1", "formato": "reel",
                  "publicado": {"instagram": {"id": "111"}}},
                 {"id": "b", "cuando": "2026-12-01T10:00-03:00", "titular": "Sin publicar", "publicado": {}}],
    "historias": {"2026-12-01T10:50:00-03:00": {"bloque": "viral", "items": [{"titular": "Granizo en el trigo",
                                                                               "url": "https://t/2", "fuente": "TN"}],
                                                 "publicado": {"instagram": {"id": "222"}}},
                  "2026-12-01T11:40:00-03:00": {"bloque": "prueba", "items": [{"titular": "Robaron un tractor",
                                                                                "url": "https://c/3", "fuente": "Clarín",
                                                                                "con": "video"}],
                                                 "publicado": {"instagram_prueba": {"id": "333"}}},
                  "2026-12-01T11:00:00-03:00": {"bloque": "participa", "items": [{}], "publicado": {"x": 1}}},
}
filas = {f["redes"]["ig"]["id"]: f for f in AA.filas_de(mem_ej)}
chequear("renglones: la noticia publicada, el viral y el de prueba (no lo que no salió ni las historias)",
         set(filas) == {"111", "222", "333"})
chequear("rasgos: tema, lugar, hora, si fue de prueba y qué tipo de posteo",
         "policial" in filas["111"]["temas"] and filas["111"]["ambito"] == "zona" and filas["111"]["hora"] == 7
         and filas["333"]["prueba_ig"] and not filas["222"]["prueba_ig"] and filas["222"]["circuito"] == "viral"
         and "clima" in filas["222"]["temas"] and filas["333"]["circuito"] == "prueba")

# ---- Aprende: con datos donde los policiales rinden ×3 y las 19 rinden ×2 ----
rng = random.Random(3)
base = {"reels": {}, "seguidores": {}}
t0 = datetime(2026, 11, 1, 7, 0, tzinfo=TZ)
temas_txt = {"policial": "Robo de hacienda: detuvieron a cuatreros", "mercados": "El precio del novillo en el mercado",
             "clima": "Alerta por granizo y lluvia"}
for i in range(150):
    tema = ["policial", "mercados", "clima"][i % 3]
    hora = [7, 11, 19, 22][i % 4]
    t = (t0 + timedelta(days=i // 6)).replace(hour=hora)
    v = 200 * (3 if tema == "policial" else 1) * (2 if hora == 19 else 1) * math.exp(rng.gauss(0, 0.3))
    f = AA._fila(str(i), i % 2 == 0, t.isoformat(), "noticia", "Infobae", f"https://x/{i}", temas_txt[tema],
                 temas_txt[tema], "reel")
    f["redes"]["ig"]["m"] = {"views": round(v), "final": True, "formato": "reel"}
    base["reels"][f"ig:{i}"] = f
mod = AA.ajustar(base, datetime(2026, 12, 14, tzinfo=TZ))
tabla = {k: x for k, x, _, _ in M.tabla(mod, "tema")}
horas = {k: x for k, x, _, _ in M.tabla(mod, "hora")}
chequear("aprende que el policial rinde más que mercados", tabla["policial"] > 2 * tabla["mercados"])
chequear("aprende que las 19 rinden más que las 7", horas["19"] > 1.5 * horas["7"])
AA.guardar_modelo({"ig": mod})
AA._cache.clear()
b_pol, raz = AA.bonus({"titulo": "Detuvieron a cuatreros por robo de hacienda", "fuente": "Infobae"}, "2026-12-15")
b_mer, _ = AA.bonus({"titulo": "El precio del novillo en el mercado", "fuente": "Infobae"}, "2026-12-15")
chequear("con modelo: el policial del campo suma más puntos que el de mercados (y dice por qué)",
         b_pol > b_mer and raz and "aprendido" in raz[0])
hs = AA.horas_prueba(dia, PR.lugares(), 11, PR.SEPARACION_MIN)
chequear("con modelo: elige 11 horarios de los lugares libres, separados 35 min",
         len(hs) == 11 and all(h in lug for h in hs)
         and all((b[0] * 60 + b[1]) - (a[0] * 60 + a[1]) >= 35 for a, b in zip(hs, hs[1:])))
chequear("y prefiere las 19 (rinden el doble)", any(h == 19 for h, _ in hs))
chequear("el mismo día sortea lo mismo (la agenda no cambia entre corridas)",
         hs == AA.horas_prueba(dia, PR.lugares(), 11, PR.SEPARACION_MIN))
os.environ["APRENDIZ_AGRO"] = "0"
AA._cache.clear()
chequear("APRENDIZ_AGRO=0: sin bonus ni horarios aprendidos", AA.bonus({"titulo": "x"}, "d") == (0.0, [])
         and AA.horas_prueba(dia, PR.lugares(), 11, 35) is None)
os.environ.pop("APRENDIZ_AGRO")
AA._cache.clear()

# ---- Las candidatas: lo aprendido ordena dentro de cada nivel; el policial del campo sigue primero ----
ts = datetime(2026, 12, 15, 12, 0, tzinfo=TZ).timestamp()
notas = [{"url": "https://n/1", "titulo": "Récord de terneros en el remate de la Sociedad Rural", "fecha": ts - 60,
          "fuente": "Infobae"},
         {"url": "https://n/2", "titulo": "Alerta por granizo y lluvia: daños en lotes de trigo", "fecha": ts - 60,
          "fuente": "Infobae"},
         {"url": "https://n/3", "titulo": "Detuvieron a cuatreros por robo de hacienda en un campo", "fecha": ts - 60,
          "fuente": "Infobae"}]
ahora = datetime(2026, 12, 15, 12, 0, tzinfo=TZ)
cs = VI.candidatas(ahora, notas, {}, bonus=PR.bonus(ahora))
chequear("el policial del campo va primero", cs and cs[0]["url"] == "https://n/3")
cs0 = VI.candidatas(ahora, notas, {})
chequear("con lo aprendido, cambian los puntos (y queda anotado por qué)",
         [c["puntos"] for c in cs] != [c["puntos"] for c in cs0] and any(c.get("aprendido") for c in cs))

# ---- La pasada de prueba: publica como reel de PRUEBA y queda anotada ----
gen = lambda rep, cuerpo, otras, s: {"apta": True, "titular": "Cuatreros detenidos", "descripcion": "Texto.",  # noqa: E731
                                     "hashtags": ["#Campo"], "bajada": "b"}
arm = lambda g, img, sal, origen, credito, clip=None, tema="blanco": {"archivo": str(sal), "duracion": 30,  # noqa: E731
                                                                       "vista": ""}
subidos = []
h_prueba = datetime(2026, 12, 15, 11, 40, tzinfo=TZ)
PR.pasada(True, h_prueba, log=lambda m: None, carpeta=tmp / "p1", ahora=ahora, notas=notas,
          leer=lambda u: {"video": "https://v.mp4", "texto": "x"}, bajar=lambda u, d: Path(__file__), generar=gen,
          armar_reel=arm, juez=lambda c, m, log=None: c,
          publicador=lambda mp4, cap, por, marca: subidos.append(cap) or {"instagram_prueba": {"id": "9"}})
m2 = json.loads(PA.MEMORIA_REAL.read_text(encoding="utf-8"))
ent = m2["historias"].get(h_prueba.isoformat()) or {}
chequear("sale un reel de prueba y queda en la memoria como «prueba», con el policial del campo",
         subidos == ["Texto.\n\n#Campo"] and ent.get("bloque") == "prueba"
         and ent["items"][0]["url"] == "https://n/3" and ent["items"][0]["nivel"] == 0
         and PA.ya_publicado(m2, h_prueba, "prueba"))
chequear("el hecho queda como ya usado: no sale en la grilla de virales ni en otro de prueba",
         "https://n/3" in m2["virales"] and all(c["url"] != "https://n/3" for c in VI.candidatas(ahora, notas, m2)))
chequear("y el aprendiz lo toma como reel de prueba", any(f["prueba_ig"] and f["circuito"] == "prueba"
                                                          for f in AA.filas_de(m2)))
# El turno de la corrida llama a la pasada de prueba.
llamadas = []
_orig = PR.pasada
PR.pasada = lambda **kw: llamadas.append(kw) or tmp / "x.md"
PA._un_turno(True, "prueba", h_prueba, ahora, tmp / "t")
PR.pasada = _orig
chequear("la corrida publica el turno «prueba» con agro/prueba.py", llamadas and llamadas[0]["horario"] == h_prueba
         and llamadas[0]["publicar"] is True)

# ---- publicar_prueba: con prueba=True va como reel de prueba aunque los virales salgan comunes ----
from reels import instagram as IG  # noqa: E402
from reels import publicador as PB  # noqa: E402
from agro import publicar as PUB  # noqa: E402
import contextlib  # noqa: E402
vistos = []
_sv = (PB.subir_a_release, IG.contenedor_reel, PB._contenedor_listo, PB._publicar_contenedor, PUB.credenciales_agro)
PB.subir_a_release = lambda p, n: "https://u/" + n
IG.contenedor_reel = lambda url, cap, prueba=False, portada="": vistos.append(prueba) or {"video_url": url}
PB._contenedor_listo = lambda uid, tok, params: "c1"
PB._publicar_contenedor = lambda uid, tok, cid, cap: "m1"
PUB.credenciales_agro = contextlib.nullcontext
r1 = VI.publicar_prueba(Path(__file__), "t", "", "z", prueba=True)
r2 = VI.publicar_prueba(Path(__file__), "t", "", "z")
(PB.subir_a_release, IG.contenedor_reel, PB._contenedor_listo, PB._publicar_contenedor, PUB.credenciales_agro) = _sv
chequear("prueba=True: contenedor de prueba y queda como instagram_prueba; sin eso, el viral común como siempre",
         vistos == [True, False] and r1 == {"instagram_prueba": {"id": "m1"}} and r2 == {"instagram": {"id": "m1"}})

# ---- 16/12/2026: el mismo hecho, una sola vez en la cuenta ----
from agro import dedup as DD  # noqa: E402
from agro import repetidos as RP  # noqa: E402
_mem = {"elegidas": [{"id": "e1", "cuando": "2026-12-14T07:00:00-03:00", "titulo_original":
                      "Crónicas de campaña: la Bolsa subió la estimación de cosecha de trigo",
                      "titular": "Trigo: elevan la cosecha nacional a 25,8 millones de toneladas", "descripcion": "",
                      "url": "https://a/1"}],
        "historias": {"2026-12-14T15:20:00-03:00": {"bloque": "prueba", "publicado": {"instagram_prueba": {"id": "1"}},
                      "items": [{"url": "https://b/1", "titular": "Santiago del Estero: sequía y chicharrita achican los rodeos",
                                 "titulo_original": "Ganadería en Santiago: menos forraje y rodeos más reducidos"}]},
                      "2026-12-14T16:00:00-03:00": {"bloque": "viral", "publicado": {"omitido": "x"}, "items": []},
                      "2026-12-01T16:00:00-03:00": {"bloque": "viral", "publicado": {}, "items": [
                          {"url": "https://v/1", "titular": "Viejo"}]}}}
_cs = [{"url": "https://c/1", "titulo": "El trigo alcanzaría su segunda mayor cosecha", "resumen": "Serían 25,8 millones de toneladas"},
       {"url": "https://c/2", "titulo": "Sequía y chicharrita achican los rodeos en Santiago del Estero", "resumen": ""},
       {"url": "https://c/3", "titulo": "Un violento temporal derribó silos y dejó un trabajador rural herido", "resumen": ""}]
_q = RP.sin_repetir(_cs, _mem, ahora, usar_ia=False, log=lambda m: None)
chequear("el hecho que ya salió (en la grilla o en otra prueba) no se repite; lo nuevo queda",
         [c["url"] for c in _q] == ["https://c/3"])
chequear("las noticias de la grilla se comparan con lo que salió por virales y pruebas (3 días, sin lo omitido)",
         [p["url"] for p in RP.de_virales(_mem, ahora)] == ["https://b/1"])
chequear("el mismo dato junta; un año o un número de dos cifras, no",
         DD.cifras("25,8 millones en 2026 y 12 casos, 2.702 hectáreas") == {"25,8", "2.702"})
os.environ["AGRO_REPETIDOS"] = "0"
chequear("AGRO_REPETIDOS=0 lo apaga", len(RP.sin_repetir(_cs, _mem, ahora, usar_ia=False)) == 3)
os.environ.pop("AGRO_REPETIDOS")

# ---- 16/12/2026: primero los sucesos y la gente, los mercados al final ----
_n = lambda t, r="": VI.nivel_prueba({"titulo": t, "resumen": r, "categoria": "campo", "url": "https://z/1"})  # noqa: E731
chequear("0: policial del campo", _n("Detuvieron a cuatreros por robo de hacienda en un campo") == 0
         and _n("Por el avance del abigeato, el ruralismo entrerriano reclama fiscalías especializadas") == 0)
chequear("1: sucesos e historias de gente", all(_n(t) == 1 for t in (
    "Murieron 150 cerdos tras un incendio y las pérdidas son millonarias",
    "Encontraron a cuatro peones salteños confinados, sin agua ni comida, en quintas hortícolas",
    "Un violento temporal dañó cultivos, derribó silos y dejó un trabajador rural herido",
    "Sara Fernández, la mujer que aprendió todos los oficios del campo",
    "Un solo patrullero operativo para vigilar 475.000 hectáreas")))
chequear("3: mercados, siembra y actos", all(_n(t) == 3 for t in (
    "Maíz y soja en Córdoba: cambia el mapa de siembra 2026/27",
    "Los márgenes agrícolas de la soja siguen bajo presión",
    "El trigo argentino proyecta exportaciones por 18 millones de toneladas",
    "Ricardo Rey Silva asumió como nuevo presidente de la Asociación Agrícola Ganadera de La Pampa")))
chequear("lo que no es del campo sigue afuera", _n("River ganó el clásico") is None
         and VI.nivel_prueba({"titulo": "Murió un productor musical", "categoria": "sociedad"}) is None)
_t = VI.tandas([{"nivel": 3, "u": 1}, {"nivel": 1, "u": 2}, {"nivel": 0, "u": 3}, {"nivel": 2, "u": 4}])
chequear("se buscan por tandas: sucesos, lo demás, mercados", [[c["u"] for c in g] for g in _t] == [[2, 3], [4], [1]])
_ns = [{"url": "https://m/1", "titulo": "Maíz y soja en Córdoba: cambia el mapa de siembra", "fecha": ts - 60, "fuente": "X",
        "categoria": "campo", "imagen": "i"},
       {"url": "https://m/2", "titulo": "Murieron 150 cerdos tras un incendio en un campo", "fecha": ts - 60, "fuente": "X",
        "categoria": "campo", "imagen": "i"},
       {"url": "https://m/3", "titulo": "Abigeato: robaron 30 vacas de un campo", "fecha": ts - 60 * 3600, "fuente": "X",
        "categoria": "campo", "imagen": "i"}]
_o = [c["url"] for c in VI.candidatas(ahora, _ns, {}, sucesos=True, log=lambda *a: None)]
chequear("el orden de los de prueba; el abigeato entra hasta 72 h después", _o == ["https://m/3", "https://m/2", "https://m/1"])
chequear("la grilla de virales sigue con sus 36 h", "https://m/3" not in
         [c["url"] for c in VI.candidatas(ahora, _ns, {}, log=lambda *a: None)])
_sub2 = []

def _bajar_foto(u, d):
    from PIL import Image
    Image.effect_noise((1200, 900), 90).convert("RGB").save(d)
    return d

PA.MEMORIA_REAL.write_text("{}", encoding="utf-8")
PR.pasada(True, datetime(2026, 12, 15, 12, 30, tzinfo=TZ), log=lambda m: None, carpeta=tmp / "p9", ahora=ahora, notas=_ns[:2],
          leer=lambda u: {"video": "https://v.mp4" if u == "https://m/1" else "", "texto": "x", "imagen": "i"},
          bajar=lambda u, d: Path(__file__), bajar_foto=_bajar_foto, mirar=lambda r: False,
          generar=gen, armar_reel=arm, juez=lambda c, m, log=None: c,
          publicador=lambda mp4, cap, por, marca: _sub2.append(cap) or {"instagram_prueba": {"id": "9"}})
_e = list(json.loads(PA.MEMORIA_REAL.read_text(encoding="utf-8")).get("historias", {}).values())
chequear("un suceso con foto le gana a los mercados con video", _e and _e[-1]["items"]
         and _e[-1]["items"][0]["url"] == "https://m/2" and _e[-1]["items"][0]["con"] == "foto")

# ---- 21/12/2026: los temas técnicos sin gancho no van como reel de prueba ----
for t in ("Los drones agrícolas ganan terreno en la producción",
          "La hacienda vacuna registra menor faena y sube la retención de hembras",
          "ALZ-Agro inauguró su nueva sede en el Palacio Censi de Rosario",
          "Soja: Córdoba proyecta 3,9 millones de hectáreas para la campaña 2026/27",
          "La ganadería sostiene el optimismo CREA frente a la cautela económica"):
    chequear(f"técnica, afuera: «{t[:45]}»", VI.tecnica({"titulo": t}))
for t in ("Ruralistas de Entre Ríos reclaman fiscalías especializadas por el abigeato",
          "Fiebre aftosa: baja adhesión al nuevo esquema de vacunación privada",
          "Expoagro 2027 agotó sus stands y ya tiene lista de espera",
          "Trigo: tensiones bilaterales ponen en riesgo exportaciones por US$ 4 mil millones",
          "Guanacos en Santa Cruz: productor denunció a investigadoras del Conicet",
          "Miel en Chacabuco: otorgan fondos para cooperativa apícola"):
    chequear(f"con gancho o de la zona, queda: «{t[:45]}»", not VI.tecnica({"titulo": t}))
os.environ["AGRO_PRUEBA_SIN_TECNICAS"] = "0"
chequear("AGRO_PRUEBA_SIN_TECNICAS=0 las deja entrar", not PR.sin_tecnicas())
os.environ.pop("AGRO_PRUEBA_SIN_TECNICAS")
chequear("de fábrica, afuera", PR.sin_tecnicas())

print(f"\n{bien} bien, {mal} mal")
sys.exit(1 if mal else 0)
