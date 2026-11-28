# -*- coding: utf-8 -*-
"""Las GRÁFICAS de los informes de FADA (28/11/2026, pedido del editor).

«Si te fijás, también hay archivos de gráficas que las podés usar si tienen relación con los videos, lo mismo si hay
gráficos en los PDF adjuntos… también podés armar otros reels en base a los PDF con sus gráficas».

De dónde salen:
  1. El paquete de prensa (la carpeta pública de Drive de «Descargá gacetilla, informe, gráficas y videos»): las
     imágenes (.jpg/.png) de la carpeta «Gráficas» (o de la raíz). Son placas de FADA hechas para difundir.
  2. El PDF del informe (el de la página o, si la página no lo enlaza, el de la carpeta): las páginas con gráficos se
     dibujan (PyMuPDF), Gemini MIRA cada página y marca dónde está cada gráfico (caja 0-1000) y se recortan.

De cada gráfica, Gemini (mirándola) anota de qué trata, qué números muestra y sus PARTES (con su caja), para que los
reels puedan enmarcar en naranja la parte de la que se habla. Las gráficas son de FADA y se muestran enteras, sin
tocar; lo que el reel escribe encima se controla contra el texto del informe (agro/fada.py).
"""
from __future__ import annotations

import io
import re
from pathlib import Path

GRAFICAS_MAX = 12              # del paquete
PAGINAS_PDF_MAX = 18           # páginas del PDF que se miran (las primeras con gráficos, antes de anexos/metodología)
RECORTES_MAX = 14              # gráficos recortados del PDF
POR_LLAMADA = 4                # imágenes por llamada a Gemini (con más, el JSON a veces llegaba cortado)
LADO_IA = 1000                 # lado mayor de lo que se le manda a Gemini


def _ia_imagenes(sistema: str, texto: str, imagenes: list, max_tokens: int = 6000) -> dict:
    """Gemini mirando imágenes; un segundo intento si falla (28/11/2026: un lote entero de páginas se perdía)."""
    from reels import ia as IA
    error = None
    for _ in range(2):
        try:
            crudo, _d = IA.redactar_gemini(sistema, texto, max_tokens=max_tokens, imagenes=imagenes)
            return IA._parsear(crudo)
        except Exception as e:                       # noqa: BLE001
            error = e
    raise error


def _jpg(im, lado: int = LADO_IA) -> bytes:
    from PIL import Image
    im = im.convert("RGB")
    esc = min(1.0, lado / max(im.size))
    if esc < 1:
        im = im.resize((round(im.width * esc), round(im.height * esc)), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "JPEG", quality=85)
    return b.getvalue()


# ─────────────────────────────────────────────────────────────────────────────────────────────
# El paquete
# ─────────────────────────────────────────────────────────────────────────────────────────────
def del_paquete(url: str, listar=None, final_url=None) -> dict:
    """{"imagenes": [{"id", "nombre"}], "pdf": id o ""} de la carpeta del paquete (y sus subcarpetas de gráficas)."""
    from agro import fada_videos as FV
    raiz = FV.carpeta_de(url, final_url)
    salida = {"imagenes": [], "pdf": ""}
    if not raiz:
        return salida
    listar = listar or FV.listar_carpeta
    pendientes = [(raiz, 0)]
    while pendientes:
        id_, nivel = pendientes.pop(0)
        for e in listar(id_):
            n = e["nombre"]
            if e["carpeta"]:
                if nivel < 2 and re.search(r"gr[aá]fic|infogr|imag|placa", n, re.I):
                    pendientes.append((e["id"], nivel + 1))
            elif re.search(r"\.(jpe?g|png)$", n, re.I):
                if not re.search(r"logo|firma", n, re.I):
                    salida["imagenes"].append(e)
            elif n.lower().endswith(".pdf") and nivel == 0 and (not salida["pdf"] or "informe" in n.lower()):
                salida["pdf"] = e["id"]
    salida["imagenes"] = salida["imagenes"][:GRAFICAS_MAX]
    return salida


def bajar(id_: str, destino: Path) -> Path:
    import httpx
    destino.parent.mkdir(parents=True, exist_ok=True)
    r = httpx.get(f"https://drive.usercontent.google.com/download?id={id_}&export=download&confirm=t",
                  follow_redirects=True, timeout=180)
    r.raise_for_status()
    destino.write_bytes(r.content)
    return destino


# ─────────────────────────────────────────────────────────────────────────────────────────────
# El PDF
# ─────────────────────────────────────────────────────────────────────────────────────────────
def paginas_con_graficos(datos: bytes) -> list:
    """Los números de página (desde 0) que parecen tener un gráfico: «Fuente:» y dibujos o imágenes; se corta en los
    anexos y la metodología (tablas y notas que no sirven en un reel)."""
    import pymupdf
    doc = pymupdf.open(stream=datos, filetype="pdf")
    salida = []
    for i, p in enumerate(doc):
        if i < 2:
            continue                                  # la tapa y el índice
        texto = p.get_text()
        if re.match(r"\s*(Metodolog|Anexo)", texto):
            break
        dibujos = len(p.get_drawings()) if len(texto) < 6000 else 0
        if re.search(r"Fuente", texto) and (dibujos > 25 or p.get_images()):
            salida.append(i)
        if len(salida) >= PAGINAS_PDF_MAX:
            break
    return salida


SISTEMA_PDF = """Te paso páginas de un informe de la Fundación FADA. En cada página, encontrá los GRÁFICOS (de barras,
torta, líneas, mapas, infografías con cifras). No cuentan: tablas de puro texto, párrafos, logos, fotos sin datos.
Para cada gráfico devolvé su caja en coordenadas 0-1000 de ESA página [ymin, xmin, ymax, xmax], que INCLUYA su título
y su fuente, y decí si se puede leer en un celular (letras grandes, pocos elementos).
Devolvé SOLO este JSON: {"graficos": [{"pagina": 0, "caja": [ymin, xmin, ymax, xmax], "titulo": "el título del
gráfico", "legible": true}]}  («pagina» es el número de imagen que te paso, desde 0)."""


def recortes_pdf(datos: bytes, carpeta: Path, log=print, ia=None) -> list:
    """Los gráficos del PDF recortados como JPG: [{"ruta", "titulo", "origen"}]."""
    import pymupdf
    from PIL import Image
    ia = ia or _ia_imagenes
    paginas = paginas_con_graficos(datos)
    if not paginas:
        return []
    doc = pymupdf.open(stream=datos, filetype="pdf")
    salida = []
    for lote in range(0, len(paginas), POR_LLAMADA):
        nums = paginas[lote: lote + POR_LLAMADA]
        imgs = {}
        for n in nums:
            pix = doc[n].get_pixmap(dpi=200)
            imgs[n] = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        try:
            j = ia(SISTEMA_PDF, f"{len(nums)} páginas.", [("image/jpeg", _jpg(imgs[n])) for n in nums])
        except Exception as e:                       # noqa: BLE001 — sin los del PDF, con los del paquete
            log(f"   gráficas del PDF: la IA no respondió ({type(e).__name__})")
            continue
        for gr in j.get("graficos") or []:
            try:
                n = nums[int(gr["pagina"])]
                y0, x0, y1, x1 = (max(0.0, min(1.0, float(v) / 1000)) for v in gr["caja"])
            except (KeyError, TypeError, ValueError, IndexError):
                continue
            if not gr.get("legible", True) or (x1 - x0) < 0.3 or (y1 - y0) < 0.12:
                continue
            im = imgs[n]
            mx, my = 0.035, 0.02                     # Gemini marca justo: la leyenda y los rótulos quedaban cortados
            caja = (round(max(0, x0 - mx) * im.width), round(max(0, y0 - my) * im.height),
                    round(min(1, x1 + mx) * im.width), round(min(1, y1 + my) * im.height))
            ruta = Path(carpeta) / f"pdf_p{n + 1}_{len(salida)}.jpg"
            ruta.parent.mkdir(parents=True, exist_ok=True)
            im.crop(caja).save(ruta, "JPEG", quality=92)
            salida.append({"ruta": str(ruta), "titulo": str(gr.get("titulo") or "")[:90], "origen": f"PDF p. {n + 1}"})
            if len(salida) >= RECORTES_MAX:
                return salida
    return salida


# ─────────────────────────────────────────────────────────────────────────────────────────────
# Qué muestra cada una
# ─────────────────────────────────────────────────────────────────────────────────────────────
SISTEMA_DESCRIBIR = """Te paso gráficas de un informe de la Fundación FADA (numeradas desde 0, en orden). MIRÁ cada una
y anotá, SOLO con lo que se ve:
- "titulo": el título que tiene (o uno corto que la describa);
- "tema": de qué trata, en una oración;
- "numeros": las cifras más importantes que muestra, TAL CUAL están escritas («4,3 millones», «22,8%», «519 mil»);
- "partes": hasta 6 partes que se pueden señalar (un sector, una barra, un recuadro con cifra), con su caja en
  coordenadas 0-1000 de ESA imagen [ymin, xmin, ymax, xmax] y una etiqueta corta («Bovina 519 mil»); la caja
  abarca la CIFRA y su RÓTULO juntos (no solo el ícono);
- "densidad": 1 (una cifra grande), 2 (varias) o 3 (muy cargada, lleva tiempo leerla);
- "sirve": false si es un logo, una foto sin datos, una ficha técnica o algo ilegible en un celular.
Devolvé SOLO este JSON: {"graficas": [{"n": 0, "titulo": "", "tema": "", "numeros": [""], "partes": [{"etiqueta":
"", "caja": [0, 0, 0, 0]}], "densidad": 2, "sirve": true}]}"""


def describir(graficas: list, log=print, ia=None) -> list:
    """Completa cada gráfica con titulo, tema, numeros, partes y densidad (las que no sirven se sacan)."""
    from PIL import Image
    ia = ia or _ia_imagenes
    salida = []
    for lote in range(0, len(graficas), POR_LLAMADA):
        grupo = graficas[lote: lote + POR_LLAMADA]
        try:
            j = ia(SISTEMA_DESCRIBIR, f"{len(grupo)} gráficas.",
                   [("image/jpeg", _jpg(Image.open(g["ruta"]))) for g in grupo])
        except Exception as e:                       # noqa: BLE001
            log(f"   gráficas: la IA no las describió ({type(e).__name__})")
            continue
        for d in j.get("graficas") or []:
            try:
                g = grupo[int(d.get("n"))]
            except (TypeError, ValueError, IndexError):
                continue
            if d.get("sirve") is False:
                log(f"   gráfica afuera (no sirve): {Path(g['ruta']).name}")
                continue
            partes = []
            for p in d.get("partes") or []:
                try:
                    caja = [round(float(v)) for v in p["caja"]][:4]
                except (KeyError, TypeError, ValueError):
                    continue
                if len(caja) == 4 and str(p.get("etiqueta") or "").strip():
                    partes.append({"etiqueta": str(p["etiqueta"]).strip()[:50], "caja": caja})
            try:
                densidad = max(1, min(3, int(d.get("densidad") or 2)))
            except (TypeError, ValueError):
                densidad = 2
            salida.append(dict(g, titulo=str(d.get("titulo") or g.get("titulo") or "")[:90],
                               tema=str(d.get("tema") or "")[:200],
                               numeros=[str(x)[:30] for x in (d.get("numeros") or [])][:8],
                               partes=partes[:6], densidad=densidad))
    for i, g in enumerate(salida):
        g["id"] = f"g{i}"
    return salida


def juntar(g: dict, carpeta: Path, log=print, ia=None, bajar_fn=None, paquete_fn=None) -> list:
    """Todas las gráficas del informe (paquete + PDF), descriptas y con id «g0», «g1»… También deja en `g` el PDF de
    la carpeta si la página no tenía uno (g["pdf"])."""
    carpeta = Path(carpeta) / "graficas"
    graficas = []
    if g.get("paquete"):
        try:
            paq = (paquete_fn or del_paquete)(g["paquete"])
        except Exception as e:                       # noqa: BLE001
            log(f"   gráficas: no pude listar el paquete ({type(e).__name__})")
            paq = {"imagenes": [], "pdf": ""}
        if paq.get("pdf") and not g.get("pdf"):
            g["pdf"] = f"https://drive.usercontent.google.com/download?id={paq['pdf']}&export=download&confirm=t"
            log("   el PDF del informe sale de la carpeta del paquete")
        for e in paq["imagenes"]:
            try:
                ruta = (bajar_fn or bajar)(e["id"], carpeta / f"paq_{len(graficas)}{Path(e['nombre']).suffix.lower()}")
            except Exception as ex:                  # noqa: BLE001
                log(f"   gráfica {e['nombre']}: {type(ex).__name__}")
                continue
            graficas.append({"ruta": str(ruta), "titulo": Path(e["nombre"]).stem[:90], "origen": "paquete de prensa"})
    if g.get("pdf_bytes"):
        try:
            graficas += recortes_pdf(g["pdf_bytes"], carpeta, log, ia)
        except Exception as e:                       # noqa: BLE001
            log(f"   gráficas del PDF: {type(e).__name__}: {str(e)[:120]}")
    if not graficas:
        return []
    salida = describir(graficas, log, ia)
    log(f"   gráficas: {len(salida)} ({sum(1 for x in salida if x['origen'] == 'paquete de prensa')} del paquete, "
        f"{sum(1 for x in salida if x['origen'].startswith('PDF'))} del PDF)")
    return salida


def para_la_ia(graficas: list, usadas=()) -> str:
    """La lista de gráficas para los pedidos a la IA."""
    lineas = []
    for x in graficas:
        partes = "; ".join(p["etiqueta"] for p in x.get("partes") or [])
        ya = " (YA USADA en otro reel: evitala salvo que sea justo la de lo que se dice)" if x["id"] in usadas else ""
        lineas.append(f"[{x['id']}] {x['titulo']} — {x.get('tema') or ''} Cifras: {', '.join(x.get('numeros') or [])}."
                      f" Partes: {partes or '—'}. Densidad {x.get('densidad', 2)}. ({x['origen']}){ya}")
    return "\n".join(lineas)


def foco_de(grafica: dict, etiqueta: str):
    """La caja de la parte con esa etiqueta (o None)."""
    if not etiqueta:
        return None
    from finde import datos as DA
    e = DA.plano(etiqueta)
    for p in grafica.get("partes") or []:
        if DA.plano(p["etiqueta"]) == e:
            return p["caja"]
    for p in grafica.get("partes") or []:
        if e in DA.plano(p["etiqueta"]) or DA.plano(p["etiqueta"]) in e:
            return p["caja"]
    return None
