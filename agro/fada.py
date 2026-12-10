# -*- coding: utf-8 -*-
"""LOS INFORMES DE LA FUNDACIÓN FADA en reels largos para @diarioyradioagro (26/11/2026).

Pedido del editor: «agregá esta página (https://fundacionfada.org/) para generar informes en reels interactivos para
diarioyradioagro» y después «en la pestaña de informes hacen cada 5 días informes con material audiovisual y texto,
podés usarlo para generar reels más extensos, utilizando todo el material posible, estirarlo hasta lo que más da un
reel (3 minutos); armalos y publicalos cada vez que sacan un informe nuevo».

De dónde sale: el listado https://fundacionfada.org/informes/ (el sitio es WordPress, pero sus tipos propios no salen
por la API ni por el RSS). De cada informe nuevo se junta TODO el material de texto:
  - la página del informe (título, fecha y descripción);
  - el PDF del informe (Google Drive o Dropbox): el resumen ejecutivo y lo que siga, hasta MATERIAL_MAX caracteres;
  - la gacetilla del mismo tema (https://fundacionfada.org/gacetillas/), con los números destacados.
El reel (motor de finde/video.py, la estética que eligió el editor: video del campo de fondo, pastilla con punto,
número gigante; SIN voz ni subtítulos): pregunta con tres opciones → la cifra → los BLOQUES con los demás datos del
informe (un número cada uno, o una lista corta) → la pregunta para los comentarios → la placa final de agro.

26/11/2026, el editor: «sacale el subtítulo y que dure menos de 1 minuto, el tiempo suficiente que una persona promedio
pueda leer todo y entenderlo; distinto es si armás un reel con el contenido audiovisual de personas hablando: ahí podés
extenderlo». Entonces:
  - sin videos → menos de 1 minuto (DURACION_TEXTO_MAX): cada escena dura lo que se tarda en LEERLA y entran los
    bloques que quepan, en el orden de la IA (los más fuertes primero);
  - si el informe trae su paquete de prensa con videos de su gente (agro/fada_videos.py) → reel largo, hasta 2 min 30:
    los tramos más fuertes de cada uno, con nombre y cargo, la tarjeta del número que dicen y datos intercalados.

La IA (Gemini) arma la ficha SOLO con el material y después se controla: cada número de la respuesta, de los bloques,
de la narración y del texto del posteo tiene que estar en el material (`numeros_ausentes`); el bloque que no pasa se
saca y, si no queda lo mínimo, el informe se descarta y queda anotado. Las estimaciones y propuestas de FADA se
atribuyen («según FADA»).

28/11/2026, el editor: «primero tenés que leerlo para entender bien de qué trata y poder contextualizar los videos,
intercalando animaciones explicativas; usá las gráficas del paquete y los gráficos de los PDF; podrías haber armado 3
reels distintos, ya que tienen información distinta; también podés armar otros reels en base a los PDF con sus
gráficas». Entonces, de cada informe salen VARIAS piezas (`armar_piezas`):
  - `entender`: la IA lee el informe entero (página, gacetilla y PDF hasta LARGO_MAX) → resumen y conceptos;
  - agro/fada_graficas.py: las gráficas del paquete de prensa y los gráficos recortados del PDF, descriptos;
  - agro/fada_videos.py: UN reel por persona de los videos, con cortes de gráfica, explicación y dato;
  - `reels_de_graficas`: hasta 2 reels sin voz, de menos de 1 minuto, con las gráficas (si no hay, el de texto).

Dónde y cuándo: Instagram y Facebook de @diarioyradioagro (sin colaboración), los DOMINGOS (FADA_DIAS_SEMANA) desde las
16:50: los informes de la semana (FADA_DIAS, 7), hasta FADA_POR_DIA (2) informes y FADA_PIEZAS_DIA (6) reels,
separados por ESPACIO_MIN (35) minutos; lo que no entra queda para el domingo siguiente («parcial»). AGRO_FADA=0 lo
apaga; AGRO_FADA_VENTANA («16:30-18:30»). Memoria: estado/agro_fada.json. Workflow: .github/workflows/agro_fada.yml.
"""
from __future__ import annotations

import argparse
import html
import io
import json
import os
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

TZ_AR = timezone(timedelta(hours=-3))
RAIZ = Path(__file__).resolve().parent.parent
MEMORIA = RAIZ / "estado" / "agro_fada.json"
SALIDA = RAIZ / "salida_agro"
INFORMES = "https://fundacionfada.org/informes/"
GACETILLAS = ("https://fundacionfada.org/gacetillas/", "https://fundacionfada.org/gacetillas/page/2/")
UA = {"User-Agent": "Mozilla/5.0 (compatible; DiarioLaCampana-agro/1.0; +https://www.xn--diariolacampaa-2nb.com.ar)"}
MESES = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7, "agosto": 8,
         "septiembre": 9, "setiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}
VIDEOS = ("campo", "cosecha", "trigo", "maiz", "ganado", "tambo", "maquinaria", "lluvia", "girasol", "pulverizacion")
# Lo que tiene que nombrar el reel para que el video de fondo sea de su tema (10/12/2026).
CAMPO_RX = r"\bcampo|agro|agricol|agropecuari|productor|rural|cultivo|siembra|cosecha|granos|hectarea|lote"


def video_coherente(tag, texto: str) -> str:
    """La etiqueta del video de fondo si el reel habla de eso (las palabras del banco de videos), o "" (fondo liso).
    10/12/2026, el editor: «si habla de abigeato no pongas una cosechadora»: un informe de impuestos o del precio
    del tomate no lleva un lote de soja de fondo."""
    if tag not in VIDEOS:
        return ""
    from agro import banco_video as BVI
    t = BVI._norm(texto)
    if tag == "campo":
        return tag if re.search(CAMPO_RX, t) else ""
    palabras = BVI.TAGS.get(tag, ((), (), ""))[1]
    return tag if any(re.search(rf"\b{re.escape(p)}", t) for p in palabras) else ""
MATERIAL_MAX = 14000          # caracteres del PDF que se le pasan a la IA (el resumen ejecutivo y lo que sigue)
LARGO_MAX = 45000             # el PDF entero (o casi) para LEER el informe antes de armar (28/11/2026)
DURACION_TEXTO_MAX = 58.0     # el reel sin videos: menos de 1 minuto (el editor, 26/11/2026)


def _var(nombre: str, defecto: str = "") -> str:
    return (os.environ.get(nombre) or defecto).strip()


def activo() -> bool:
    return _var("AGRO_FADA", "1") != "0"


def dias_max() -> int:
    try:
        return int(_var("FADA_DIAS", "7"))
    except ValueError:
        return 7


def dias_semana() -> set:
    """Los días que se fija si hay informes (0 = lunes … 6 = domingo). FADA_DIAS_SEMANA, de fábrica «6»."""
    try:
        return {int(x) for x in _var("FADA_DIAS_SEMANA", "6").split(",") if x.strip()}
    except ValueError:
        return {6}


def por_dia() -> int:
    try:
        return max(1, int(_var("FADA_POR_DIA", "2")))
    except ValueError:
        return 2


def piezas_dia() -> int:
    try:
        return max(1, int(_var("FADA_PIEZAS_DIA", "6")))
    except ValueError:
        return 6


ESPACIO_MIN = 35              # entre dos reels del mismo domingo


def ventana(dia: date) -> tuple:
    a, b = _var("AGRO_FADA_VENTANA", "16:30-18:30").split("-")
    f = lambda s: datetime.combine(dia, datetime.strptime(s.strip(), "%H:%M").time(), TZ_AR)  # noqa: E731
    return f(a), f(b)


def cargar(ruta: Path = None) -> dict:
    try:
        return json.loads((ruta or MEMORIA).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"informes": {}}


def guardar(mem: dict, ruta: Path = None) -> None:
    ruta = ruta or MEMORIA
    ruta.parent.mkdir(parents=True, exist_ok=True)
    for k, _ in sorted(mem.get("informes", {}).items(), key=lambda kv: kv[1].get("cuando") or "")[:-200]:
        mem["informes"].pop(k, None)
    ruta.write_text(json.dumps(mem, ensure_ascii=False, indent=2), encoding="utf-8")


# ─────────────────────────────────────────────────────────────────────────────────────────────
# Consulta
# ─────────────────────────────────────────────────────────────────────────────────────────────
def _get(url: str, binario: bool = False):
    import httpx
    r = httpx.get(url, headers=UA, timeout=90, follow_redirects=True)
    r.raise_for_status()
    return r.content if binario else r.content.decode("utf-8-sig", "replace")


def _plano(crudo: str) -> str:
    sin = re.sub(r"<script.*?</script>|<style.*?</style>", " ", crudo, flags=re.S)
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", sin)).replace("﻿", "").split())


def _links(pagina: str, seccion: str) -> list:
    salida = []
    for u, slug in re.findall(rf'href="(https://fundacionfada\.org/{seccion}/([^"#?/]+)/)"', pagina):
        if slug not in ("feed", "page") and u not in salida:
            salida.append(u)
    return salida


def listar(get=None) -> list:
    """Las direcciones de los informes del listado (los más nuevos primero)."""
    return _links((get or _get)(INFORMES), "informes")


def _fecha(texto: str):
    m = re.search(r"(\d{1,2}) (" + "|".join(MESES) + r"),? (\d{4})", (texto or "").lower())
    if not m:
        return None
    try:
        return date(int(m.group(3)), MESES[m.group(2)], int(m.group(1)))
    except ValueError:
        return None


def _titulo(crudo: str, plano: str) -> str:
    t = re.search(r"<title>(.*?)</title>", crudo, re.S)
    t = html.unescape(t.group(1)).split("|")[0].split(" – ")[0].strip() if t else ""
    if t and "Fundación FADA" not in t:
        return t
    m = re.search(r"Sumate (?:Informe|Gacetilla) (.+?) \d{1,2} (?:" + "|".join(MESES) + ")", plano)
    return m.group(1).strip() if m else t


def url_pdf(crudo: str) -> str:
    """La descarga directa del PDF del informe (Google Drive o Dropbox), o ""."""
    m = re.search(r'https://drive\.google\.com/file/d/([\w-]+)', crudo)
    if m:
        return f"https://drive.google.com/uc?export=download&id={m.group(1)}"
    m = re.search(r'(https://www\.dropbox\.com/scl/fi/[^"\s]+?\.pdf[^"\s]*)', crudo)
    if m:
        u = html.unescape(m.group(1))
        u = re.sub(r"([?&])dl=0", r"\1dl=1", u)
        return u if "dl=1" in u else u + ("&" if "?" in u else "?") + "dl=1"
    return ""


def bajar_pdf(url: str, get=None) -> bytes:
    """Los bytes del PDF (b"" si no hay o no es un PDF)."""
    if not url:
        return b""
    try:
        datos = (get or (lambda u: _get(u, binario=True)))(url)
    except Exception:                                # noqa: BLE001 — sin PDF, con la página y la gacetilla
        return b""
    return datos if datos[:5].startswith(b"%PDF") else b""


def texto_de_pdf(datos: bytes) -> str:
    """Todo el texto del PDF, sin las líneas de puntos del índice ("" si no se pudo)."""
    if not datos:
        return ""
    try:
        from pypdf import PdfReader
        paginas = [(p.extract_text() or "") for p in PdfReader(io.BytesIO(datos)).pages]
    except Exception:                                # noqa: BLE001
        return ""
    texto = " ".join(" ".join(paginas).split())
    return re.sub(r"\.{4,}\s*\d+", " ", texto)


def _desde_resumen(texto: str) -> str:
    i = texto.lower().find("resumen ejecutivo", texto.lower().find("resumen ejecutivo") + 20)
    return texto[i if i > 0 else 0:]


def texto_pdf(url: str, get=None) -> str:
    """El texto del PDF desde el resumen ejecutivo, hasta MATERIAL_MAX caracteres ("" si no se pudo)."""
    return _desde_resumen(texto_de_pdf(bajar_pdf(url, get)))[:MATERIAL_MAX]


def _palabras(t: str) -> set:
    from finde import datos as DA
    return {p for p in re.findall(r"[a-z0-9]+", DA.plano(t)) if len(p) > 3}


def gacetilla_de(titulo: str, get=None) -> str:
    """El texto de la gacetilla del mismo tema (la que comparte más palabras del título), o ""."""
    get = get or _get
    claves = _palabras(titulo)
    mejor, puntos = None, 0
    for u in GACETILLAS:
        try:
            for link in _links(get(u), "gacetillas"):
                n = len(claves & _palabras(link.rstrip("/").split("/")[-1].replace("-", " ")))
                if n > puntos:
                    mejor, puntos = link, n
        except Exception:                            # noqa: BLE001
            continue
    if not mejor or puntos < 1:
        return ""
    try:
        plano = _plano(get(mejor))
    except Exception:                                # noqa: BLE001
        return ""
    i = plano.find("Compartir en redes sociales")
    cuerpo = plano[i + 27:] if i >= 0 else plano
    for corte in ("Paquete de este informe", "Infografías de este Estudio", "Etiquetas:"):
        cuerpo = cuerpo.split(corte)[0]
    return re.sub(r"https?://\S+", " ", cuerpo)[:2500]


def leer(url: str, get=None) -> dict:
    """{url, slug, titulo, fecha, pagina, pdf, gacetilla, material}: todo el texto del informe."""
    get = get or _get
    crudo = get(url)
    plano = _plano(crudo)
    titulo = _titulo(crudo, plano)
    i = plano.find("Compartir en redes sociales")
    pagina = plano[i + 27:].split("Links #FADA")[0].split("Etiquetas:")[0][:1500] if i >= 0 else ""
    pdf = url_pdf(crudo)
    from agro import fada_videos as FV
    g = {"url": url, "slug": url.rstrip("/").split("/")[-1], "titulo": titulo,
         "fecha": _fecha(plano[max(0, i - 200):i + 5] if i >= 0 else plano[:3000]) or _fecha(plano),
         "pagina": pagina, "pdf": pdf, "paquete": FV.link_paquete(crudo), "voceros": FV.voceros(plano)}
    return g


def material(g: dict, get=None, get_pdf=None) -> str:
    if not g.get("pdf") and g.get("paquete"):        # 28/11/2026: la página no lo enlazaba, pero estaba en la carpeta
        try:
            from agro import fada_graficas as FG
            g["_paq"] = FG.del_paquete(g["paquete"])
            if g["_paq"].get("pdf"):
                g["pdf"] = f"https://drive.usercontent.google.com/download?id={g['_paq']['pdf']}&export=download&confirm=t"
        except Exception:                            # noqa: BLE001
            pass
    g["pdf_bytes"] = bajar_pdf(g.get("pdf") or "", get_pdf)
    completo = texto_de_pdf(g["pdf_bytes"])
    g["texto_pdf_largo"] = completo[:LARGO_MAX]
    g["texto_pdf"] = _desde_resumen(completo)[:MATERIAL_MAX]
    g["gacetilla"] = gacetilla_de(g["titulo"], get)
    partes = [f"INFORME: {g['titulo']} ({g.get('fecha')})", g.get("pagina") or "",
              "GACETILLA:\n" + g["gacetilla"] if g["gacetilla"] else "",
              "INFORME (PDF):\n" + g["texto_pdf"] if g["texto_pdf"] else ""]
    g["material"] = "\n\n".join(p for p in partes if p)
    return g["material"]


# ─────────────────────────────────────────────────────────────────────────────────────────────
# Verificación de números
# ─────────────────────────────────────────────────────────────────────────────────────────────
def numeros(texto: str) -> set:
    """Los números de un texto, como floats («$58» → 58, «23%» → 23, «4,5» → 4.5, «1.234» → 1234)."""
    salida = set()
    for crudo in re.findall(r"\d[\d.,]*", texto or ""):
        t = crudo.rstrip(".,")
        if re.fullmatch(r"\d{1,3}(\.\d{3})+", t):
            t = t.replace(".", "")
        elif "," in t:
            t = t.replace(".", "").replace(",", ".")
        try:
            salida.add(float(t))
        except ValueError:
            continue
    return salida


ESCALAS = {"mil": 1e3, "miles": 1e3, "millon": 1e6, "millones": 1e6, "millón": 1e6}


def _con_escala(texto: str) -> list:
    """[(valor, decimales, escala)] de «519 mil», «4,3 millones» (escala 1 si no dice)."""
    salida = []
    for m in re.finditer(r"(\d[\d.,]*)\s*(mil(?:es)?|mill[oó]n(?:es)?)?\b", texto or "", re.I):
        n = numeros(m.group(1))
        if not n:
            continue
        crudo = m.group(1).rstrip(".,")
        dec = len(crudo.split(",")[1]) if "," in crudo else 0
        salida.append((next(iter(n)), dec, ESCALAS.get((m.group(2) or "").lower(), 1.0)))
    return salida


def numeros_ausentes(textos: list, fuente: str, permitidos=()) -> list:
    """Los números de `textos` que no están en la fuente (ni en `permitidos`). 28/11/2026: «519 mil» o «4,3 millones»
    pasan si son el REDONDEO correcto de una cifra del informe (518.939 → 519 mil sí; → 518 mil no)."""
    hay = numeros(fuente) | {float(x) for x in permitidos}
    faltan = []
    for t in textos:
        for n, dec, esc in _con_escala(str(t)):
            if any(abs(n - h) < 0.051 for h in hay):
                continue
            if esc > 1 and any(abs(n * esc - h) <= 0.5 * esc * 10 ** -dec + 1e-6 for h in hay):
                continue
            faltan.append(f"{n:g} («{str(t)[:60]}»)")
    return faltan


def _con_unidad(numero, unidad) -> str:
    """El número del bloque como se lee en pantalla («518» + «mil» → «518 mil»), para controlarlo con su escala."""
    try:
        v = float(numero)
    except (TypeError, ValueError):
        return str(numero)
    txt = (f"{v:.0f}" if v.is_integer() else f"{v:g}").replace(".", ",")
    u = str(unidad or "").strip().lower()
    return f"{txt} {u}" if u.split()[:1] and u.split()[0] in ESCALAS else txt


# ─────────────────────────────────────────────────────────────────────────────────────────────
# La ficha (IA + controles)
# ─────────────────────────────────────────────────────────────────────────────────────────────
SISTEMA = """Sos editor de datos de @diarioyradioagro (Chivilcoy, provincia de Buenos Aires). Te paso TODO el material
de un informe de la Fundación FADA (la página, la gacetilla y el texto del PDF). Armá UN reel de pregunta y
respuesta y después los datos más fuertes del informe, para productores y gente del campo. Va SIN voz: todo se LEE en
pantalla, así que los textos tienen que ser cortos y claros.

REGLAS DURAS:
- Usá SOLO números que aparezcan TAL CUAL en el material. No calcules, no conviertas, no inventes. Si pasás una cifra
  a «mil» o «millones», REDONDEÁ BIEN (518.939 → 519 mil; 4.332.114 → 4,3 millones), nunca cortes los decimales
  (518.939 NO es 518 mil; 22,8% NO es 22%).
- Lo que es estimación, proyección, propuesta u opinión de FADA va atribuido («según FADA», «FADA estima»).
- Las comparaciones van con el MISMO sentido y las mismas palabras del material: si dice «36% más caro que en EEUU»,
  es «36% más caro»; NUNCA la des vuelta («EEUU 36% más barato» es FALSO: no es la misma cuenta).
- "unidad" es solo "%", "" o una palabra («millones», «toneladas»); nunca signos sueltos como "+".
- "numero" va con PUNTO decimal y entero: 2,28% es {"numero": 2.28, "dec": 2, "unidad": "%"}; $172.000 es
  {"numero": 172000, "dec": 0}. "dec" es la CANTIDAD de decimales, nunca la parte decimal.
- Español rioplatense, claro y periodístico. Sin emojis.
- Controles (documento del editor, 28/11/2026): un porcentaje (%) NO es lo mismo que puntos porcentuales; decí si
  un valor es nominal o ajustado por inflación cuando el informe lo dice; aclará si la variación es mensual,
  interanual o acumulada; facturación, ingresos, costos, margen, ganancia y renta son cosas distintas; lo estimado o
  proyectado va como estimación. Los datos nacionales, del AMBA o provinciales NUNCA se presentan como de Chivilcoy
  (podés decir por qué le importan a la zona, aparte). Una brecha entre precio de origen y destino NO es la ganancia
  del intermediario.
- Si el material no trae números útiles, devolvé "apta": false con el motivo.
- UN SOLO TEMA (10/12/2026, el editor: «no pegar por pegar, que un dato hable de agroindustria y otro del precio
  del tomate»): elegí el tema más fuerte del informe y TODOS los bloques, la pregunta y el cierre hablan de ESE tema
  y se conectan entre sí. Si el informe trae varios temas, los otros quedan afuera. Mejor 3 bloques del mismo tema
  que 8 mezclados.

Devolvé SOLO este JSON:
{"apta": true, "motivo": "",
 "titulo": "título corto para la portada, máximo 30 caracteres",
 "volanta": "TEMA EN MAYÚSCULAS · FADA (máximo 34 caracteres)",
 "pregunta": "la pregunta en pantalla, máximo 110 caracteres",
 "gancho": "la pregunta para narrar, máximo 12 palabras",
 "respuesta": {"numero": 58, "dec": 0, "unidad": "%" o "" o " millones" etc., "texto": "qué es ese número, máximo 60 caracteres"},
 "revelacion": "una oración para narrar la respuesta, con el número",
 "bloques": [
   {"volanta": "SUBTEMA EN MAYÚSCULAS", "numero": 36, "dec": 0, "unidad": "%", "texto": "qué es, máximo 60 caracteres",
    "narracion": "una o dos oraciones para narrar este dato"},
   {"volanta": "SUBTEMA", "titulo": "título de la lista, máximo 40 caracteres", "filas": [["etiqueta", "valor con unidad"], ["…", "…"]],
    "narracion": "una o dos oraciones"}
 ],
 "cierre": "una pregunta para los comentarios relacionada con el informe, máximo 70 caracteres",
 "caption": ["párrafo 1 con el dato principal y la fuente", "párrafo 2", "párrafo 3 con lo que propone o advierte FADA"],
 "hashtags": ["#Agro", "...", "cinco en total"],
 "video": "uno de: campo, cosecha, trigo, maiz, ganado, tambo, maquinaria, lluvia, girasol, pulverizacion, ninguno"}
"video" es el fondo del reel y tiene que MOSTRAR el tema: carne o hacienda → ganado; leche → tambo; trigo → trigo;
cosecha o rindes → cosecha. Si el tema es impuestos, precios de los alimentos, empleo, comercio, salarios o
cualquier cosa que esas escenas no muestren, "ninguno" (va el fondo liso, mejor que una imagen que no tiene nada
que ver).
Entre 3 y 7 bloques, todos del MISMO tema y cada uno con un dato DISTINTO (la mayoría con un número y como mucho 1
lista de 2 a 4 filas cuando el informe compara cosas). Ordenalos para contar una historia: el problema, los números, la comparación,
lo que propone FADA. Si no entran todos, se cortan los ÚLTIMOS: poné primero los más fuertes."""


def _sentido_dado_vuelta(textos: list, fuente: str) -> list:
    """Las frases que dicen «más barato/menos» con un número que el material usa con «más caro/más» (o al revés):
    una comparación dada vuelta no es la misma cuenta (26/11/2026: «EEUU 36% más barato» por «36% más caro»)."""
    from finde import datos as DA
    src = DA.plano(fuente)
    malos = []
    opuestos = (("mas barato", "mas caro"), ("mas caro", "mas barato"), ("menos", "mas"))
    for t in textos:
        tt = DA.plano(t)
        for n in re.findall(r"\d+(?:[.,]\d+)?", tt):
            for dice, original in opuestos:
                if re.search(rf"{re.escape(n)}\s*%?\s*{dice}", tt) and not re.search(rf"{re.escape(n)}\s*%?\s*{dice}", src) \
                        and re.search(rf"{re.escape(n)}\s*%?\s*{original}", src):
                    malos.append(f"«{t[:60]}» da vuelta «{n} {original}»")
    return malos


def escala_coherente(numero: float, unidad) -> float:
    """28/11/2026: la IA mandó 4300000 con unidad «millones» y la tarjeta decía «4.300.000 MILLONES». Si la unidad ya
    es «mil» o «millones», el número va en esa escala (4300000 «millones» → 4,3)."""
    try:
        n = float(numero)
    except (TypeError, ValueError):
        return numero
    u = str(unidad or "").strip().lower().split()[:1]
    esc = ESCALAS.get(u[0], 1.0) if u else 1.0
    return n / esc if esc > 1 and abs(n) >= esc else n


def _decimales(numero: float, dec) -> int:
    """28/11/2026: la IA mandó «4» con 3 decimales y la tarjeta decía «4,000 MILLONES» (¡4 mil millones!). Un
    entero va sin decimales; si no, como mucho 2."""
    try:
        return 0 if float(numero).is_integer() else max(1, min(2, int(dec or 1)))
    except (TypeError, ValueError):
        return 0


def _unidad(u) -> str:
    u = str(u or "").strip()
    if "%" in u:
        return "%"
    return u.strip("+-*").strip()


def _controlar_bloque(b: dict, fuente: str) -> list:
    textos = [b.get("texto", ""), b.get("narracion", ""), b.get("titulo", "")]
    if b.get("numero") is not None:
        textos.append(_con_unidad(b["numero"], b.get("unidad")))
    textos += [f"{e} {v}" for e, v in (b.get("filas") or [])]
    return numeros_ausentes(textos, fuente) + _sentido_dado_vuelta(textos, fuente)


def sistema_para(institucion: str = "Fundación FADA", corto: str = "FADA") -> str:
    """El pedido a la IA para otra institución (28/11/2026: informes/, las fuentes del documento del editor)."""
    if institucion == "Fundación FADA":
        return SISTEMA
    return SISTEMA.replace("de la Fundación FADA", f"de {institucion}").replace("FADA", corto)


def ficha(g: dict, redactar=None, log=print, institucion: str = "Fundación FADA", corto: str = "FADA",
          _reintento: bool = False) -> dict:
    """La ficha del reel largo para finde/video.py, o {"error": motivo}. `institucion`: de quién es el informe (FADA
    de fábrica; informes/ la usa con las otras fuentes)."""
    from finde import temas as T
    if redactar is None:
        from reels import ia as IA
        redactar = lambda s, m: IA.redactar(s, m, max_tokens=4000)[0]  # noqa: E731
    fuente = g["material"]
    try:
        j = redactar(sistema_para(institucion, corto), fuente)
    except Exception as e:                           # noqa: BLE001
        return {"error": f"IA: {type(e).__name__}: {str(e)[:160]}"}
    if not j.get("apta", True):
        return {"error": f"la IA lo descartó: {j.get('motivo') or 'sin motivo'}"}
    r = j.get("respuesta") or {}
    try:
        numero, dec = float(r["numero"]), int(r.get("dec") or 0)
    except (KeyError, TypeError, ValueError):
        return {"error": "la respuesta no es un número"}
    numero = escala_coherente(numero, r.get("unidad"))
    dec = _decimales(numero, dec)
    unidad = _unidad(r.get("unidad"))
    pct = unidad == "%"
    op, ok = T.opciones_de(numero, dec, unidad=" %" if pct else unidad, tope=100.0 if pct else max(numero * 3, 10),
                           paso=max(1.0, round(abs(numero) * 0.35, dec)), pos=T.posicion(g["slug"]))
    narr = {"gancho": j.get("gancho") or j.get("pregunta"),
            "opciones": ("¿" + ", ".join(op[:-1]) + " o " + op[-1] + "?").replace(" %", " por ciento"),
            "revelacion": j.get("revelacion") or "",
            "cierre": (j.get("cierre") or "") + " Contanos en los comentarios."}
    principal = [_con_unidad(numero, r.get("unidad")), r.get("texto", ""), narr["gancho"], narr["revelacion"], j.get("pregunta", "")]
    faltan = numeros_ausentes(principal, fuente) + _sentido_dado_vuelta(principal, fuente)
    if faltan and not _reintento:
        # 28/11/2026: «el doble» → 2: una cifra calculada tiraba el informe entero. Un segundo intento, avisando.
        log(f"   la respuesta trae cifras que no están ({'; '.join(faltan[:2])}): segundo intento")
        aviso = ("\n\nOJO: en un intento anterior usaste cifras que NO están escritas en el material ("
                 + "; ".join(faltan[:3]) + "). Usá SOLO cifras escritas tal cual en el material.")
        return ficha(g, lambda s_, m_: redactar(s_, m_ + aviso), log, institucion, corto, _reintento=True)
    if faltan:
        return {"error": "la respuesta trae números que no están en el informe: " + "; ".join(faltan[:3])}
    bloques = []
    for b in j.get("bloques") or []:
        if not b.get("narracion") or not (b.get("numero") is not None or b.get("filas")):
            continue
        mal = _controlar_bloque(b, fuente)
        if mal:
            log(f"   bloque afuera ({b.get('volanta')}): números que no están en el informe: {'; '.join(mal[:2])}")
            continue
        b["unidad"] = _unidad(b.get("unidad"))
        if b.get("numero") is not None:
            try:
                b["numero"] = float(b["numero"])
            except (TypeError, ValueError):
                continue
            b["numero"] = escala_coherente(b["numero"], b.get("unidad"))
            b["dec"] = _decimales(b["numero"], b.get("dec"))
        bloques.append(b)
    if len(bloques) < 3 or not narr["revelacion"] or not j.get("cierre"):
        return {"error": f"quedaron {len(bloques)} bloques verificados (mínimo 3) o la ficha vino incompleta"}
    caption_ok = [p for p in (j.get("caption") or [])[:3] if not numeros_ausentes([p], fuente)]
    fecha = g.get("fecha")
    hashtags = [h if h.startswith("#") else "#" + h for h in (j.get("hashtags") or [])][:5]
    for h in ("#Agro", "#" + re.sub(r"\W", "", corto) if corto else "#Informe", "#Campo", "#Economia"):
        if len(hashtags) < 5 and h not in hashtags:
            hashtags.append(h)
    f = {
        "clave": f"fada_{g['slug']}"[:60], "dia": "fada", "titulo": (j.get("titulo") or g["titulo"])[:40],
        "territorio": "Argentina", "pregunta": j.get("pregunta") or narr["gancho"], "opciones": op, "correcta": ok,
        "respuesta": {"numero": numero, "dec": dec, "unidad": unidad, "texto": r.get("texto") or ""},
        "bloques": bloques, "contexto": [], "cierre": j.get("cierre"), "narracion": narr,
        "volanta": (j.get("volanta") or f"INFORME {corto}").upper()[:40], "institucion": institucion,
        "fuente_txt": f"Fuente: {institucion} · {fecha:%d/%m/%Y}" if fecha else f"Fuente: {institucion}",
        "anio_txt": f"{institucion} · {g['titulo'][:40]}", "informe": g["titulo"], "marca": ("El campo", "en datos"), "chip": "ARGENTINA",
        "cuentas": "@diarioyradioagro", "placa": "agro",
        # 26/11/2026, el editor: «hacelo sin voz» (AGRO_FADA_VOZ=1 la vuelve).
        "sin_voz": _var("AGRO_FADA_VOZ", "0") != "1",
        "sin_subtitulos": True,
        # 10/12/2026: solo si la escena es del tema (video_coherente); si no, fondo liso (antes: «campo» siempre).
        "video_tag": video_coherente(j.get("video"), " ".join(
            [str(j.get(k) or "") for k in ("titulo", "volanta", "pregunta", "cierre")]
            + [f"{b.get('volanta', '')} {b.get('texto', '')} {b.get('titulo', '')}" for b in bloques] + [g["titulo"]])),
        "fuentes": [{"fuente": institucion, "url": g["url"], "pdf": g.get("pdf") or "",
                     "anio_dato": fecha.year if fecha else "", "consultado": date.today().isoformat(),
                     "calculo": f"cifras tal como las publica {corto}"}],
        "caption": caption_ok, "hashtags": hashtags,
        "historia": {"pregunta": j.get("pregunta") or "", "opciones": op[:2], "correcta": None,
                     "dato": f"{op[ok]} ({institucion})"},
    }
    # Menos de 1 minuto: entran los bloques que quepan a ritmo de lectura (los primeros son los más fuertes).
    from finde import video as V
    todos = list(bloques)
    while len(f["bloques"]) > 3 and V.duracion(f) > DURACION_TEXTO_MAX:
        f["bloques"] = f["bloques"][:-1]
    if len(f["bloques"]) < len(todos):
        log(f"   {len(todos) - len(f['bloques'])} bloque(s) afuera para que dure menos de 1 minuto")
    f["bloques_todos"] = todos                       # el reel con videos puede intercalar cualquiera
    return f


def caption(f: dict) -> str:
    vs = f.get("voceros") or []
    hablan = ("🎙️ Habla: " if len(vs) == 1 else "🎙️ Hablan: ") + "; ".join(f"{n} ({c})" if c else n for n, c in vs) \
        if vs else ""
    inst = f.get("institucion") or "Fundación FADA"
    partes = list(f["caption"]) + [hablan, f"📊 Fuente: {inst}, informe «{f.get('informe') or f['anio_txt'].split(' · ', 1)[-1]}».",
                                   f"💬 {f['cierre']}", " ".join(f["hashtags"])]
    return "\n\n".join(p for p in partes if p)


# ─────────────────────────────────────────────────────────────────────────────────────────────
# Leer el informe ANTES de armar nada (28/11/2026) y los reels de GRÁFICAS
# ─────────────────────────────────────────────────────────────────────────────────────────────
SISTEMA_ENTENDER = """Leé TODO este informe de la Fundación FADA (la página, la gacetilla y el texto del PDF) para
entenderlo antes de armar los reels de @diarioyradioagro. Devolvé SOLO este JSON:
{"resumen": "de qué trata, en 4 a 6 oraciones: qué mide, el problema, lo que encontró y lo que propone FADA (atribuido)",
 "conceptos": [{"termino": "un concepto que no todos entienden (retenciones, cadena agroindustrial, eslabón…)",
                "explicacion": "qué es, máximo 150 caracteres, claro y SOLO con lo que dice el informe"}],
 "temas": ["los 2 a 4 temas DISTINTOS que tiene el informe"]}
Hasta 5 conceptos. Cifras SOLO tal cual aparecen en el material. Español rioplatense, sin emojis."""


def entender(g: dict, redactar=None, log=print) -> dict:
    """Lo que el informe dice, leído entero: {resumen, conceptos, temas}. Se usa para contextualizar los videos y
    ordenar los reels de gráficas. Si la IA falla, {} (los reels salen igual)."""
    if redactar is None:
        from reels import ia as IA
        redactar = lambda s, m: IA.redactar(s, m, max_tokens=2500)[0]  # noqa: E731
    texto = "\n\n".join(p for p in (f"INFORME: {g['titulo']} ({g.get('fecha')})", g.get("pagina") or "",
                                    "GACETILLA:\n" + g["gacetilla"] if g.get("gacetilla") else "",
                                    "INFORME (PDF):\n" + (g.get("texto_pdf_largo") or g.get("texto_pdf") or ""))
                        if p)
    try:
        j = redactar(SISTEMA_ENTENDER, texto)
    except Exception as e:                           # noqa: BLE001
        log(f"   leer el informe: la IA no respondió ({type(e).__name__})")
        return {}
    fuente = fuente_larga(g)
    conceptos = []
    for c in (j or {}).get("conceptos") or []:
        t, e = str(c.get("termino") or "").strip()[:60], str(c.get("explicacion") or "").strip()[:180]
        if t and e and not numeros_ausentes([e], fuente):
            conceptos.append({"termino": t, "explicacion": e})
    resumen = str((j or {}).get("resumen") or "").strip()
    salida = {"resumen": resumen if not numeros_ausentes([resumen], fuente) else "", "conceptos": conceptos[:5],
              "temas": [str(x)[:80] for x in (j or {}).get("temas") or []][:4]}
    if salida["resumen"]:
        log(f"   leído: {salida['resumen'][:160]}… ({len(conceptos)} conceptos, temas: {salida['temas']})")
    return salida


def fuente_larga(g: dict) -> str:
    """Contra qué se controlan las cifras de los reels: el material más el PDF hasta LARGO_MAX."""
    return (g.get("material") or "") + "\n\n" + (g.get("texto_pdf_largo") or "")


SISTEMA_GRAFICAS = """Sos editor de datos de @diarioyradioagro. Con las GRÁFICAS de un informe de la Fundación FADA
(de su paquete de prensa y del PDF), armá hasta 2 reels SIN voz (todo se lee), cada uno sobre un TEMA distinto del
informe, para productores y gente del campo.
Cada reel: arranca DIRECTO con el dato más fuerte de su tema (un "bloque" por su número de DATOS VERIFICADOS), sigue con
3 a 5 gráficas en un orden que cuente una historia y, si hace falta, 1 "explica" con un concepto. Cada gráfica en un
solo reel. Si las gráficas no alcanzan para 2 temas, armá 1. Las gráficas que no aportan, no las uses.
Priorizá lo que importa en la zona de Chivilcoy (centro de la provincia de Buenos Aires): soja, trigo, maíz,
girasol, carne vacuna, leche y el empleo o los impuestos del campo; las economías regionales lejanas (azúcar, tabaco,
vino, yerba) solo si son el tema central del informe. Las cifras son nacionales: no digas que son de Chivilcoy.
- "grafica": "id"; "foco" = la etiqueta EXACTA de la parte para señalar (de su lista) o ""; "texto" = qué mirar,
  máximo 70 caracteres, con cifras solo del informe; "segundos" de 5 a 8 según lo cargada que esté.
- "explica": "titulo" máximo 40 caracteres, "texto" máximo 150, solo con lo que dice el informe.
- "titulo" del reel máximo 30 caracteres; "cierre" una pregunta para los comentarios (máximo 70); "caption" 3 párrafos
  cortos (cifras SOLO del informe); "hashtags" cinco.
Lo que es estimación o propuesta de FADA va atribuido. Español rioplatense, sin emojis.
Devolvé SOLO este JSON: {"reels": [{"titulo": "", "volanta": "TEMA · FADA", "escenas": [{"tipo": "bloque", "indice":
0}, {"tipo": "grafica", "id": "g1", "foco": "", "texto": "", "segundos": 6}, {"tipo": "explica", "titulo": "",
"texto": ""}], "cierre": "", "caption": ["", "", ""], "hashtags": []}]}"""


def reels_de_graficas(f: dict, g: dict, graficas: list, entendido: dict = None, redactar=None, log=print) -> list:
    """28/11/2026, el editor: «también podés armar otros reels en base a los PDF con sus gráficas»: hasta 2 reels sin
    voz, de menos de 1 minuto, directo a los datos, con las gráficas de FADA animadas (la parte que importa
    enmarcada). Fichas para finde/video.py («directo»)."""
    from agro import fada_graficas as FG
    from agro import fada_videos as FV
    from finde import video as V
    if not graficas:
        return []
    if redactar is None:
        from reels import ia as IA
        redactar = lambda s, m: IA.redactar(s, m, max_tokens=4000)[0]  # noqa: E731
    bloques = f.get("bloques_todos") or f["bloques"]
    e = entendido or {}
    partes = [f"INFORME: {g['titulo']}"]
    if e.get("resumen"):
        partes += ["DE QUÉ TRATA:", e["resumen"]]
    if e.get("conceptos"):
        partes += ["CONCEPTOS:"] + [f"- {c['termino']}: {c['explicacion']}" for c in e["conceptos"]]
    partes += ["DATOS VERIFICADOS:"] + [
        f"[{i}] {b.get('volanta')}: " + (f"{b.get('titulo')} — " + "; ".join(f"{a} {v}" for a, v in b["filas"])
                                          if b.get("filas") else f"{b.get('numero')}{b.get('unidad') or ''} {b.get('texto')}")
        for i, b in enumerate(bloques)]
    partes += ["GRÁFICAS:", FG.para_la_ia(graficas)]
    try:
        j = redactar(SISTEMA_GRAFICAS, "\n".join(partes))
    except Exception as ex:                          # noqa: BLE001
        log(f"   reels de gráficas: la IA no respondió ({type(ex).__name__})")
        return []
    fuente = fuente_larga(g)
    salida, usadas = [], set()
    for n, r in enumerate(((j or {}).get("reels") or [])[:2]):
        escenas = []
        for x in r.get("escenas") or []:
            if x.get("tipo") == "grafica" and str(x.get("id")) in usadas:
                continue
            b = FV.corte(x, bloques, graficas, fuente, log)
            if b is not None and b not in escenas:
                escenas.append(b)
        if sum(1 for b in escenas if b.get("grafica")) < 3:
            log(f"   reel de gráficas {n + 1}: menos de 3 gráficas, no va")
            continue
        if escenas[0].get("numero") is None and not escenas[0].get("filas"):
            rr = f["respuesta"]                      # arranca con una cifra, nunca con una gráfica sola
            escenas.insert(0, {"volanta": f.get("volanta") or "INFORME FADA", "numero": rr["numero"],
                               "dec": rr.get("dec", 0), "unidad": rr.get("unidad"), "texto": rr.get("texto")})
        ok = lambda t: t and not numeros_ausentes([t], fuente) and not _sentido_dado_vuelta([t], fuente)  # noqa: E731
        titulo, cierre = str(r.get("titulo") or "").strip(), str(r.get("cierre") or "").strip()
        hashtags = [h if str(h).startswith("#") else "#" + str(h) for h in (r.get("hashtags") or [])][:5]
        for h in f.get("hashtags") or []:
            if len(hashtags) < 5 and h not in hashtags:
                hashtags.append(h)
        nf = dict(f, bloques=escenas, directo=True, clave=f"{f['clave'][:50]}_graf{n + 1}"[:60],
                  titulo=(titulo if ok(titulo) or (titulo and not numeros(titulo)) else f["titulo"])[:40],
                  volanta=(str(r.get("volanta") or "") or f.get("volanta") or "INFORME FADA").upper()[:40],
                  cierre=cierre if cierre and not numeros_ausentes([cierre], fuente) else f["cierre"],
                  caption=([str(p) for p in (r.get("caption") or [])[:3]]
                           if r.get("caption") and all(ok(str(p)) for p in (r.get("caption") or [])[:3])
                           else f["caption"]),
                  hashtags=hashtags, pieza="graficas", sub=f"graficas_{n + 1}")
        nf.pop("secuencia", None)
        nf.pop("bloques_todos", None)
        while len(nf["bloques"]) > 3 and V.duracion(nf) > DURACION_TEXTO_MAX:
            nf["bloques"] = nf["bloques"][:-1]
        usadas |= {b["id"] for b in nf["bloques"] if b.get("grafica")}
        log(f"   reel de gráficas «{nf['titulo']}»: {sum(1 for b in nf['bloques'] if b.get('grafica'))} gráficas, "
            f"{len(nf['bloques'])} escenas, {V.duracion(nf):.0f} s")
        salida.append(nf)
    return salida


def armar_piezas(f: dict, g: dict, carpeta: Path, log=print, redactar=None, entender_fn=None, graficas_fn=None,
                 videos_fn=None, por_video_fn=None) -> list:
    """Todo lo que sale de un informe, en el orden en que se publica: un reel por persona de los videos y los reels de
    gráficas, intercalados; si no hay gráficas, el reel de texto (menos de 1 minuto)."""
    from agro import fada_graficas as FG
    from agro import fada_videos as FV
    entendido = (entender_fn or (lambda x: entender(x, redactar, log)))(g)
    try:
        graficas = (graficas_fn or (lambda x, c: FG.juntar(x, c, log, paquete_fn=(lambda u: x["_paq"])
                                                            if x.get("_paq") else None)))(g, carpeta)
    except Exception as e:                           # noqa: BLE001
        log(f"   gráficas: {type(e).__name__}: {str(e)[:120]}")
        graficas = []
    videos = (videos_fn or (lambda x, c: FV.preparar_videos(x, c, log)))(g, carpeta) if g.get("paquete") else []
    por_video = (por_video_fn or FV.reels_por_video)(f, g, videos, graficas, entendido, log, redactar=redactar) \
        if videos else []
    de_graficas = reels_de_graficas(f, g, graficas, entendido, redactar, log)
    piezas = []
    for i in range(max(len(por_video), len(de_graficas))):
        piezas += por_video[i:i + 1] + de_graficas[i:i + 1]
    if not de_graficas:
        piezas.append(dict(f, pieza="texto", sub="texto"))
    for p in piezas:
        p.pop("bloques_todos", None)
    return piezas


# ─────────────────────────────────────────────────────────────────────────────────────────────
# Publicar y la corrida
# ─────────────────────────────────────────────────────────────────────────────────────────────
def pieza(f: dict, reel: dict, ahora: datetime) -> dict:
    g = {"titular": f["titulo"], "bajada": (f["caption"] or [""])[0][:200], "descripcion": caption(f),
         "hashtags": [], "titulo_web": "", "nota_web": "", "apta": True, "requires_review": False,
         "volanta": "El campo en datos"}
    return {"id": f"fada-{f['clave']}-{ahora:%Y%m%d}", "rep": {"url": f["fuentes"][0]["url"], "titulo": f["titulo"],
                                                              "fuente": f.get("institucion") or "Fundación FADA"},
            "grupo": [], "score": {"subtema": "agro", "tema_doc": "fada", "ai_score": 0}, "guion": g,
            "formato": "reel", "youtube": False, "redes": ("facebook", "instagram"),
            "reel": {"archivo": reel["archivo"], "vista": reel["portada"], "duracion": reel["duracion"],
                     "ancho": reel["ancho"], "alto": reel["alto"]},
            "portada": reel["portada"], "imagen": {"origen": "datos"}, "colab_diario": False}


def publicar(p: dict, log=print) -> dict:
    from agro import publicar as PUB
    PUB.esperar_margen(log=log)
    return PUB.publicar_reel(p, None, ("facebook", "instagram"), log=log, portada_url=PUB._subir_portada(p))


def pendientes(mem: dict, hoy: date, listar_fn=None, leer_fn=None, log=print) -> list:
    """Los informes nuevos (no vistos, de los últimos dias_max() días) y los que quedaron a medias («parcial»: reels
    que no entraron el domingo anterior), del más nuevo al más viejo."""
    salida = []
    for url in (listar_fn or listar)():
        slug = url.rstrip("/").split("/")[-1]
        previo = mem["informes"].get(slug)
        if previo and previo.get("estado") != "parcial":
            continue
        try:
            g = (leer_fn or leer)(url)
        except Exception as e:                       # noqa: BLE001
            log(f"   {slug}: no se pudo leer ({type(e).__name__})")
            continue
        tope = dias_max() + (7 if previo else 0)
        if not g.get("fecha") or (hoy - g["fecha"]).days > tope:
            if previo:
                previo["estado"] = "vencido"
            else:
                mem["informes"][slug] = {"estado": "viejo", "fecha": str(g.get("fecha")), "titulo": g.get("titulo"),
                                         "cuando": datetime.now(TZ_AR).isoformat(timespec="minutes")}
            continue
        salida.append(g)
    return sorted(salida, key=lambda g: g["fecha"], reverse=True)


def _hechos_hoy(mem: dict, hoy: str) -> tuple:
    """(reels publicados hoy, informes empezados hoy)."""
    reels, informes = 0, 0
    for v in mem["informes"].values():
        if v.get("piezas"):
            n = sum(1 for x in v["piezas"].values()
                    if x.get("estado") in ("publicado", "publicando") and (x.get("cuando") or "")[:10] == hoy)
            reels += n
            informes += 1 if n else 0
        elif v.get("estado") in ("publicado", "publicando") and (v.get("cuando") or "")[:10] == hoy:
            reels, informes = reels + 1, informes + 1
    return reels, informes


def corrida(publicar_: bool, ahora: datetime = None, ruta_mem: Path = None, log=print, listar_fn=None,
            leer_fn=None, material_fn=None, redactar=None, armar_video=None, publicador=None,
            forzar: bool = False, dormir=None, piezas_fn=None) -> dict:
    """26/11/2026, el editor: «el de FADA que se fije los domingos»: corre los días de FADA_DIAS_SEMANA (domingo) y
    publica los informes de la semana (FADA_DIAS, 7), hasta FADA_POR_DIA informes y FADA_PIEZAS_DIA reels,
    separados por ESPACIO_MIN. 28/11/2026: cada informe da varias piezas (`armar_piezas`)."""
    import shutil
    import time
    dormir = dormir or time.sleep
    ahora = ahora or datetime.now(TZ_AR)
    inf = {"cuando": ahora.isoformat(timespec="minutes"), "publicar": publicar_, "estado": "", "piezas": []}
    if not activo():
        inf["estado"] = "apagado"
        return inf
    if publicar_ and not forzar:
        if ahora.weekday() not in dias_semana():
            inf["estado"] = "otro_dia"
            return inf
        desde, hasta = ventana(ahora.date())
        if not (desde - timedelta(minutes=20) <= ahora <= hasta):
            inf["estado"] = "fuera_de_hora"
            return inf
    mem = cargar(ruta_mem)
    hoy = ahora.date().isoformat()
    reels_hoy, informes_hoy = _hechos_hoy(mem, hoy)
    a_medias = any(v.get("estado") == "parcial" for v in mem["informes"].values())
    if publicar_ and (reels_hoy >= piezas_dia() or (informes_hoy >= por_dia() and not a_medias)):
        inf["estado"] = "ya_salio_hoy"
        return inf
    ultimo = None
    for g in pendientes(mem, ahora.date(), listar_fn, leer_fn, log):
        previo = mem["informes"].get(g["slug"]) or {}
        empezado_hoy = any((x.get("cuando") or "")[:10] == hoy for x in (previo.get("piezas") or {}).values())
        if publicar_ and (reels_hoy >= piezas_dia() or (informes_hoy >= por_dia() and not empezado_hoy)):
            log(f"   «{g['titulo']}» queda para otro día (tope de {por_dia()} informes / {piezas_dia()} reels)")
            break
        log(f"FADA: «{g['titulo']}» ({g['fecha']}) — PDF: {'sí' if g.get('pdf') else 'no'}")
        (material_fn or material)(g)
        log(f"   material: {len(g['material'])} caracteres (PDF {len(g.get('texto_pdf') or '')}, gacetilla "
            f"{len(g.get('gacetilla') or '')})")
        f = ficha(g, redactar, log)
        if f.get("error"):
            log(f"   descartado: {f['error']}")
            if not previo:
                mem["informes"][g["slug"]] = {"estado": "descartado", "motivo": f["error"][:200],
                                              "fecha": str(g["fecha"]), "titulo": g["titulo"],
                                              "cuando": ahora.isoformat(timespec="minutes")}
            continue
        carpeta = SALIDA / f"fada_{ahora:%Y-%m-%d}_{g['slug'][:40]}"
        try:
            piezas = (piezas_fn or (lambda f_, g_, c: armar_piezas(f_, g_, c, log, redactar)))(f, g, carpeta)
            reg = None
            if publicar_:
                reg = mem["informes"].setdefault(g["slug"], {})
                reg.update(fecha=str(g["fecha"]), titulo=g["titulo"])
                reg.setdefault("piezas", {})
                if not reg.get("cuando"):
                    reg["cuando"] = ahora.isoformat(timespec="minutes")
            log(f"   {len(piezas)} reel(s): " + ", ".join(f"{p.get('pieza')} «{p['titulo']}»" for p in piezas))
            for pf in piezas:
                if reg is not None and (reg["piezas"].get(pf["clave"]) or {}).get("estado") in ("publicado", "publicando"):
                    continue
                if publicar_ and reels_hoy >= piezas_dia():
                    break
                if armar_video is None:
                    from finde import video as V
                    armar_video = V.armar
                sub = carpeta / (pf.get("sub") or "texto")
                reel = armar_video(pf, sub, log=log)
                (sub / "texto.txt").write_text(caption(pf), encoding="utf-8")
                (sub / "ficha.json").write_text(json.dumps(pf, ensure_ascii=False, indent=2, default=str),
                                                encoding="utf-8")
                pz = {"clave": pf["clave"], "pieza": pf.get("pieza"), "titulo": pf["titulo"], "carpeta": str(sub),
                      "duracion": reel["duracion"],
                      "bloques": len(pf.get("bloques") or []) if not pf.get("secuencia")
                      else sum(1 for x in pf["secuencia"] if x["tipo"] == "bloque"),
                      "tramos": sum(1 for x in pf.get("secuencia") or [] if x["tipo"] == "clip")}
                inf["piezas"].append(pz)
                if not publicar_:
                    pz["texto"] = caption(pf)
                    continue
                if ultimo is not None:                # entre dos reels del mismo día, al menos ESPACIO_MIN
                    falta = ESPACIO_MIN * 60 - (time.monotonic() - ultimo)
                    if falta > 0:
                        log(f"   esperando {falta / 60:.0f} min para el siguiente…")
                        dormir(falta)
                cuando = hoy + (datetime.now(TZ_AR).isoformat(timespec="minutes") if not forzar
                                else ahora.isoformat(timespec="minutes"))[10:]
                registro = {"estado": "publicando", "pieza": pf.get("pieza"), "titulo": pf["titulo"],
                            "cuando": cuando, "duracion": reel["duracion"]}
                reg["piezas"][pf["clave"]] = registro     # ANTES de publicar: un reintento no lo repite
                reg["estado"], reg["cuando"] = "publicando", cuando
                guardar(mem, ruta_mem)
                res = (publicador or publicar)(pieza(pf, reel, ahora), log=log)
                ultimo = time.monotonic()
                ok = [r for r in ("instagram", "facebook") if isinstance(res.get(r), dict) and res[r].get("id")]
                registro.update(estado="publicado" if ok else "fallo", redes=ok,
                                resultado={k: v for k, v in res.items() if k != "portada_url"})
                guardar(mem, ruta_mem)
                pz["redes"] = ok
                reels_hoy += 1
            if reg is not None:
                hechas = {k for k, v in reg["piezas"].items() if v.get("estado") in ("publicado", "publicando")}
                if any(p["clave"] not in hechas for p in piezas):
                    reg["estado"] = "parcial"
                else:
                    reg["estado"] = "publicado" if any(v.get("estado") == "publicado"
                                                       for v in reg["piezas"].values()) else "fallo"
                guardar(mem, ruta_mem)
                informes_hoy += 0 if empezado_hoy else 1
        finally:
            shutil.rmtree(carpeta / "videos", ignore_errors=True)   # los originales de FADA no son entregables
        if not publicar_:
            inf["estado"] = "simulado"
            return inf
    guardar(mem, ruta_mem)
    if not inf["piezas"]:
        inf["estado"] = "sin_novedades"
    elif any(not p.get("redes") for p in inf["piezas"]):
        inf["estado"] = "fallo"
    else:
        inf["estado"] = "ok"
    return inf


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--publicar", action="store_true")
    ap.add_argument("--ya", action="store_true", help="sin mirar la franja horaria")
    a = ap.parse_args()
    inf = corrida(a.publicar, forzar=a.ya)
    print(f"## Reel de FADA — {inf.get('estado')}\n")
    for pz in inf.get("piezas") or []:
        print(f"- [{pz.get('pieza')}] «{pz['titulo']}» ({pz['clave']}): {pz['duracion']} s, {pz['bloques']} escenas/cortes, "
              f"{pz.get('tramos', 0)} tramos de video, redes "
              f"{pz.get('redes', '—')} → {pz['carpeta']}")
    if inf.get("estado") == "fallo":
        sys.exit(1)


if __name__ == "__main__":
    main()
