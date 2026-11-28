# -*- coding: utf-8 -*-
"""MONITOREO DIARIO de informes económicos y agropecuarios → reels (28/11/2026, documento del editor «Prompt para
Claude: informes económicos y agropecuarios → reels participativos»).

Pasos separados (se puede repetir uno sin repetir todo):
  1. EXTRACCIÓN   informes/conectores.py — cada fuente de informes/fuentes.py, por RSS o por su sección HTML.
  2. REGISTRO     estado/informes_registro.json — URL canónica, id, hash del contenido, fechas (publicación y
                  consulta), institución, PDF, estado (inventario / nuevo / validado / descartado / en_cola) y si es
                  una ACTUALIZACIÓN de algo ya visto (mismo URL, contenido distinto). Sin duplicados.
  3. VALIDACIÓN   la ficha de agro/fada.py (`ficha`, con la institución): cada cifra tiene que estar en el informe,
                  las comparaciones no se dan vuelta, y la IA tiene las reglas del documento (% vs puntos, nominal vs
                  real, mensual/interanual, estimado vs observado, nada nacional como si fuera de Chivilcoy).
  4. SELECCIÓN    `puntaje`: alimentos, bolsillo, impuestos, carne, leche, empleo, comercios, costos del campo y
                  producción bonaerense primero; prioridad de la fuente; novedad; variedad frente a lo último. Hasta
                  INFORMES_POR_DIA (2). Si no hay nada que valga la pena: «sin novedades relevantes».
  5. GUION Y RENDER  el reel de texto (menos de 1 minuto, SIN voz: lo pidió el editor para estos reels) con el motor
                  de finde/video.py, y por cada pieza los ENTREGABLES: reel.mp4, portada.jpg, guion.md (textos en
                  pantalla), subtitulos.srt (los textos en pantalla con sus tiempos), texto.txt (descripción con la
                  fuente, el enlace original y 5 hashtags), datos.json (cada cifra con la página del PDF donde está).
  6. COLA         estado/informes_cola.json: las piezas listas (hasta 2 por día).
  7. PUBLICACIÓN  28/11/2026, el editor: «todas en diarioyradioagro, 1 por día, buscá un horario óptimo entre las 18 y
                  las 21» → UNA por día en @diarioyradioagro (IG + FB, sin colab) a las 20:05 (INFORMES_HORA), el hueco
                  que deja la grilla entre la noticia de las 19:40 y la de las 20:30 (agro/agenda.py). Sale la mejor
                  de la cola que no haya salido (de los últimos INFORMES_DIAS_COLA, 7); si su reel no está en disco
                  (lo armó otra corrida), se vuelve a armar. Con --publicar y AGRO_PUBLICAR=1 (workflow).

Primera corrida: INVENTARIO (todo lo que hay hoy queda registrado como «inventario», no como nuevo) y propone temas.

    python -m informes.monitor                 # la corrida del día (simula: no publica nada)
    python -m informes.monitor --publicar      # y publica la del día en agro (si es la hora y no salió otra)
    python -m informes.monitor --inventario    # solo el inventario y las propuestas
    python -m informes.monitor --url <link> --fuente iaraf   # arma el reel de un informe puntual
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

TZ_AR = timezone(timedelta(hours=-3))
RAIZ = Path(__file__).resolve().parent.parent
REGISTRO = RAIZ / "estado" / "informes_registro.json"
COLA = RAIZ / "estado" / "informes_cola.json"
SALIDA = RAIZ / "salida_informes"


def _var(n: str, d: str = "") -> str:
    return (os.environ.get(n) or d).strip()


def por_dia() -> int:
    try:
        return max(0, int(_var("INFORMES_POR_DIA", "2")))
    except ValueError:
        return 2


def puntaje_min() -> int:
    try:
        return int(_var("INFORMES_PUNTAJE_MIN", "18"))
    except ValueError:
        return 18


def _cargar(ruta: Path, vacio):
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return vacio


def _guardar(ruta: Path, dato) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(dato, ensure_ascii=False, indent=1, default=str), encoding="utf-8")


def _id(url: str) -> str:
    import hashlib
    return hashlib.sha1(url.encode()).hexdigest()[:14]


# ─────────────────────────────────────────────────────────────────────────────────────────────
# 4. Selección editorial
# ─────────────────────────────────────────────────────────────────────────────────────────────
def temas_de(texto: str) -> list:
    from finde import datos as DA
    from informes import fuentes as FU
    t = DA.plano(texto or "")
    return [k for k, palabras in FU.TEMAS.items() if any(p in t for p in palabras)]


def puntaje(item: dict, fuente: dict, recientes: list = (), hoy: date = None) -> tuple:
    """(puntos, temas, motivo). Temas del documento primero, prioridad de la fuente, novedad y variedad."""
    from informes import fuentes as FU
    hoy = hoy or date.today()
    texto = " ".join([item.get("titulo") or "", item.get("url") or "", (item.get("pagina") or "")[:1500],
                      (item.get("texto_pdf") or "")[:1500]])
    temas = temas_de(texto)
    puntos = sum(10 if t in FU.PRIORIDAD_TEMAS else 4 for t in temas[:4]) + fuente.get("prioridad", 5)
    motivo = [f"temas {temas}", f"fuente {fuente.get('prioridad', 5)}"]
    if item.get("fecha"):
        try:
            dias = (hoy - date.fromisoformat(item["fecha"])).days
            puntos += 6 if dias <= 3 else 2 if dias <= 10 else -10
            motivo.append(f"{dias} días")
        except ValueError:
            pass
    usados = [t for r in recientes for t in r.get("temas") or []]
    repetidos = [t for t in temas if usados.count(t) >= 2]
    if repetidos:
        puntos -= 6
        motivo.append(f"tema repetido {repetidos}")
    if not (item.get("texto_pdf") or len(item.get("pagina") or "") > 1500):
        puntos -= 8
        motivo.append("poco material")
    return puntos, temas, "; ".join(motivo)


# ─────────────────────────────────────────────────────────────────────────────────────────────
# 5. Entregables de cada reel
# ─────────────────────────────────────────────────────────────────────────────────────────────
def _txt_bloque(b: dict) -> str:
    from finde import video as V
    if b.get("grafica"):
        return f"[Gráfica] {b.get('titulo_grafica') or ''} — {b.get('texto') or ''}".strip(" —")
    if b.get("explica"):
        return f"{b.get('titulo')}: {b.get('texto')}"
    if b.get("filas"):
        return f"{b.get('titulo') or ''}: " + "; ".join(f"{e} {v}" for e, v in b["filas"])
    num = V.numero_txt(float(b["numero"]), int(b.get("dec") or 0)) if b.get("numero") is not None else ""
    return f"{b.get('volanta') or ''} · {num}{' ' + b['unidad'] if b.get('unidad') and b['unidad'] != '%' else b.get('unidad') or ''} {b.get('texto') or ''}".strip()


def textos_en_pantalla(f: dict, escenas: list) -> list:
    """[(desde, hasta, texto)] de cada escena del reel de texto (para el guion y el SRT)."""
    salida, bloques = [], list(f.get("bloques") or [])
    for nombre, t0, dur in escenas:
        if nombre == "gancho":
            texto = f.get("pregunta") or ""
        elif nombre == "opciones":
            texto = " / ".join(f.get("opciones") or [])
        elif nombre == "revelacion":
            r = f.get("respuesta") or {}
            texto = f"{f['opciones'][f['correcta']]} — {r.get('texto') or ''}" if f.get("opciones") else r.get("texto", "")
        elif nombre == "bloque":
            texto = _txt_bloque(bloques.pop(0)) if bloques else ""
        elif nombre == "cierre":
            texto = f"{f.get('cierre') or ''} Contanos en los comentarios."
        elif nombre == "placa":
            texto = "@diarioyradioagro" if f.get("placa") == "agro" else "@diarioyradio"
        else:
            texto = ""
        if texto:
            salida.append((t0, t0 + dur, texto))
    return salida


def _srt(lineas: list) -> str:
    def ts(x):
        h, r = divmod(x, 3600)
        m, s = divmod(r, 60)
        return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int(round((s - int(s)) * 1000)):03d}"
    return "\n".join(f"{i}\n{ts(a)} --> {ts(b)}\n{t}\n" for i, (a, b, t) in enumerate(lineas, 1))


def referencias(f: dict, pdf_bytes: bytes) -> list:
    """Cada cifra del reel con las PÁGINAS del PDF donde aparece (para verificarla contra el original)."""
    from agro import fada as F
    paginas = []
    if pdf_bytes:
        try:
            import io
            from pypdf import PdfReader
            paginas = [" ".join((p.extract_text() or "").split()) for p in PdfReader(io.BytesIO(pdf_bytes)).pages]
        except Exception:                            # noqa: BLE001
            paginas = []
    salida = []
    datos = [("respuesta", f.get("respuesta") or {})] + [("bloque", b) for b in f.get("bloques") or []]
    for tipo, b in datos:
        if b.get("numero") is None and not b.get("filas"):
            continue
        valores = [F._con_unidad(b["numero"], b.get("unidad"))] if b.get("numero") is not None else \
            [str(v) for _, v in b.get("filas") or []]
        pags = []
        for v in valores:
            for n in F.numeros(v):
                for i, txt in enumerate(paginas, 1):
                    if not F.numeros_ausentes([v], txt) and i not in pags:
                        pags.append(i)
                    elif any(abs(n - h) < 0.051 for h in F.numeros(txt)) and i not in pags:
                        pags.append(i)
        salida.append({"tipo": tipo, "volanta": b.get("volanta") or "", "valor": valores, "unidad": b.get("unidad"),
                       "texto": b.get("texto") or b.get("titulo") or "", "paginas_pdf": pags[:6]})
    return salida


def armar_reel(it: dict, fuente: dict, carpeta: Path, log=print, redactar=None, armar_video=None) -> dict:
    """VALIDACIÓN + GUION + RENDER + ENTREGABLES de un informe. {"error": …} si no pasa los controles."""
    from agro import fada as F
    from finde import video as V
    g = dict(it, slug=re.sub(r"[^a-z0-9]+", "-", (it.get("titulo") or it["url"]).lower())[:50].strip("-"),
             fecha=date.fromisoformat(it["fecha"]) if it.get("fecha") else None)
    corto = fuente["nombre"].split(" / ")[0].split(" · ")[0]
    f = F.ficha(g, redactar, log, institucion=fuente["nombre"], corto=corto)
    if f.get("error"):
        return {"error": f["error"]}
    f["clave"] = f"inf_{fuente['id']}_{_id(it['url'])}"
    if fuente.get("cuenta") == "diario":
        tags = [h for h in f.get("hashtags") or [] if h.lower() not in ("#agro", "#campo")]
        for h in ("#Chivilcoy", "#Economia", "#Noticias"):
            if len(tags) < 5 and h not in tags:
                tags.append(h)
        f.update(placa="diario", cuentas="@diarioyradio", marca=("Chivilcoy", "en datos"),
                 chip="ARGENTINA", hashtags=tags[:5])
    f.pop("bloques_todos", None)
    carpeta = Path(carpeta)
    reel = (armar_video or V.armar)(f, carpeta, log=log)
    escenas = reel.get("escenas") or []
    lineas = textos_en_pantalla(f, escenas)
    (carpeta / "subtitulos.srt").write_text(_srt(lineas), encoding="utf-8")
    guion = [f"# {f['titulo']}", "", f"Fuente: {fuente['nombre']} — {it['url']}",
             f"Archivo original: {it.get('pdf') or '—'}", f"Fecha del informe: {it.get('fecha') or 'sin fecha'}",
             "", "Sin locución (reel solo de lectura, como pidió el editor). Textos en pantalla:", ""]
    guion += [f"- {a:5.1f}-{b:5.1f} s  {t}" for a, b, t in lineas]
    (carpeta / "guion.md").write_text("\n".join(guion), encoding="utf-8")
    texto = F.caption(f) + f"\n\n🔗 Informe original: {it.get('pdf') or it['url']}"
    (carpeta / "texto.txt").write_text(texto, encoding="utf-8")
    datos = {"institucion": fuente["nombre"], "url": it["url"], "pdf": it.get("pdf"), "fecha": it.get("fecha"),
             "consultado": date.today().isoformat(), "hash": it.get("hash"),
             "cifras": referencias(f, it.get("pdf_bytes") or b"")}
    (carpeta / "datos.json").write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    (carpeta / "ficha.json").write_text(json.dumps(f, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    return {"clave": f["clave"], "titulo": f["titulo"], "carpeta": str(carpeta), "duracion": reel["duracion"],
            "archivo": reel["archivo"], "portada": reel["portada"], "cuenta": fuente.get("cuenta"),
            "ancho": reel.get("ancho", 1080), "alto": reel.get("alto", 1920), "fuente": fuente["id"],
            "pdf": it.get("pdf") or "", "fecha": it.get("fecha") or "",
            "cifras_sin_pagina": [c["valor"] for c in datos["cifras"] if not c["paginas_pdf"]] if it.get("pdf_bytes") else []}


# ─────────────────────────────────────────────────────────────────────────────────────────────
# La corrida del día
# ─────────────────────────────────────────────────────────────────────────────────────────────
def corrida(inventario_solo: bool = False, ahora: datetime = None, log=print, listar_fn=None, leer_fn=None,
            armar_fn=None, ruta_reg: Path = None, ruta_cola: Path = None) -> dict:
    from informes import conectores as C
    from informes import fuentes as FU
    ahora = ahora or datetime.now(TZ_AR)
    hoy = ahora.date()
    reg = _cargar(ruta_reg or REGISTRO, {"informes": {}, "fuentes": {}})
    cola = _cargar(ruta_cola or COLA, {"piezas": []})
    # La primera vez: inventario y propuestas, nada como «nuevo»; para que la publicación diaria arranque, solo entran
    # a la cola los informes de la última semana (nunca uno viejo como si fuera nuevo).
    primera = not reg["informes"]
    inf = {"cuando": ahora.isoformat(timespec="minutes"), "primera": primera, "fuentes": {}, "nuevos": [],
           "propuestas": [], "piezas": [], "estado": ""}
    candidatos = []
    for f in FU.FUENTES:
        estado_f = reg["fuentes"].setdefault(f["id"], {})
        try:
            items = (listar_fn or C.listar)(f)
            estado_f.update(ultima=ahora.isoformat(timespec="minutes"), ok=True, error="", items=len(items))
            inf["fuentes"][f["id"]] = f"{len(items)} en su sección"
        except Exception as e:                       # noqa: BLE001 — una fuente caída no frena a las demás
            estado_f.update(ultima=ahora.isoformat(timespec="minutes"), ok=False,
                            error=f"{type(e).__name__}: {str(e)[:160]}")
            inf["fuentes"][f["id"]] = f"ERROR {estado_f['error']}"
            log(f"   {f['nombre']}: {estado_f['error']}")
            continue
        for it in items:
            iid = _id(it["url"])
            previo = reg["informes"].get(iid)
            if previo:
                continue
            registro = {"url": it["url"], "fuente": f["id"], "institucion": f["nombre"], "titulo": it["titulo"],
                        "fecha": it.get("fecha") or "", "consultado": hoy.isoformat(),
                        "estado": "inventario" if primera else "nuevo"}
            reg["informes"][iid] = registro
            if not primera and not f.get("solo_registro"):
                inf["nuevos"].append(dict(registro, id=iid))
                candidatos.append((f, it, iid))
            elif primera and not f.get("solo_registro"):
                candidatos.append((f, it, iid))
    # Leer (con su PDF) y puntuar lo que puede ir. En el inventario: los 2 más nuevos de cada fuente.
    recientes = cola["piezas"][-6:]
    leidos = []
    por_fuente = {}
    for f, it, iid in candidatos:
        if primera and por_fuente.get(f["id"], 0) >= 2:
            continue
        por_fuente[f["id"]] = por_fuente.get(f["id"], 0) + 1
        try:
            full = (leer_fn or C.leer)(it)
        except Exception as e:                       # noqa: BLE001
            reg["informes"][iid].update(estado="error_lectura", error=f"{type(e).__name__}: {str(e)[:120]}")
            continue
        # ¿El mismo contenido ya estaba con otra URL? (otro sitio que reproduce el estudio): se agrupa.
        mismo = next((k for k, v in reg["informes"].items() if v.get("hash") == full.get("hash") and k != iid
                      and full.get("hash")), None)
        reg["informes"][iid].update(hash=full.get("hash"), pdf=full.get("pdf") or "",
                                    fecha=full.get("fecha") or reg["informes"][iid]["fecha"])
        if mismo:
            reg["informes"][iid].update(estado="duplicado", igual_a=mismo)
            continue
        pts, temas, motivo = puntaje(full, f, recientes, hoy)
        reg["informes"][iid].update(puntaje=pts, temas=temas, motivo=motivo)
        leidos.append((pts, f, full, iid, temas))
    leidos.sort(key=lambda x: -x[0])
    inf["propuestas"] = [{"institucion": f["nombre"], "titulo": it["titulo"], "url": it["url"], "pdf": it.get("pdf"),
                          "fecha": it.get("fecha"), "puntaje": p, "temas": t}
                         for p, f, it, _i, t in leidos[:6]]
    if inventario_solo:
        inf["estado"] = "inventario"
        _guardar(ruta_reg or REGISTRO, reg)
        return inf
    hechos = 0
    for p, f, it, iid, temas in leidos:
        if hechos >= por_dia():
            break
        if p < puntaje_min():
            break
        if primera and not (it.get("fecha") and (hoy - date.fromisoformat(it["fecha"])).days <= 7):
            continue
        carpeta = SALIDA / f"{hoy:%Y-%m-%d}_{f['id']}_{iid}"
        log(f"Informe: {f['nombre']} — «{it['titulo'][:70]}» ({p} puntos)")
        try:
            res = (armar_fn or armar_reel)(it, f, carpeta, log)
        except Exception as e:                       # noqa: BLE001
            res = {"error": f"{type(e).__name__}: {str(e)[:200]}"}
        if res.get("error"):
            reg["informes"][iid].update(estado="descartado", motivo_descarte=res["error"][:200])
            log(f"   descartado: {res['error']}")
            continue
        reg["informes"][iid]["estado"] = "en_cola"
        pieza = dict(res, id=iid, institucion=f["nombre"], url=it["url"], temas=temas, estado="lista",
                     creada=ahora.isoformat(timespec="minutes"))
        cola["piezas"].append(pieza)
        inf["piezas"].append(pieza)
        hechos += 1
    inf["estado"] = "ok" if inf["piezas"] else "sin novedades relevantes"
    cola["piezas"] = cola["piezas"][-200:]
    _guardar(ruta_reg or REGISTRO, reg)
    _guardar(ruta_cola or COLA, cola)
    return inf


# ─────────────────────────────────────────────────────────────────────────────────────────────
# 7. Publicación: una por día en @diarioyradioagro
# ─────────────────────────────────────────────────────────────────────────────────────────────
def hora_publicar() -> tuple:
    try:
        h, m = (int(x) for x in _var("INFORMES_HORA", "20:05").split(":"))
        return h, m
    except ValueError:
        return 20, 5


def dias_cola() -> int:
    try:
        return int(_var("INFORMES_DIAS_COLA", "7"))
    except ValueError:
        return 7


def elegir_de_la_cola(cola: dict, hoy: date) -> dict | None:
    """La mejor pieza lista de la cola: la más nueva de los últimos dias_cola() días (la cola ya está ordenada por
    puntaje dentro de cada día)."""
    limite = (hoy - timedelta(days=dias_cola())).isoformat()
    listas = [p for p in cola.get("piezas") or [] if p.get("estado") == "lista" and (p.get("creada") or "")[:10] >= limite]
    if not listas:
        return None
    dia = max((p["creada"] or "")[:10] for p in listas)
    return next(p for p in listas if (p["creada"] or "")[:10] == dia)


def publicar_del_dia(ahora: datetime = None, log=print, publicador=None, armar_fn=None, leer_fn=None,
                     ruta_cola: Path = None, forzar: bool = False, dormir=None) -> dict:
    """Publica UNA pieza de la cola en @diarioyradioagro, si es la hora (desde INFORMES_HORA, 50 minutos de margen) y
    hoy no salió otra. Anota en la cola ANTES de publicar (un reintento no la repite)."""
    from agro import fada as F
    from informes import conectores as C
    from informes import fuentes as FU
    ahora = ahora or datetime.now(TZ_AR)
    cola = _cargar(ruta_cola or COLA, {"piezas": []})
    hoy = ahora.date().isoformat()
    if any((p.get("publicada") or "")[:10] == hoy for p in cola["piezas"]):
        return {"estado": "ya_salio_hoy"}
    h, m = hora_publicar()
    desde = ahora.replace(hour=h, minute=m, second=0, microsecond=0)
    if not forzar and not (desde - timedelta(minutes=45) <= ahora <= desde + timedelta(minutes=50)):
        return {"estado": "fuera_de_hora", "hora": f"{h:02d}:{m:02d}"}
    p = elegir_de_la_cola(cola, ahora.date())
    if p and not forzar and ahora < desde:          # la corrida arranca 19:30 para armar; sale a las 20:05 justas
        log(f"   espero hasta las {h:02d}:{m:02d} para publicar…")
        (dormir or __import__("time").sleep)((desde - ahora).total_seconds())
    if not p:
        return {"estado": "cola_vacia"}
    ficha_ = Path(p.get("carpeta") or "") / "ficha.json"
    if not (Path(p.get("archivo") or "").is_file() and ficha_.is_file()):
        log(f"   el reel de «{p['titulo']}» no está en disco: lo vuelvo a armar")
        fu = FU.por_id(p["fuente"])
        it = (leer_fn or C.leer)({"url": p["url"], "titulo": p.get("titulo") or "", "fecha": p.get("fecha") or ""})
        res = (armar_fn or armar_reel)(it, fu, SALIDA / f"{hoy}_{fu['id']}_{p['id']}", log)
        if res.get("error"):
            p.update(estado="descartada", motivo=res["error"][:200])
            _guardar(ruta_cola or COLA, cola)
            return {"estado": "descartada", "motivo": res["error"]}
        p.update({k: v for k, v in res.items() if k in ("carpeta", "archivo", "portada", "duracion", "titulo")})
        ficha_ = Path(p["carpeta"]) / "ficha.json"
    f = json.loads(ficha_.read_text(encoding="utf-8"))
    reel = {"archivo": p["archivo"], "portada": p["portada"], "duracion": p["duracion"],
            "ancho": p.get("ancho", 1080), "alto": p.get("alto", 1920)}
    p.update(estado="publicando", publicada=ahora.isoformat(timespec="minutes"))
    _guardar(ruta_cola or COLA, cola)
    res = (publicador or F.publicar)(F.pieza(f, reel, ahora), log=log)
    ok = [r for r in ("instagram", "facebook") if isinstance(res.get(r), dict) and res[r].get("id")]
    p.update(estado="publicada" if ok else "fallo", redes=ok,
             resultado={k: v for k, v in res.items() if k != "portada_url"})
    _guardar(ruta_cola or COLA, cola)
    return {"estado": "ok" if ok else "fallo", "titulo": p["titulo"], "institucion": p.get("institucion"), "redes": ok}


def informe(inf: dict) -> str:
    l = [f"## Informes del día — {inf['cuando']} ({'primera corrida: inventario' if inf['primera'] else inf['estado']})",
         "", "### Fuentes"]
    l += [f"- {k}: {v}" for k, v in inf["fuentes"].items()]
    if inf.get("nuevos"):
        l += ["", "### Nuevos"] + [f"- {n['institucion']}: {n['titulo']} — {n['url']}" for n in inf["nuevos"]]
    if inf.get("propuestas"):
        l += ["", "### Propuestas de reels"]
        l += [f"- ({p['puntaje']}) {p['institucion']}: «{p['titulo']}» {p.get('fecha') or ''} — {p['url']}"
              + (f" (PDF: {p['pdf']})" if p.get("pdf") else "") + f" — temas {p['temas']}" for p in inf["propuestas"]]
    if inf.get("piezas"):
        l += ["", "### Reels en la cola"] + [f"- «{p['titulo']}» ({p['institucion']}): {p['duracion']} s → {p['carpeta']}"
                                              for p in inf["piezas"]]
    return "\n".join(l)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--inventario", action="store_true")
    ap.add_argument("--url", default="")
    ap.add_argument("--fuente", default="")
    ap.add_argument("--publicar", action="store_true", help="publica la del día en agro (si es la hora)")
    ap.add_argument("--ya", action="store_true", help="sin mirar la hora")
    a = ap.parse_args()
    if a.url:
        from informes import conectores as C
        from informes import fuentes as FU
        f = FU.por_id(a.fuente)
        it = C.leer({"url": C.canonica(a.url), "titulo": "", "fecha": ""})
        carpeta = SALIDA / f"{date.today():%Y-%m-%d}_{f['id']}_{_id(it['url'])}"
        print(json.dumps(armar_reel(it, f, carpeta), ensure_ascii=False, indent=1))
        return
    inf = corrida(inventario_solo=a.inventario)
    print(informe(inf))
    if a.publicar and not a.inventario:
        pub = publicar_del_dia(forzar=a.ya)
        print(f"\n### Publicación del día en @diarioyradioagro: {pub.get('estado')}"
              + (f" — «{pub.get('titulo')}» ({pub.get('institucion')}) en {pub.get('redes')}" if pub.get("titulo") else ""))
        if pub.get("estado") == "fallo":
            sys.exit(1)


if __name__ == "__main__":
    main()
