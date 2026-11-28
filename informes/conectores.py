# -*- coding: utf-8 -*-
"""EXTRACCIÓN: los conectores de cada fuente (informes/fuentes.py). Cada uno es independiente: si una fuente falla, se
anota el error y se sigue con las demás.

  listar(fuente) → [{"url", "titulo", "fecha"}] lo que hay hoy en su sección (RSS o HTML), los más nuevos primero.
  leer(item)     → el item con el texto de la página, el PDF (si hay) y el texto del PDF.

Caché del día en estado/informes_cache/ (no se baja dos veces lo mismo en la misma corrida) y reintentos moderados.
"""
from __future__ import annotations

import hashlib
import html
import re
import time
from datetime import date
from email.utils import parsedate_to_datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CACHE = RAIZ / "salida_informes" / "cache"
UA = {"User-Agent": "Mozilla/5.0 (compatible; DiarioLaCampana-informes/1.0; +https://www.xn--diariolacampaa-2nb.com.ar)"}
LISTA_MAX = 15


def _get(url: str, binario: bool = False, intentos: int = 2):
    import httpx
    ultimo = None
    for i in range(intentos):
        try:
            r = httpx.get(url, headers=UA, timeout=60, follow_redirects=True)
            r.raise_for_status()
            return r.content if binario else r.content.decode(r.encoding or "utf-8", "replace").lstrip("﻿")
        except Exception as e:                       # noqa: BLE001
            ultimo = e
            time.sleep(3 * (i + 1))
    raise ultimo


def _cache(url: str, binario: bool = False, get=None):
    """Lo bajado hoy queda en disco: dos corridas del mismo día no lo piden de nuevo."""
    CACHE.mkdir(parents=True, exist_ok=True)
    ruta = CACHE / f"{date.today():%Y%m%d}_{hashlib.sha1(url.encode()).hexdigest()[:16]}{'.bin' if binario else '.txt'}"
    if ruta.exists():
        return ruta.read_bytes() if binario else ruta.read_text(encoding="utf-8")
    dato = (get or _get)(url, binario) if get is None else get(url)
    if binario:
        ruta.write_bytes(dato)
    else:
        ruta.write_text(dato, encoding="utf-8")
    return dato


def canonica(url: str) -> str:
    """URL canónica: sin #, sin parámetros de seguimiento, sin barra final."""
    u = html.unescape(url).split("#")[0]
    u = re.sub(r"[?&](utm_[^=&]+|fbclid|gclid)=[^&]*", "", u).rstrip("?&")
    return u.rstrip("/")


def _plano(crudo: str) -> str:
    sin = re.sub(r"<script.*?</script>|<style.*?</style>|<nav.*?</nav>|<footer.*?</footer>", " ", crudo, flags=re.S | re.I)
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", sin)).split())


def _titulo_de_slug(url: str) -> str:
    slug = url.rstrip("/").split("/")[-1]
    slug = re.sub(r"\.(html?|pdf)$", "", slug, flags=re.I)
    slug = re.sub(r"^\d+-|-n?\d{5,}$", "", slug)
    return html.unescape(slug.replace("%20", " ").replace("-", " ").replace("_", " ")).strip().capitalize()


def listar_rss(f: dict, get=None) -> list:
    crudo = (get or _get)(f["rss"])
    salida = []
    for item in re.findall(r"<item>(.*?)</item>", crudo, re.S)[:LISTA_MAX * 2]:
        link = re.search(r"<link>(.*?)</link>", item, re.S)
        tit = re.search(r"<title>(.*?)</title>", item, re.S)
        fec = re.search(r"<pubDate>(.*?)</pubDate>", item, re.S)
        if not link:
            continue
        url = canonica(link.group(1).strip())
        if f.get("filtro") and not any(k in url.lower() or k in (tit.group(1).lower() if tit else "")
                                       for k in f["filtro"]):
            continue
        try:
            fecha = parsedate_to_datetime(fec.group(1).strip()).date().isoformat() if fec else ""
        except (TypeError, ValueError):
            fecha = ""
        titulo = html.unescape(re.sub(r"<!\[CDATA\[|\]\]>", "", tit.group(1))).strip() if tit else _titulo_de_slug(url)
        salida.append({"url": url, "titulo": titulo, "fecha": fecha})
    return salida[:LISTA_MAX]


def listar_html(f: dict, get=None) -> list:
    crudo = (get or _get)(f["html"])
    salida, vistos = [], set()
    for m in re.finditer(f["patron"], crudo, re.I):
        url = m.group(1)
        if url.startswith("/"):
            url = f.get("base", "") + url
        elif not url.startswith("http"):
            url = (f.get("base") or f["html"].rstrip("/")) + "/" + url
        url = canonica(url)
        if url in vistos:
            continue
        vistos.add(url)
        if f.get("filtro") and not any(k in url.lower() for k in f["filtro"]):
            continue
        # El texto del enlace, si lo hay, es mejor título que el slug.
        a = crudo[m.end(): m.end() + 400]
        texto = _plano(a.split("</a>")[0].split(">", 1)[-1]) if "</a>" in a else ""
        salida.append({"url": url, "titulo": texto[:160] if len(texto) > 15 else _titulo_de_slug(url), "fecha": ""})
    return salida[:LISTA_MAX]


def listar(f: dict, get=None) -> list:
    """Lo que hay hoy en la sección de la fuente. Lanza si la fuente está caída (quien llama lo anota)."""
    if f.get("pendiente"):
        raise RuntimeError(f"pendiente: {f['pendiente']}")
    if f.get("rss"):
        return listar_rss(f, get)
    return listar_html(f, get)


FECHA_TXT = r"(\d{1,2})\s+de\s+(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|setiembre|octubre|noviembre|diciembre)\s+(?:de\s+)?(\d{4})"
MESES = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7, "agosto": 8,
         "septiembre": 9, "setiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}


def fecha_en(texto: str) -> str:
    """La primera fecha «25 de noviembre de 2026» o «25/11/2026» del texto (ISO) o ""."""
    m = re.search(FECHA_TXT, (texto or "").lower())
    if m:
        try:
            return date(int(m.group(3)), MESES[m.group(2)], int(m.group(1))).isoformat()
        except ValueError:
            pass
    m = re.search(r"\b(\d{1,2})/(\d{1,2})/(20\d{2})\b", texto or "")
    if m:
        try:
            return date(int(m.group(3)), int(m.group(2)), int(m.group(1))).isoformat()
        except ValueError:
            pass
    return ""


def leer(item: dict, get=None, get_bin=None) -> dict:
    """El texto de la página (o del PDF, si el item ES un PDF), los PDF que enlaza y el texto del primero."""
    from agro import fada as F
    it = dict(item)
    url = it["url"]
    if url.lower().endswith(".pdf"):
        datos = F.bajar_pdf(url, get_bin)
        it.update(pagina="", pdf=url, pdf_bytes=datos)
    else:
        crudo = (get or (lambda u: _cache(u)))(url)
        # La nota, no el menú: lo que está dentro de <article> (o del bloque de contenido) si lo hay.
        cuerpo = (re.search(r"<article\b.*?</article>", crudo, re.S | re.I)
                  or re.search(r'<div[^>]+class="[^"]*(?:entry-content|post-content|article-body|contenido)[^"]*"'
                               r'.*?</div>\s*</div>', crudo, re.S | re.I))
        plano = _plano(cuerpo.group(0)) if cuerpo and len(_plano(cuerpo.group(0))) > 600 else _plano(crudo)
        t = re.search(r"<title>(.*?)</title>", crudo, re.S | re.I)
        if t and len(html.unescape(t.group(1)).strip()) > 10:
            tit = html.unescape(t.group(1)).split("|")[0].split(" – ")[0].strip()
            partes = tit.rsplit(" - ", 1)                # «… - IDESA»: el nombre del sitio al final, afuera
            it["titulo"] = (partes[0] if len(partes) == 2 and len(partes[1]) <= 30 else tit)[:160]
        pdfs = []
        for p in re.findall(r'href="([^"]+\.pdf[^"]*)"', crudo, re.I):
            p = html.unescape(p)
            if p.startswith("/"):
                p = re.match(r"https?://[^/]+", url).group(0) + p
            if p.startswith("http") and p not in pdfs:
                pdfs.append(p)
        drive = re.search(r"https://drive\.google\.com/file/d/([\w-]+)", crudo)
        if drive:
            pdfs.insert(0, f"https://drive.google.com/uc?export=download&id={drive.group(1)}")
        it.update(pagina=plano[:12000], pdf=pdfs[0] if pdfs else "", pdfs=pdfs[:5])
        it["pdf_bytes"] = F.bajar_pdf(it["pdf"], get_bin) if it["pdf"] else b""
    texto_pdf = F.texto_de_pdf(it["pdf_bytes"])
    it["texto_pdf_largo"] = texto_pdf[:F.LARGO_MAX]
    it["texto_pdf"] = F._desde_resumen(texto_pdf)[:F.MATERIAL_MAX] if texto_pdf else ""
    it["fecha"] = it.get("fecha") or fecha_en(it.get("pagina", "")[:3000]) or fecha_en(texto_pdf[:4000])
    it["material"] = "\n\n".join(p for p in (f"INFORME: {it['titulo']} ({it.get('fecha') or 'sin fecha'})",
                                              it.get("pagina", "")[:9000],
                                              "INFORME (PDF):\n" + it["texto_pdf"] if it["texto_pdf"] else "") if p)
    it["hash"] = hashlib.sha1(" ".join((it.get("texto_pdf") or it.get("pagina") or "").split())[:20000]
                              .encode()).hexdigest()[:20]
    return it
