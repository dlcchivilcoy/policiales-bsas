# -*- coding: utf-8 -*-
"""Las corridas propias de reels de prueba (nacionales/prueba.py), sin red.

    venv\\Scripts\\python.exe tools\\test_prueba_nacionales.py
"""
import os
os.environ["APRENDIZ"] = "0"   # 11/12/2026: acá se prueban las reglas; el aprendiz tiene sus pruebas (test_aprendiz)
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# 10/12/2026: estas pruebas son de la mecánica de antes (radio solo / carrusel / cupo de 11);
# lo nuevo (ciudades elegidas, policiales como reel de prueba) se prueba en test_ciudades_prueba.
os.environ["POL_IG_PRUEBA"] = "0"
os.environ["POL_PARTIDOS"] = "todos"
os.environ["NAC_PRUEBA_TARDE_CUANTOS"] = "3"
sys.stdout.reconfigure(encoding="utf-8")
os.environ.setdefault("VIDEO_CONTROL", "0")
# Los extra de la noche (10/12/2026) se prueban aparte, al final.
os.environ["NAC_PRUEBA_NOCHE_EXTRA"] = "0"

from nacionales import pasada as PA  # noqa: E402
from nacionales import prueba as PR  # noqa: E402

fallas, total = [], 0


def chequear(nombre, condicion):
    global total
    total += 1
    print(("OK " if condicion else "MAL") + " " + nombre)
    if not condicion:
        fallas.append(nombre)


TZ = PR.TZ_AR
DIA = datetime(2026, 11, 16, tzinfo=TZ).date()


def a(hhmm):
    return datetime.combine(DIA, datetime.strptime(hhmm, "%H:%M").time(), TZ)


hh = lambda ts: [t.strftime("%H:%M") for t in ts]  # noqa: E731
chequear("virales: arranca 17:35 → 18:00, 18:25, 18:50, 19:15 y 19:40",
         hh(PR.turnos("virales", a("17:35"), 5)) == ["18:00", "18:25", "18:50", "19:15", "19:40"])
chequear("policiales: arranca 19:45 → 20:00, 20:25, 20:50, 21:15 y 21:40",
         hh(PR.turnos("policiales", a("19:45"), 5)) == ["20:00", "20:25", "20:50", "21:15", "21:40"])
chequear("si arranca tarde (18:30), se corren los turnos con 10 min como mínimo y sin pasar las 19:55",
         hh(PR.turnos("virales", a("18:30"), 5)) == ["18:30", "18:40", "18:50", "19:15", "19:40"])
chequear("si ya salieron 3 hoy, quedan 2 turnos", len(PR.turnos("virales", a("17:35"), 2)) == 2)
chequear("pasada la franja, no hay turnos", PR.turnos("virales", a("20:05"), 5) == [])
# 17/11: 11 por día; los policiales completan lo que no encontraron los virales
_dia = DIA.isoformat()
_mem_v = lambda n: {"piezas": {f"v{i}": {"prueba": "virales", "dia": _dia, "ig_prueba": {"estado": "ok"}}  # noqa: E731
                               for i in range(n)}}
chequear("11 por día: con 5 virales, los policiales hacen 6", PR.cuantos_de("policiales", _mem_v(5), _dia) == 6)
chequear("si los virales encontraron 3, los policiales intentan 8",
         PR.cuantos_de("policiales", _mem_v(3), _dia) == 8)
chequear("25/11/2026: los virales quedan apagados (rendían 0,03)", PR.cuantos_de("virales", _mem_v(0), _dia) == 0)
os.environ["NAC_PRUEBA_VIRALES_CUANTOS"] = "3"
chequear("...NAC_PRUEBA_VIRALES_CUANTOS los vuelve", PR.cuantos_de("virales", _mem_v(0), _dia) == 3)
os.environ.pop("NAC_PRUEBA_VIRALES_CUANTOS")
# 25/11/2026: la corrida de la tarde
chequear("tarde: arranca 15:35 → 16:00, 16:25 y 16:50", hh(PR.turnos("tarde", a("15:35"), 3)) == ["16:00", "16:25", "16:50"])
chequear("tarde: 3 por día", PR.cuantos_de("tarde", {"piezas": {}}, _dia) == 3)
_mem_t = {"piezas": {f"t{i}": {"prueba": "policiales", "prueba_franja": "tarde", "dia": _dia,
                               "ig_prueba": {"estado": "ok"}} for i in range(3)}}
chequear("los de la tarde cuentan como tarde, no como los de las 20",
         PR.hechos_hoy(_mem_t, "tarde", _dia) == 3 and PR.hechos_hoy(_mem_t, "policiales", _dia) == 0)
chequear("con 3 a la tarde y sin virales, los de las 20 hacen 8 (11 por día)",
         PR.cuantos_de("policiales", _mem_t, _dia) == 8)

import time as _time  # noqa: E402
_ts = _time.time()
_p = lambda t: PR.puntaje_policial({"titulo": t, "resumen": "", "fecha": _ts}, 1, _ts)[0]  # noqa: E731
chequear("gancho: el hecho filmado por una cámara de seguridad suma",
         _p("Una cámara de seguridad registró el robo a un kiosco") > _p("Robaron un kiosco"))
chequear("gancho: una modalidad llamativa (falsos operarios) suma",
         _p("Detuvieron a falsos operarios que robaban cables") > _p("Detuvieron a operarios que robaban cables"))
chequear("el trámite judicial resta", _p("Inician los alegatos por el crimen") < _p("Investigan el crimen"))
import os as _os  # noqa: E402
_os.environ["NAC_PRUEBA_GANCHOS"] = "0"
chequear("NAC_PRUEBA_GANCHOS=0 los apaga", _p("Inician los alegatos por el crimen") == _p("Investigan el crimen"))
_os.environ.pop("NAC_PRUEBA_GANCHOS")
# 10/12/2026: lo que más seguidores trajo (narcos/droga, cayó una banda) y el medio que mejor rindió
chequear("narcos o droga suma", _p("Secuestraron 105 kilos de cocaína en Dock Sud") > _p("Secuestraron un auto en Dock Sud"))
chequear("cayó una banda suma", _p("Cayó la banda que robaba casas en Salta") > _p("Detuvieron a un hombre que robaba casas en Salta"))
_pm = lambda u: PR.puntaje_policial({"titulo": "Robaron un kiosco", "url": u, "fecha": _ts}, 1, _ts)  # noqa: E731
chequear("Clarín suma más que La Nación, TN e Infobae (lo que rindió)",
         _pm("https://www.clarin.com/policiales/x.html")[0] > _pm("https://www.lanacion.com.ar/seguridad/x/")[0]
         > _pm("https://tn.com.ar/policiales/x/")[0] > _pm("https://www.infobae.com/sociedad/policiales/x/")[0])
chequear("la razón del medio queda anotada", any("Clarín" in r for r in _pm("https://www.clarin.com/policiales/x.html")[1]))
_g = PR.candidatas_policiales(a("20:00"), notas=[
    {"titulo": "Cayó la banda de los príncipes del corte en Lomas", "url": "https://www.infobae.com/sociedad/policiales/a/",
     "fecha": _ts - 600, "fuente": "Infobae"},
    {"titulo": "Cayó la banda de los príncipes del corte en Lomas de Zamora", "url": "https://www.clarin.com/policiales/a.html",
     "fecha": _ts - 900, "fuente": "Clarín"}])[0]
chequear("a igual hecho, la nota se toma de Clarín antes que de Infobae", len(_g) == 1 and _g[0]["fuente"] == "Clarín")
_v, _ = PR.candidatas_virales(a("17:35"), notas=[])
chequear("sin internacionales de fábrica (lista vacía no rompe)", _v == [])
chequear("el sexto policial entra en la franja (22:05)",
         hh(PR.turnos("policiales", a("19:45"), 6, 6)) == ["20:00", "20:25", "20:50", "21:15", "21:40", "22:05"])
os.environ["NAC_PRUEBA_TOTAL"] = "0"
chequear("NAC_PRUEBA_TOTAL=0: 5 y 5 como antes", PR.cuantos_de("policiales", _mem_v(5), _dia) == 5)
os.environ.pop("NAC_PRUEBA_TOTAL")

# --- las candidatas de policiales -----------------------------------------------------------------------
ts = a("19:45").timestamp()


def nota(url, titulo, fuente, horas=1, cuerpo=""):
    return {"url": url, "titulo": titulo, "fuente": fuente, "medio": fuente, "categoria": "policiales",
            "resumen": "", "cuerpo": cuerpo or titulo, "fecha": ts - horas * 3600, "imagen": "x.jpg"}


notas = [
    nota("https://www.infobae.com/sociedad/policiales/a", "Detuvieron a un ladrón tras una persecución en Palermo", "Infobae"),
    nota("https://tn.com.ar/policiales/b", "Asaltaron una joyería en Junín y se llevaron todo", "TN"),
    nota("https://www.clarin.com/policiales/c", "Persecución y choque en La Matanza: dos detenidos", "Clarín"),
    nota("https://www.infobae.com/sociedad/policiales/d", "Un caso de hace tres días en Córdoba", "Infobae", horas=40),
]
cands, _ = PR.candidatas_policiales(a("19:45"), notas)
chequear("policiales: primero el de la zona (Junín), después el de la provincia (La Matanza)",
         [c["url"][-1] for c in cands][:2] == ["b", "c"])
chequear("policiales: lo de hace más de 18 horas queda afuera", all(not c["url"].endswith("/d") for c in cands))
chequear("las fuentes de policiales son TN, Infobae, Clarín, La Nación, A24 y Crónica",
         {f[1] for f in PR.FUENTES_POLICIALES} == {"TN", "Infobae", "Clarín", "La Nación", "A24", "Crónica"})
chequear("todas las fuentes de policiales se reconocen por su dirección",
         all(PR.PO.fuente_de({"url": f[3]}) == f[1] for f in PR.FUENTES_POLICIALES))
# 16/12/2026: A24 (sin video que se pueda bajar) suma cobertura; lo que cuenta solo A24 no entra.
_robo = "Asaltaron una despensa en Mar del Plata y el comerciante enfrentó a los ladrones"
_a24 = nota("https://www.a24.com/policiales/x-n1", _robo, "A24")
_cro = nota("https://www.cronica.com.ar/policiales/x", _robo, "Crónica", horas=2)
_tn = nota("https://tn.com.ar/policiales/x", _robo, "TN", horas=3)
chequear("solo A24: no entra", PR.candidatas_policiales(a("19:45"), [_a24])[0] == [])
_c = PR.candidatas_policiales(a("19:45"), [_a24, _cro])[0]
chequear("A24 y Crónica: un hecho, con la nota de Crónica (la que trae video)",
         len(_c) == 1 and _c[0]["url"] == _cro["url"] and _c[0]["cobertura"] == 2)
_c = PR.candidatas_policiales(a("19:45"), [_a24, _cro, _tn])[0]
chequear("con TN en el mismo hecho, la nota es la de TN y Crónica queda de respaldo del video",
         _c[0]["url"] == _tn["url"] and _cro["url"] in _c[0]["otras_urls"])

# --- la corrida, con el reloj, las páginas y la publicación de mentira ------------------------------------
reloj = [a("19:45")]
mem = {"piezas": {}, "descartadas": {}}
PA.cargar = lambda: mem
PA.guardar = lambda m: None
PA._lugar_ig = lambda: None
armadas = []


def armar_falso(c, carpeta, redactar=None, leer=None, solo_web=False):
    armadas.append(c["url"])
    return {"nota": dict(c), "url_original": c["url"], "formato": "reel", "video_original": "v.mp4",
            "video": {"archivo": "v.mp4", "portada": ""}, "foto": {},
            "guion": {"apta": True, "titular": c["titulo"], "volanta": "", "bajada": "", "seccion": "Policiales",
                      "viral": 6, "descripcion": "", "hashtags": []}}


PA.armar = armar_falso
PA.caption_instagram = lambda g: g["titular"]
publicados = []


def dormir(seg):
    reloj[0] += timedelta(seconds=seg)


def publicar_falso(pieza, caption):
    publicados.append((reloj[0].strftime("%H:%M"), pieza["url_original"]))
    return {"estado": "ok", "id": str(len(publicados)), "cuando": reloj[0].isoformat()}


TITULOS = ("Robaron un camión con mercadería en Avellaneda", "Cayó una banda narco que operaba en Rosario",
           "Incendio intencional en una fábrica de Pilar", "Estafa telefónica a jubilados en Mar del Plata",
           "Choque fatal sobre la ruta 2 cerca de Dolores", "Secuestraron armas en un allanamiento en Quilmes",
           "Motochorros asaltaron a un repartidor en Morón", "Detienen a un prófugo buscado por Interpol en Tigre")
muchas = [nota(f"https://tn.com.ar/policiales/n{i}", t, "TN") for i, t in enumerate(TITULOS)]
con_video = {n["url"] for n in muchas if not n["url"].endswith(("n1", "n4"))}


class Guardia:
    def __init__(self):
        self.tomada = False

    def tomar(self, *a):
        if self.tomada:
            return False
        self.tomada = True
        return True


os.environ["NAC_PRUEBA_TOTAL"] = "0"       # este bloque prueba la corrida con los 5 de fábrica
g = Guardia()
inf = PR.corrida("policiales", True, notas=muchas, leer_pagina=lambda u: {"video": "x" if u in con_video else ""},
                 ahora_fn=lambda: reloj[0], dormir=dormir, publicar_fn=publicar_falso, guardia=g)
chequear("salen 5 policiales, a las 20:00, 20:25, 20:50, 21:15 y 21:40",
         [h for h, _ in publicados] == ["20:00", "20:25", "20:50", "21:15", "21:40"])
chequear("las notas sin video no gastan la IA", not any(u.endswith(("n1", "n4")) for u in armadas))
chequear("quedan en la memoria como «prueba: policiales» y no se repiten",
         sum(1 for p in mem["piezas"].values() if p.get("prueba") == "policiales") == 5
         and len({u for _, u in publicados}) == 5)
reloj[0] = a("19:50")
publicados.clear()
inf2 = PR.corrida("policiales", True, notas=muchas, leer_pagina=lambda u: {"video": "x"},
                  ahora_fn=lambda: reloj[0], dormir=dormir, publicar_fn=publicar_falso, guardia=Guardia())
chequear("si ya salieron las 5 del día, la segunda corrida no hace nada", inf2["estado"] == "nada" and not publicados)
os.environ.pop("NAC_PRUEBA_TOTAL")
mem["piezas"].clear()
inf3 = PR.corrida("policiales", True, notas=muchas, leer_pagina=lambda u: {"video": "x"},
                  ahora_fn=lambda: reloj[0], dormir=dormir, publicar_fn=publicar_falso, guardia=g)
chequear("la guardia: la corrida de respaldo no publica si ya corrió la de cron-job.org", inf3["estado"] == "ya_corrio")

# 20/11/2026: el respaldo de GitHub llegó a las 00:46; no tiene que tomar la guardia del día ni esperar 19 h.
mem["piezas"].clear()
publicados.clear()
reloj[0] = a("00:46")
g_temprano, durmio = Guardia(), []
inf_t = PR.corrida("policiales", True, notas=muchas, leer_pagina=lambda u: {"video": "x"},
                   ahora_fn=lambda: reloj[0], dormir=lambda s: durmio.append(s), publicar_fn=publicar_falso,
                   guardia=g_temprano)
chequear("la corrida que llega a las 00:46 termina «temprano», sin esperar ni publicar",
         inf_t["estado"] == "temprano" and not durmio and not publicados)
chequear("…y deja libre la guardia del día para la de la noche", not g_temprano.tomada)
reloj[0] = a("19:45")
chequear("la de las 19:45 (15 min antes) sí corre",
         PR.corrida("policiales", True, notas=muchas, leer_pagina=lambda u: {"video": "x"},
                    ahora_fn=lambda: reloj[0], dormir=dormir, publicar_fn=publicar_falso,
                    guardia=g_temprano)["estado"] not in ("temprano", "ya_corrio") and g_temprano.tomada)

# Sin video en ninguna: no sale nada y lo avisa.
mem["piezas"].clear()
publicados.clear()
reloj[0] = a("15:35")
inf4 = PR.corrida("tarde", True, notas=[], leer_pagina=lambda u: {},
                  ahora_fn=lambda: reloj[0], dormir=dormir, publicar_fn=publicar_falso, guardia=Guardia())
chequear("sin candidatas: no publica y queda «sin_piezas»", inf4["estado"] == "sin_piezas" and not publicados)

# Un tope de Instagram corta la corrida.
import reels.publicador as PUB  # noqa: E402
PUB._es_tope_de_prueba = lambda e: "tope" in str(e)
mem["piezas"].clear()
publicados.clear()
reloj[0] = a("19:45")
llamadas = []
inf5 = PR.corrida("policiales", True, notas=muchas, leer_pagina=lambda u: {"video": "x"},
                  ahora_fn=lambda: reloj[0], dormir=dormir,
                  publicar_fn=lambda p, c: llamadas.append(1) or {"estado": "fallo", "error": "tope"},
                  guardia=Guardia())
chequear("si Instagram dice que llegó al tope de reels de prueba, la corrida para", len(llamadas) == 1)

# 25/11/2026: la corrida de la tarde publica policiales a las 16:00, 16:25 y 16:50, y los de las 20 completan 8.
mem["piezas"].clear()
publicados.clear()
reloj[0] = a("15:35")
_inf_t = PR.corrida("tarde", True, notas=[dict(n, fecha=a("15:30").timestamp()) for n in muchas],
                    leer_pagina=lambda u: {"video": "x"}, ahora_fn=lambda: reloj[0], dormir=dormir,
                    publicar_fn=publicar_falso, guardia=Guardia())
chequear("tarde: salen 3 policiales a las 16:00, 16:25 y 16:50",
         [h for h, _ in publicados] == ["16:00", "16:25", "16:50"] and _inf_t["modo"] == "prueba_tarde")
chequear("tarde: en la memoria quedan como policiales de la tarde (el informe de métricas los suma a policiales)",
         all(p.get("prueba") == "policiales" and p.get("prueba_franja") == "tarde" for p in mem["piezas"].values()))
reloj[0] = a("19:45")
publicados.clear()
PR.corrida("policiales", True, notas=[dict(n, fecha=a("19:40").timestamp()) for n in muchas],
           leer_pagina=lambda u: {"video": "x"}, ahora_fn=lambda: reloj[0], dormir=dormir,
           publicar_fn=publicar_falso, guardia=Guardia())
chequear("a las 20 no repite lo de la tarde y completa hasta 11 en el día",
         len(publicados) == 5 and not {u for _, u in publicados} & {u for u, p in mem["piezas"].items()
                                                                     if p.get("prueba_franja") == "tarde"})
print("\n" + PR.resumen(inf)[:400])

# ---- 17/11: el reel de prueba también sale en Facebook ----
import tempfile as _tf  # noqa: E402
from pathlib import Path  # noqa: E402
_mp4 = Path(_tf.mkdtemp()) / "r.mp4"
_mp4.write_bytes(b"x" * 10)
_pz = {"video": {"archivo": str(_mp4), "duracion": 30}, "formato": "carrusel", "guion": {"titular": "T"}}
_vistos = []
r_fb = PR.publicar_facebook(_pz, "Texto IG", lugar=lambda: (5, 25),
                            publicar_fn=lambda p, m, u: _vistos.append((p["descripcion_tiktok"], p["formato"], m)) or {"id": "9"})
chequear("Facebook: sale como reel con el texto de Instagram", r_fb.get("estado") == "ok" and r_fb.get("id") == "9"
         and _vistos == [("Texto IG", "reel", _mp4)])
r_cupo = PR.publicar_facebook(_pz, "x", lugar=lambda: (25, 25), publicar_fn=lambda *a: _vistos.append(1))
chequear("Facebook: con la página en el tope de 24 h no publica", r_cupo["estado"] == "cupo" and len(_vistos) == 1)
r_err = PR.publicar_facebook(_pz, "x", lugar=lambda: None, publicar_fn=lambda *a: 1 / 0)
chequear("Facebook: si falla queda anotado y no rompe", r_err["estado"] == "fallo")
# 16/12/2026: con la portada del reel, en Facebook sale la FOTO con el texto de Instagram (y no usa el tope de reels)
from PIL import Image as _Im  # noqa: E402
_Im.new("RGB", (1080, 1920), (9, 9, 9)).save(_mp4.with_name("r_portada.jpg"))
_ft = []
r_ft = PR.publicar_facebook(_pz, "Texto IG", lugar=lambda: (25, 25), publicar_fn=lambda *a: _ft.append("reel"),
                            foto_fn=lambda p, m, u: _ft.append(p["descripcion_tiktok"]) or {"id": "7"})
chequear("Facebook: con portada sale como foto con el texto, aun con los reels en el tope",
         r_ft.get("estado") == "ok" and r_ft.get("id") == "7" and _ft == ["Texto IG"])
os.environ["NAC_PRUEBA_FB_FOTO"] = "0"
_ft.clear()
PR.publicar_facebook(_pz, "x", lugar=lambda: (5, 25), publicar_fn=lambda *a: _ft.append("reel") or {"id": "1"},
                     foto_fn=lambda *a: _ft.append("foto"))
chequear("NAC_PRUEBA_FB_FOTO=0 vuelve al reel", _ft == ["reel"])
os.environ.pop("NAC_PRUEBA_FB_FOTO")
os.environ["NAC_PRUEBA_FB"] = "0"
chequear("NAC_PRUEBA_FB=0 lo apaga", not PR.prueba_a_facebook())
os.environ.pop("NAC_PRUEBA_FB")
chequear("viene prendido", PR.prueba_a_facebook())

# --- 10/12/2026: Shorts a la noche, Facebook de noche y los extra de la noche ------------------------------
_ahora = a("16:00")
chequear("Short de la tarde: programado a las 21:00, el siguiente 21:20",
         PR.hora_short(_ahora, 0).strftime("%H:%M") == "21:00" and PR.hora_short(_ahora, 1).strftime("%H:%M") == "21:20")
chequear("Short de noche (ya pasaron las 21): sale en el momento", PR.hora_short(a("21:30"), 0) is None)
chequear("el 8.º Short del día sale 23:20", PR.hora_short(a("20:00"), 7).strftime("%H:%M") == "23:20")
_pz_seo = {"guion": {"titular": "Grabaron a un ladrón que se trepaba a robar cables en Quilmes", "volanta": "Quilmes",
                     "bajada": "Las cámaras lo registraron cuatro noches seguidas.", "descripcion": "Lo atraparon los vecinos.",
                     "hashtags": ["#Robo"], "seccion": "Policiales"}}
_m = PR.meta_short(_pz_seo, _ahora.replace(hour=21))
chequear("SEO: el título es el titular", _m["snippet"]["title"].startswith("Grabaron a un ladrón"))
chequear("SEO: la descripción arranca con la bajada e invita a suscribirse",
         _m["snippet"]["description"].startswith("Las cámaras") and "Suscribite" in _m["snippet"]["description"])
chequear("SEO: hashtags pocos, con #Shorts y el lugar",
         "#Shorts" in _m["snippet"]["description"] and "#Quilmes" in _m["snippet"]["description"]
         and _m["snippet"]["description"].count("#") <= 8)
chequear("SEO: etiquetas con el lugar y policiales", "Quilmes" in _m["snippet"]["tags"] and "policiales" in _m["snippet"]["tags"])
chequear("programado: privado con publishAt en UTC (21 h de acá = 00 UTC)",
         _m["status"]["privacyStatus"] == "private" and _m["status"]["publishAt"].endswith("T00:00:00.000Z"))
chequear("sin hora: público", PR.meta_short(_pz_seo)["status"]["privacyStatus"] == "public")
_pz_seo["guion"]["volanta"] = "Robo insólito"
chequear("una volanta que no es lugar no va de etiqueta", "#RoboInsolito" not in PR.meta_short(_pz_seo)["snippet"]["description"])
chequear("Facebook de noche prendido aunque NAC_PRUEBA_FB=0", (os.environ.__setitem__("NAC_PRUEBA_FB", "0") or True)
         and PR.prueba_a_facebook("policiales") and not PR.prueba_a_facebook("tarde"))
os.environ["NAC_PRUEBA_FB_NOCHE"] = "0"
chequear("NAC_PRUEBA_FB_NOCHE=0 apaga el de la noche", not PR.prueba_a_facebook("policiales"))
os.environ.pop("NAC_PRUEBA_FB_NOCHE"); os.environ.pop("NAC_PRUEBA_FB")
_ord = PR.orden_noche([{"fuentes": ["Clarín"], "puntos": 90, "impacto_razones": []},
                       {"fuentes": ["Infobae"], "puntos": 50, "impacto_razones": ["el hecho filmado"]},
                       {"fuentes": ["TN", "Clarín"], "puntos": 10, "impacto_razones": []}])
chequear("extra de la noche: TN primero, después el hecho filmado", [x["puntos"] for x in _ord] == [10, 50, 90])
_largo = PR.publicar_short({"video": {"duracion": 400, "archivo": "x.mp4"}, "guion": _pz_seo["guion"]}, _ahora, 0)
chequear("Short: un video largo no va (omitida)", _largo["estado"] == "omitida")
_subido = []
_r = PR.publicar_short({"video": {"duracion": 30, "archivo": "x.mp4"}, "guion": _pz_seo["guion"]}, _ahora, 2,
                       subir=lambda p, m, meta: _subido.append(meta) or {"id": "yt1"})
chequear("Short: se sube con su meta y queda anotado a qué hora sale",
         _r["estado"] == "ok" and _r["id"] == "yt1" and _r["sale"] == "21:40" and _subido[0]["status"]["publishAt"])

os.environ["NAC_PRUEBA_NOCHE_EXTRA"] = "3"
os.environ["NAC_PRUEBA_TOTAL"] = "0"      # 5 de Instagram y los 3 extra con lo que queda
mem["piezas"].clear()
reloj[0] = a("19:50")
publicados.clear()
_noche = []
otras = [nota(f"https://tn.com.ar/policiales/x{i}", t + " (otra)", "TN") for i, t in enumerate(TITULOS)]
inf3 = PR.corrida("policiales", True, notas=otras, leer_pagina=lambda u: {"video": "x"}, ahora_fn=lambda: reloj[0],
                  dormir=dormir, publicar_fn=publicar_falso, guardia=Guardia(),
                  noche_fn=lambda p, cap: _noche.append(reloj[0].strftime("%H:%M")) or
                  {"youtube": {"estado": "ok", "id": "y"}, "facebook": {"estado": "ok", "id": "f"}})
chequear("extra de la noche: 3 más después de los de Instagram, cada 15 min", _noche == ["21:55", "22:10", "22:25"])
chequear("extra de la noche: quedan como franja «noche», sin Instagram",
         sum(1 for p in mem["piezas"].values() if p.get("prueba_franja") == "noche" and not p.get("ig_prueba")) == 3)
chequear("los extra no cuentan como reels de prueba de Instagram", PR.hechos_hoy(mem, "policiales", _dia) == 5)
_noche.clear()
inf4 = PR.corrida("policiales", True, notas=otras, leer_pagina=lambda u: {"video": "x"}, ahora_fn=lambda: reloj[0],
                  dormir=dormir, publicar_fn=publicar_falso, guardia=Guardia(), noche_fn=lambda p, cap: _noche.append(1) or {})
chequear("extra de la noche: no se repiten en otra corrida del mismo día", not _noche)

# 14/12/2026: Instagram llega hasta las 22:45; los extra que no entran antes de las 22:58 salen solo como Short.
os.environ["NAC_PRUEBA_NOCHE_EXTRA"] = "5"
mem["piezas"].clear()
reloj[0] = a("22:20")
_noche.clear()
_solo_short, _ps_orig = [], PR.publicar_short
PR.publicar_short = lambda p, ahora, orden: _solo_short.append(reloj[0].strftime("%H:%M")) or {"estado": "ok", "id": "ys"}
try:
    PR.corrida("policiales", True, notas=[nota(f"https://tn.com.ar/policiales/z{i}", t + " (tarde)", "TN")
                                          for i, t in enumerate(TITULOS)],
               leer_pagina=lambda u: {"video": "x"}, ahora_fn=lambda: reloj[0], dormir=dormir,
               publicar_fn=publicar_falso, guardia=Guardia(),
               noche_fn=lambda p, cap: _noche.append(reloj[0].strftime("%H:%M")) or
               {"youtube": {"estado": "ok", "id": "y"}, "facebook": {"estado": "ok", "id": "f"}})
finally:
    PR.publicar_short = _ps_orig
chequear("extra de la noche: hasta las 22:58 con Facebook", _noche == ["22:20", "22:35", "22:50"])
chequear("extra de la noche: los que no entran salen solo como Short, sin esperar", len(_solo_short) == 2)
chequear("extra solo Short: sin Facebook en el registro",
         sum(1 for p in mem["piezas"].values() if p.get("prueba_franja") == "noche"
             and p.get("youtube") and not p.get("facebook")) == 2)
os.environ["NAC_PRUEBA_NOCHE_EXTRA"] = "0"
os.environ.pop("NAC_PRUEBA_TOTAL")

print(f"\n--- {total - len(fallas)}/{total} correctos ---")
sys.exit(1 if fallas else 0)
