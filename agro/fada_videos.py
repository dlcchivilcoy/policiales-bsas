# -*- coding: utf-8 -*-
"""Los VIDEOS de los paquetes de prensa de FADA: UN REEL POR PERSONA (26/11/2026 y 28/11/2026, pedidos del editor).

«distinto es si armás un reel con el contenido audiovisual de personas hablando: ahí podés sacar las partes más
importantes de cada video… agregá info intercalando mientras hablan, poné nombres y cargos».
28/11/2026: «cuando seleccionás el último informe, primero tenés que leerlo para entender bien de qué trata y poder
contextualizar los videos, intercalando animaciones explicativas; también hay archivos de gráficas que podés usar si
tienen relación con los videos, lo mismo si hay gráficos en los PDF. Si te fijás bien, podrías haber armado 3 reels
distintos, ya que tienen información distinta: es muy complicado y pierde el sentido si agrupás esos 3 videos en 1».

Algunos informes traen «Descargá gacetilla, informe, gráficas y videos: <link>»: una carpeta pública de Google Drive
con los videos verticales de sus economistas («Nicolle Pisani Claro, Economista Jefa FADA - Oct26.mp4») y, en la
página, la lista «🎬 Videos 🔹 Lic. Nicolle Pisani Claro - Economista Jefa FADA 🔹 …». Con eso:

1. Se listan los videos de la carpeta (la vista embebida de Drive, sin cuenta), se bajan y Gemini transcribe cada uno
   con los segundos de cada frase (reels/declaracion.py).
2. Por CADA video, una llamada arma SU reel con lo que ya se sabe del informe (agro/fada.py `entender`: de qué trata y
   los conceptos que hay que explicar), los datos verificados y las gráficas de FADA (agro/fada_graficas.py): los
   tramos más fuertes de esa persona y, entre tramos, CORTES a pantalla completa mientras la voz sigue: la gráfica que
   muestra lo que dice (con la parte enmarcada), una placa que explica un concepto o un dato del informe.
3. Cada número de la tarjeta, de la placa y del texto del posteo tiene que estar en lo que dice o en el informe.

Si algo falla (no hay carpeta, no baja, no transcribe), salen igual los reels de gráficas o el de texto.
"""
from __future__ import annotations

import html
import re
import subprocess
from pathlib import Path

import numpy as np

DURACION_MAX = 150.0          # el reel con videos: hasta 2 min 30 s (el editor: «podés extenderlo»)
CLIPS_MAX = 65.0              # segundos de gente hablando, en total (el reel dura eso más la placa)
TRAMO_MIN, TRAMO_MAX = 6.0, 24.0
TRAMO_ESTIRADO = 32.0        # hasta dónde se estira un tramo con frases completas (las frases de FADA duran ~10 s)
OBJETIVO_HABLADO = 48.0       # si la IA elige menos, los tramos se estiran con las frases que siguen
CLIPS_MAX_UNO = 55.0          # el reel de UNA persona (28/11/2026): hasta 55 s de voz
OBJETIVO_UNO = 38.0           # … y se estira hasta ~38 s (o el 75 % del video, si es corto)
CORTES_MAX = 4
VIDEO_MAX_MB = 400
TITULOS = r"^(?:Lic|Mgter|Mg|Mag|Dr|Dra|Ing|Cdor|Cra|Cr|Prof)\.?\s+(?:Agr\.?\s+)?"


# ─────────────────────────────────────────────────────────────────────────────────────────────
# El paquete de prensa
# ─────────────────────────────────────────────────────────────────────────────────────────────
def link_paquete(crudo: str) -> str:
    """El link de «Descargá … videos: …» (un acortador o la carpeta de Drive), o ""."""
    for m in re.finditer(r"descarg", crudo, re.I):
        tramo = crudo[m.start(): m.start() + 700]
        v = re.search(r"video", tramo, re.I)
        if not v:
            continue
        resto = tramo[v.start():]
        u = re.search(r'href="(https?://[^"]+)"|(https?://[\w./?=&%#:~+-]+)', resto)
        if u:
            url = html.unescape(u.group(1) or u.group(2)).rstrip(".,;)")
            if re.search(r"tinyurl\.com|bit\.ly|drive\.google\.com/(?:drive/)?folders|goo\.gl|cutt\.ly", url):
                return url
    return ""


def voceros(plano: str) -> list:
    """[(nombre, cargo)] de la lista «🎬 Videos 🔹 Lic. Nombre Apellido - Cargo 🔹 …» de la página."""
    # «Videos» también está en el menú del sitio: va el que tiene la lista con 🔹 enseguida.
    i = next((m.start() for m in re.finditer(r"Videos", plano) if "🔹" in plano[m.start(): m.start() + 30]), -1)
    if i < 0:
        return []
    tramo = plano[i: i + 900].split("Paquete de este informe")[0]
    salida = []
    for parte in tramo.split("🔹")[1:]:
        if " - " not in parte and " – " not in parte:
            continue
        nombre, cargo = re.split(r"\s+[-–]\s+", parte.strip(), maxsplit=1)
        nombre = re.sub(TITULOS, "", nombre.strip()).strip()
        cargo = re.split(r"📎|🎬|Descarg", cargo)[0].strip()[:48]
        if 2 <= len(nombre.split()) <= 5:
            salida.append((nombre, cargo))
    return salida


def _plano(t: str) -> str:
    from finde import datos as DA
    return DA.plano(t)


def quien(archivo: str, lista: list) -> tuple:
    """(nombre, cargo) de quien habla en el video: de la lista de la página (por el apellido) o del nombre del archivo
    («Nicolle Pisani Claro, Economista Jefa FADA - Oct26.mp4»). ("", "") si no se sabe: ese video no va."""
    arch = _plano(archivo)
    for nombre, cargo in lista:
        apellidos = [p for p in _plano(nombre).split()[1:] if len(p) > 2]
        if apellidos and all(p in arch for p in apellidos):
            return nombre, cargo
    base = Path(archivo).stem
    if "," in base:
        nombre, resto = base.split(",", 1)
        cargo = re.split(r"\s+[-–]\s+", resto.strip())[0].replace("Econimista", "Economista").strip()
        nombre = re.sub(TITULOS, "", nombre.strip()).strip()
        if 2 <= len(nombre.split()) <= 5:
            return nombre, cargo[:48]
    return "", ""


def carpeta_de(url: str, final_url=None) -> str:
    """El id de la carpeta de Drive (sigue el acortador)."""
    m = re.search(r"/folders/([\w-]+)", url)
    if m:
        return m.group(1)
    destino = (final_url or _final_url)(url)
    m = re.search(r"/folders/([\w-]+)", destino or "")
    return m.group(1) if m else ""


def _final_url(url: str) -> str:
    import httpx
    with httpx.stream("GET", url, follow_redirects=True, timeout=60) as r:
        return str(r.url)


def _get(url: str) -> str:
    import httpx
    r = httpx.get(url, follow_redirects=True, timeout=60)
    r.raise_for_status()
    return r.text


def listar_carpeta(id_: str, get=None) -> list:
    """[{"id", "nombre", "carpeta": bool}] de una carpeta pública de Drive (la vista embebida, sin cuenta)."""
    crudo = (get or _get)(f"https://drive.google.com/embeddedfolderview?id={id_}")
    hrefs = re.findall(r'<a href="(https://drive\.google\.com/(?:drive/folders/|file/d/)[\w-]+)[^"]*"', crudo)
    nombres = [html.unescape(n).strip() for n in re.findall(r'flip-entry-title">(.*?)</div>', crudo, re.S)]
    salida = []
    for h, n in zip(hrefs, nombres):
        salida.append({"id": h.rsplit("/", 1)[-1], "nombre": n, "carpeta": "/folders/" in h})
    return salida


def videos_del_paquete(url: str, get=None, final_url=None) -> list:
    """Los videos (mp4/mov) de la carpeta y de sus subcarpetas «Videos…»."""
    raiz = carpeta_de(url, final_url)
    if not raiz:
        return []
    salida, pendientes = [], [(raiz, 0)]
    while pendientes:
        id_, nivel = pendientes.pop(0)
        for e in listar_carpeta(id_, get):
            if e["carpeta"]:
                if nivel < 2 and re.search(r"video|audiovisual", e["nombre"], re.I):
                    pendientes.append((e["id"], nivel + 1))
            elif re.search(r"\.(mp4|mov|m4v)$", e["nombre"], re.I):
                salida.append(e)
    return salida


def bajar(id_: str, destino: Path) -> Path:
    import httpx
    url = f"https://drive.usercontent.google.com/download?id={id_}&export=download&confirm=t"
    destino.parent.mkdir(parents=True, exist_ok=True)
    with httpx.stream("GET", url, follow_redirects=True, timeout=600) as r:
        r.raise_for_status()
        tipo = r.headers.get("content-type", "")
        if not (tipo.startswith("video/") or "octet-stream" in tipo):
            raise RuntimeError(f"Drive no devolvió un video ({tipo})")
        largo = int(r.headers.get("content-length") or 0)
        if largo > VIDEO_MAX_MB * 1024 * 1024:
            raise RuntimeError(f"video de {largo // 2**20} MB (tope {VIDEO_MAX_MB})")
        with open(destino, "wb") as f:
            for c in r.iter_bytes():
                f.write(c)
    return destino


def duracion_video(ruta: Path) -> float:
    from agro import reel_zona as RZ
    r = subprocess.run([RZ._ffmpeg(), "-i", str(ruta)], capture_output=True, text=True, errors="replace")
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0.0


# ─────────────────────────────────────────────────────────────────────────────────────────────
# Los tramos
# ─────────────────────────────────────────────────────────────────────────────────────────────
SISTEMA = """Sos editor de video de @diarioyradioagro. Armás UN reel con UN SOLO video que la Fundación FADA grabó con
una persona de su equipo sobre un informe. Te paso lo que ya sabemos del informe (de qué trata y los conceptos que hay
que explicar), los DATOS del informe ya verificados (numerados), las GRÁFICAS de FADA (con su id, lo que muestran y sus
partes) y la TRANSCRIPCIÓN del video (con los segundos de cada frase).

La voz de esta persona se escucha SIEMPRE: los tramos van uno detrás del otro. Encima, a pantalla completa y un ratito
(mientras la voz sigue), van CORTES que CONTEXTUALIZAN lo que dice: la gráfica de FADA que lo muestra, una placa que
explica un concepto o un dato del informe que lo completa.

REGLAS:
- El PRIMER tramo es el gancho: lo más fuerte y directo (una cifra o una frase que sorprenda). Nada de saludos ni
  presentaciones («hola, soy…», «hoy les traemos…»): directo al grano. Si el video ARRANCA con una pregunta o una
  frase que engancha («El agro no genera empleo. Mirá tu changuito…»), ese arranque es el gancho.
- De 2 a 5 tramos ("clip") de ESTE video, sin pisarse, cada uno de 6 a 22 segundos, que arranque en el COMIENZO de una
  frase y termine en el FINAL de una frase (usá esos segundos tal cual; la idea completa, nunca cortada a la mitad).
  En total ENTRE 30 Y 50 segundos de voz: lo que aporta, sin lo que repite.
- Entre tramos (nunca antes del primero), de 2 a 4 CORTES en total:
  · "grafica": SOLO si esa gráfica muestra justo lo que dice en el tramo de antes (no la pongas porque sí). "foco": la
    etiqueta EXACTA de la parte para señalar (de su lista de partes) o "" si va entera. "texto": qué mirar, máximo 70
    caracteres, con cifras solo del informe. "segundos": de 5 a 7, según lo cargada que esté.
  · "explica": cuando dice algo que no todos entienden (retenciones, cadena agroindustrial, eslabón, un índice…):
    "titulo" máximo 40 caracteres («¿Qué son las retenciones?»), "texto" máximo 150 caracteres, claro y sin opinión,
    SOLO con lo que dice el informe.
  · "bloque": un dato del informe (por su número) que COMPLETE lo que dice, sin repetir la misma cifra.
  Si alguna gráfica tiene que ver con lo que dice esta persona, al menos una "grafica"; si usa un concepto técnico, una
  "explica". Lo que es estimación o propuesta de FADA va atribuido («según FADA»).
- "dato" de un tramo: SOLO si en ese tramo dice un número; va la cifra TAL CUAL la dice (o como está en el informe),
  "en" = el segundo del video en que la dice, y "texto" = qué es, máximo 60 caracteres. Si no dice ningún número,
  "dato": null. "unidad" corta (máximo 12 caracteres: "%", "millones", "mil", "de cada 2", "puestos"); "texto"
  COMPLETA la frase sin repetir la cifra ni la unidad, con tildes: {"numero": 519000, "unidad": "puestos", "texto":
  "de trabajo genera la carne vacuna"}; {"numero": 1, "unidad": "de cada 2", "texto": "desempleados tendría trabajo
  sin retenciones"}.
- "titulo": para la portada, máximo 30 caracteres, sobre lo que dice ESTA persona (no el informe entero).
- "cierre": una pregunta para los comentarios sobre lo que dice, máximo 70 caracteres.
- "caption": 3 párrafos cortos (lo que dice esta persona, el dato que lo respalda, lo que propone o advierte FADA), con
  cifras SOLO del informe o de lo que dice. "hashtags": cinco.
- Español rioplatense, claro y periodístico. Sin emojis.

Devolvé SOLO este JSON:
{"titulo": "", "volanta": "TEMA EN MAYÚSCULAS · FADA", "secuencia": [
  {"tipo": "clip", "desde": 3.2, "hasta": 17.8,
   "dato": {"en": 6.0, "numero": 4, "dec": 0, "unidad": "millones", "texto": "de empleos genera la agroindustria"}},
  {"tipo": "grafica", "id": "g2", "foco": "Bovina 519 mil", "texto": "La carne vacuna encabeza el empleo", "segundos": 6},
  {"tipo": "clip", "desde": 18.0, "hasta": 30.4, "dato": null},
  {"tipo": "explica", "titulo": "¿Qué son las retenciones?", "texto": "…"},
  {"tipo": "clip", "desde": 31.0, "hasta": 44.0, "dato": null},
  {"tipo": "bloque", "indice": 2},
  {"tipo": "clip", "desde": 45.0, "hasta": 52.0, "dato": null}],
 "cierre": "", "caption": ["", "", ""], "hashtags": ["#Agro", "#FADA"]}"""


def _material(video: dict, bloques: list, titulo: str, entendido: dict = None, graficas: list = None,
              usadas=()) -> str:
    from agro import fada_graficas as FG
    e = entendido or {}
    partes = [f"INFORME: {titulo}", ""]
    if e.get("resumen"):
        partes += ["DE QUÉ TRATA (ya leído):", e["resumen"], ""]
    if e.get("conceptos"):
        partes += ["CONCEPTOS PARA EXPLICAR:"] + [f"- {c['termino']}: {c['explicacion']}" for c in e["conceptos"]] + [""]
    partes.append("DATOS VERIFICADOS:")
    for i, b in enumerate(bloques):
        if b.get("filas"):
            partes.append(f"[{i}] {b.get('volanta')}: {b.get('titulo')} — "
                          + "; ".join(f"{et} {v}" for et, v in b["filas"]))
        else:
            partes.append(f"[{i}] {b.get('volanta')}: {b.get('numero')}{b.get('unidad') or ''} {b.get('texto')}")
    if graficas:
        partes += ["", "GRÁFICAS DE FADA:", FG.para_la_ia(graficas, usadas)]
    partes += ["", f"VIDEO — {video['nombre']} ({video['cargo']}), dura {video['dur']:.1f} s:"]
    partes += [f"  [{s['desde']:.1f}-{s['hasta']:.1f}] {s['texto']}" for s in video["segmentos"]]
    return "\n".join(partes)


def corte(x: dict, bloques: list, graficas: list, fuente: str, log=print):
    """Un corte de la secuencia de la IA («bloque», «grafica» o «explica») ya controlado, como el bloque que dibuja
    finde/video.py; o None si no pasa."""
    from agro import fada as F
    from agro import fada_graficas as FG
    tipo = x.get("tipo")
    if tipo == "bloque":
        try:
            i = int(x.get("indice"))
        except (TypeError, ValueError):
            return None
        return bloques[i] if 0 <= i < len(bloques) else None
    if tipo == "grafica":
        gr = next((g for g in graficas or [] if g["id"] == str(x.get("id"))), None)
        if not gr:
            return None
        texto = str(x.get("texto") or "").strip()[:80]
        if texto and (F.numeros_ausentes([texto], fuente) or F._sentido_dado_vuelta([texto], fuente)):
            log(f"   texto de la gráfica afuera (cifra que no está en el informe): {texto}")
            texto = ""
        try:
            seg = float(x.get("segundos") or 0)
        except (TypeError, ValueError):
            seg = 0.0
        return {"grafica": gr["ruta"], "id": gr["id"], "volanta": "LA GRÁFICA DE FADA", "texto": texto,
                "foco": FG.foco_de(gr, str(x.get("foco") or "")), "segundos": seg, "titulo_grafica": gr["titulo"],
                "densidad": gr.get("densidad", 2)}
    if tipo == "explica":
        titulo, texto = str(x.get("titulo") or "").strip()[:48], str(x.get("texto") or "").strip()[:170]
        if not titulo or not texto:
            return None
        if F.numeros_ausentes([titulo, texto], fuente) or F._sentido_dado_vuelta([titulo, texto], fuente):
            log(f"   explicación afuera (cifra que no está en el informe): {titulo}")
            return None
        return {"explica": True, "volanta": "PARA ENTENDER", "titulo": titulo, "texto": texto}
    return None


def _borde(segs: list, t: float, campo: str) -> float:
    """El comienzo (o final) de frase más cercano a t."""
    return min((s[campo] for s in segs), key=lambda x: abs(x - t)) if segs else t


def silencio_cercano(energia: np.ndarray, t: float, ventana: float = 0.5, paso: float = 0.02) -> float:
    """El punto más silencioso dentro de ±ventana de t (para no cortar a mitad de una palabra)."""
    if energia is None or not energia.size:
        return t
    i0, i1 = max(0, int((t - ventana) / paso)), min(energia.size, int((t + ventana) / paso) + 1)
    if i1 <= i0:
        return t
    return (i0 + int(np.argmin(energia[i0:i1]))) * paso


def energia(ruta: Path, paso: float = 0.02) -> np.ndarray:
    """La energía del sonido cada `paso` segundos (mono 16 kHz)."""
    from agro import reel_zona as RZ
    r = subprocess.run([RZ._ffmpeg(), "-v", "error", "-i", str(ruta), "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le",
                        "-"], capture_output=True)
    a = np.frombuffer(r.stdout, dtype="<i2").astype(np.float32) / 32768
    n = int(16000 * paso)
    if a.size < n:
        return np.zeros(0)
    a = a[: a.size // n * n].reshape(-1, n)
    return np.sqrt((a ** 2).mean(axis=1))


def verificar(plan: dict, videos: list, bloques: list, fuente: str, log=print, graficas=None,
              clips_max: float = CLIPS_MAX, objetivo: float = OBJETIVO_HABLADO) -> list:
    """La secuencia que se puede armar: tramos dentro del video, en el borde de una frase y del silencio, con la
    tarjeta solo si el número está en lo que dice o en el informe; cortes (dato, gráfica, explicación) controlados y
    sin repetir."""
    from agro import fada as F
    salida, usados, hablado = [], set(), 0.0
    for x in (plan or {}).get("secuencia") or []:
        if x.get("tipo") in ("bloque", "grafica", "explica"):
            clave = (x.get("tipo"), str(x.get("indice") if x.get("tipo") == "bloque" else x.get("id") or x.get("titulo")))
            if clave in usados or sum(1 for s in salida if s["tipo"] == "bloque") >= CORTES_MAX:
                continue
            b = corte(x, bloques, graficas or [], fuente, log)
            if b is not None:
                usados.add(clave)
                salida.append({"tipo": "bloque", "bloque": b})
            continue
        if x.get("tipo") != "clip":
            continue
        try:
            v = videos[int(x.get("video") or 0)]
            desde, hasta = float(x["desde"]), float(x["hasta"])
        except (TypeError, ValueError, KeyError, IndexError):
            continue
        segs = v["segmentos"]
        desde = silencio_cercano(v.get("energia"), _borde(segs, desde, "desde"))
        hasta = silencio_cercano(v.get("energia"), _borde(segs, hasta, "hasta") + 0.15)
        desde, hasta = max(0.0, desde), min(v["dur"] - 0.05, hasta)
        # Nunca dos tramos que se pisen del mismo video (26/11/2026: un pedazo de lo que dijo se escuchaba dos veces):
        # arranca en la primera frase después del otro tramo, o no va.
        for o in [s for s in salida if s["tipo"] == "clip" and s["video"] == v["ruta"]]:
            if desde < o["hasta"] and o["desde"] < hasta:
                sig = next((s["desde"] for s in segs if s["desde"] >= o["hasta"] - 0.2), None)
                if desde < o["desde"] or sig is None:
                    hasta = desde                    # queda corto y se descarta abajo
                else:
                    desde = max(sig, o["hasta"])
        for s in segs:                               # corto: se completa con la frase que sigue antes de descartarlo
            if hasta - desde >= TRAMO_MIN:
                break
            if s["hasta"] > hasta + 0.5 and s["hasta"] - desde <= TRAMO_MAX:
                hasta = min(v["dur"] - 0.05, silencio_cercano(v.get("energia"), s["hasta"] + 0.15))
        if not (TRAMO_MIN <= hasta - desde <= TRAMO_MAX + 3) or hablado + hasta - desde > clips_max:
            log(f"   tramo afuera ({v['nombre']} {desde:.1f}-{hasta:.1f} s)")
            continue
        dicho = " ".join(s["texto"] for s in segs if s["hasta"] > desde and s["desde"] < hasta)
        dicho = re.sub(r"(\d),(\d{3})\b", r"\1.\2", dicho)   # la transcripción escribe «519,000» por «519.000»
        dato = x.get("dato") if isinstance(x.get("dato"), dict) else None
        if dato:
            textos = [dato.get("texto") or ""]
            try:                                     # «850 mil» es el «850.000» que dice; y lo dice EN ESTE tramo
                n = float(dato.get("numero"))
                esta = any(abs(c - m) < 1e-6 for c in (n, n * 1000, n * 1e6, n / 1000, n / 1e6)
                           for m in F.numeros(dicho)) or not F.numeros_ausentes([F._con_unidad(n, dato.get("unidad"))], dicho)
            except (TypeError, ValueError):
                esta = False
            if not esta or (F.numeros_ausentes(textos, dicho + " " + fuente)
                            or F._sentido_dado_vuelta(textos + [f"{n:g}"], dicho + " " + fuente)):
                log(f"   tarjeta afuera ({v['nombre']}): {dato.get('numero')} {dato.get('texto')}")
                dato = None
            else:
                try:
                    en = float(dato.get("en") or desde) - desde
                    num_ = F.escala_coherente(float(dato["numero"]), dato.get("unidad"))
                    dato = {"en": max(0.0, en), "numero": num_, "dec": F._decimales(num_, dato.get("dec")),
                            "unidad": F._unidad(dato.get("unidad")), "texto": str(dato.get("texto") or "")[:70]}
                except (TypeError, ValueError):
                    dato = None
        hablado += hasta - desde
        salida.append({"tipo": "clip", "video": v["ruta"], "desde": round(desde, 2), "hasta": round(hasta, 2),
                       "nombre": v["nombre"], "cargo": v["cargo"], "dato": dato, "dicho": dicho, "_v": v})
    while salida and salida[-1]["tipo"] == "bloque" and len(salida) > 1 and salida[-2]["tipo"] == "bloque":
        salida.pop()
    # Un dato del informe que repite el número que alguien DICE (23% en la placa y en la tarjeta) no va.
    dichos = [float(x["dato"]["numero"]) for x in salida if x["tipo"] == "clip" and x.get("dato")]
    def _repite(b):  # noqa: E306
        try:
            n = float(b.get("numero"))
        except (TypeError, ValueError):
            return False
        return any(abs(c - m) <= 0.1 * max(abs(c), abs(m)) for m in dichos for c in (n, n * 1000, n / 1000))
    salida = [x for x in salida if x["tipo"] == "clip" or not _repite(x["bloque"])]
    _estirar(salida, objetivo)
    for x in salida:
        x.pop("_v", None)
    return salida


def _estirar(salida: list, objetivo: float = OBJETIVO_HABLADO) -> None:
    """La IA elige dónde arranca lo fuerte pero corta corto (26/11/2026: 33 s de gente hablando en un reel de 69):
    cada tramo se alarga con las frases COMPLETAS que siguen, sin pisar otro tramo del mismo video y hasta TRAMO_MAX,
    mientras no se llegue a `objetivo` segundos de gente hablando."""
    clips = [x for x in salida if x["tipo"] == "clip"]
    hablado = sum(x["hasta"] - x["desde"] for x in clips)
    cambio = True
    while hablado < objetivo and cambio:
        cambio = False
        for x in clips:
            v = x["_v"]
            otros = [o["desde"] for o in clips if o is not x and o["_v"] is v and o["desde"] >= x["hasta"] - 0.5]
            techo = min(otros + [v["dur"] - 0.05])
            sig = next((s for s in v["segmentos"] if s["hasta"] > x["hasta"] + 0.5), None)
            if not sig or sig["hasta"] > techo or sig["hasta"] - x["desde"] > TRAMO_ESTIRADO or hablado >= objetivo:
                continue
            nuevo = min(techo, silencio_cercano(v.get("energia"), sig["hasta"] + 0.15))
            if nuevo <= x["hasta"]:
                continue
            hablado += nuevo - x["hasta"]
            x["hasta"] = round(nuevo, 2)
            x["dicho"] = re.sub(r"(\d),(\d{3})\b", r"\1.\2", " ".join(
                s["texto"] for s in v["segmentos"] if s["hasta"] > x["desde"] and s["desde"] < x["hasta"]))
            cambio = True


def preparar_videos(g: dict, carpeta: Path, log=print, bajar_fn=None, transcribir_fn=None, listar_fn=None,
                    energia_fn=None) -> list:
    """Los videos del paquete, bajados y transcriptos: [{ruta, nombre, cargo, segmentos, dur, energia}]."""
    if not g.get("paquete"):
        return []
    try:
        lista = (listar_fn or videos_del_paquete)(g["paquete"])
    except Exception as e:                           # noqa: BLE001
        log(f"   videos: no pude listar el paquete ({type(e).__name__}: {str(e)[:120]})")
        return []
    videos = []
    for e in lista[:4]:
        nombre, cargo = quien(e["nombre"], g.get("voceros") or [])
        if not nombre:
            log(f"   video sin nombre de quien habla, no va: {e['nombre']}")
            continue
        try:
            ruta = (bajar_fn or bajar)(e["id"], Path(carpeta) / "videos" / f"v{len(videos)}.mp4")
            if transcribir_fn is None:
                from agro import reel_zona as RZ
                from reels import declaracion as DE
                segs = DE.transcribir(ruta, RZ._ffmpeg())
            else:
                segs = transcribir_fn(ruta)
        except Exception as ex:                      # noqa: BLE001
            log(f"   video de {nombre}: {type(ex).__name__}: {str(ex)[:120]}")
            continue
        if not segs:
            continue
        dur = duracion_video(ruta) if transcribir_fn is None else max(s["hasta"] for s in segs) + 1
        en = (energia_fn or energia)(ruta)
        segs = partir_largos(segs, en)
        videos.append({"ruta": str(ruta), "nombre": nombre, "cargo": cargo, "segmentos": segs, "dur": dur,
                       "energia": en})
        log(f"   video de {nombre} ({cargo}): {dur:.0f} s, {len(segs)} frases")
    return videos


FRASE_MAX = 14.0             # una «frase» de la transcripción más larga que esto se parte en los silencios


def partir_largos(segs: list, energia_=None, largo: float = FRASE_MAX) -> list:
    """28/11/2026: Gemini devolvió una «frase» de 50 s (55,7-105,7) y el tramo no podía crecer ni cortarse ahí.
    Las frases largas se parten en los puntos más callados cada ~8 s; el texto se reparte por palabras."""
    import math
    salida = []
    for s in segs:
        dur = s["hasta"] - s["desde"]
        if dur <= largo:
            salida.append(s)
            continue
        n = math.ceil(dur / 8.0)
        cortes = [s["desde"]] + [silencio_cercano(energia_, s["desde"] + k * dur / n, ventana=1.5)
                                 for k in range(1, n)] + [s["hasta"]]
        cortes = sorted(set(round(c, 2) for c in cortes))
        palabras = s["texto"].split()
        for a, b in zip(cortes, cortes[1:]):
            i0 = round(len(palabras) * (a - s["desde"]) / dur)
            i1 = round(len(palabras) * (b - s["desde"]) / dur)
            if b - a > 0.5:
                salida.append({"desde": a, "hasta": b, "texto": " ".join(palabras[i0:i1])})
    return salida


def _apellido(nombre: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", _plano(nombre).split()[-1]) if nombre.strip() else "x"


def reels_por_video(f: dict, g: dict, videos: list, graficas: list = None, entendido: dict = None, log=print,
                    redactar=None) -> list:
    """UN reel por persona (28/11/2026: «podrías haber armado 3 reels distintos, ya que tienen información distinta»):
    la lista de fichas (cada una con su secuencia, título, cierre y texto del posteo). Las gráficas ya usadas en un
    reel se le marcan al siguiente para no repetirlas."""
    from agro import fada as F
    from finde import video as V
    if redactar is None:
        from reels import ia as IA
        redactar = lambda s, m: IA.redactar(s, m, max_tokens=4000)[0]  # noqa: E731
    bloques = f.get("bloques_todos") or f["bloques"]
    salida, usadas = [], set()
    for v in videos:
        plan = None
        for intento in range(2):                     # 28/11/2026: un JSON cortado tiraba un video entero
            try:
                plan = redactar(SISTEMA, _material(v, bloques, g["titulo"], entendido, graficas, usadas))
                break
            except Exception as e:                   # noqa: BLE001
                log(f"   video de {v['nombre']}: la IA no armó el reel ({type(e).__name__}: {str(e)[:100]})")
        if not plan:
            continue
        for x in (plan or {}).get("secuencia") or []:
            if x.get("tipo") == "clip":
                x["video"] = 0
        sec = verificar(plan, [v], bloques, F.fuente_larga(g), log, graficas, clips_max=CLIPS_MAX_UNO,
                        objetivo=min(OBJETIVO_UNO, 0.75 * v["dur"]))
        if sum(1 for x in sec if x["tipo"] == "clip") < 1 or \
                sum(x["hasta"] - x["desde"] for x in sec if x["tipo"] == "clip") < 15:
            log(f"   video de {v['nombre']}: quedó muy corto, no va")
            continue
        dicho = " ".join(x.get("dicho") or "" for x in sec if x["tipo"] == "clip")
        fuente = F.fuente_larga(g) + " " + dicho
        ok = lambda t: t and not F.numeros_ausentes([t], fuente) and not F._sentido_dado_vuelta([t], fuente)  # noqa: E731
        titulo = str(plan.get("titulo") or "").strip()
        cierre = str(plan.get("cierre") or "").strip()
        caption = [str(p) for p in (plan.get("caption") or [])[:3]]
        if not caption or not all(ok(p) for p in caption):   # uno con una cifra que no está: va el controlado
            caption = []
        hashtags = [h if str(h).startswith("#") else "#" + str(h) for h in (plan.get("hashtags") or [])][:5]
        for h in f.get("hashtags") or []:
            if len(hashtags) < 5 and h not in hashtags:
                hashtags.append(h)
        nf = dict(f, secuencia=sec, voceros=[(v["nombre"], v["cargo"])],
                  clave=f"{f['clave'][:44]}_{_apellido(v['nombre'])}"[:60],
                  titulo=(titulo if ok(titulo) or (titulo and not F.numeros(titulo)) else f["titulo"])[:40],
                  volanta=(str(plan.get("volanta") or "") or f.get("volanta") or "INFORME FADA").upper()[:40],
                  cierre=cierre if cierre and not F.numeros_ausentes([cierre], fuente) else f["cierre"],
                  caption=caption or f["caption"], hashtags=hashtags, pieza="video", sub=f"video_{_apellido(v['nombre'])}")
        nf.pop("bloques_todos", None)
        while V.duracion(nf) > DURACION_MAX and len(nf["secuencia"]) > 2:
            nf["secuencia"] = nf["secuencia"][:-1]
        usadas |= {x["bloque"]["id"] for x in sec if x["tipo"] == "bloque" and x["bloque"].get("grafica")}
        log(f"   reel de {v['nombre']}: {sum(1 for x in sec if x['tipo'] == 'clip')} tramos, "
            f"{sum(1 for x in sec if x['tipo'] == 'bloque')} cortes "
            f"({sum(1 for x in sec if x['tipo'] == 'bloque' and x['bloque'].get('grafica'))} gráficas, "
            f"{sum(1 for x in sec if x['tipo'] == 'bloque' and x['bloque'].get('explica'))} explicaciones), "
            f"{V.duracion(nf):.0f} s")
        salida.append(nf)
    return salida
