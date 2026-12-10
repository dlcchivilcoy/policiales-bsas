# -*- coding: utf-8 -*-
"""ALERTA ROJA EN CHIVILCOY → REEL EN @diarioyradio (10/12/2026).

Pedido del editor, con el informe de métricas del 30/11 al 6/12 (en Instagram del diario el clima en reel rindió casi
5 veces lo normal): «fijate de hacer uno cuando haya alerta roja».

La vigía del tiempo de agro (agro/reel_tiempo.py, cada hora de 6 a 22) ya lee las alertas del SMN que tocan la zona
(agro/mercado.alertas, avisos CAP oficiales). Cuando hay una ROJA que incluye a Chivilcoy, esto arma un reel con la
estética del DIARIO (reels/reel_bot, la misma placa y placa final que los demás reels de @diarioyradio): una placa
roja «ALERTA ROJA» con el fenómeno y desde/hasta cuándo, y en el texto qué hacer. Sale como reel normal (al feed) en
Instagram y Facebook de @diarioyradio, UNA vez por alerta (evento + inicio). Sin IA.

ALERTA_ROJA_REEL=0 lo apaga; ALERTA_ROJA_NIVELES="roja,naranja" lo amplía (de fábrica solo roja).
"""
from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

from PIL import Image, ImageDraw

TZ_AR = timezone(timedelta(hours=-3))
WHATSAPP = "2346-533450"                      # el del bot del diario (corresponsales)
ROJO = (198, 32, 38)
ROJO_OSCURO = (120, 14, 18)
BLANCO = (255, 255, 255)
DIAS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")

# Qué hacer, según el fenómeno (recomendaciones generales del SMN y Defensa Civil para alertas rojas).
CONSEJOS = (
    ("tormenta", "Quedate bajo techo y lejos de ventanas; no te refugies bajo árboles; desenchufá los aparatos "
                 "eléctricos; asegurá lo que el viento pueda volar y no circules si no es necesario."),
    ("lluvia", "No circules por calles anegadas, no cruces arroyos ni zanjas, despejá desagües y canaletas y "
               "tené a mano linterna y cargador."),
    ("viento", "Asegurá techos, carteles y objetos sueltos; alejate de árboles, postes y cables; no estaciones "
               "debajo de árboles."),
    ("calor", "Tomá agua aunque no tengas sed, evitá el sol de 10 a 17, no hagas esfuerzo físico y cuidá a chicos, "
              "mayores y mascotas."),
    ("nieve", "Evitá viajar, abrigate en capas y ventilá los ambientes con estufas encendidas."),
)
CONSEJO_GENERAL = "Seguí las indicaciones de Defensa Civil y evitá salir si no es necesario."


def activo() -> bool:
    return (os.environ.get("ALERTA_ROJA_REEL") or "1").strip() != "0"


def niveles() -> set:
    return {x.strip().lower() for x in (os.environ.get("ALERTA_ROJA_NIVELES") or "roja").split(",") if x.strip()}


def de_chivilcoy(alertas: list) -> dict | None:
    """La primera alerta del nivel pedido (roja) que incluye a Chivilcoy, o None."""
    for a in alertas or []:
        if (a.get("nivel") or "").lower() in niveles() and "Chivilcoy" in (a.get("lugares") or []):
            return a
    return None


def clave(a: dict) -> str:
    return f"{a.get('evento')}|{a.get('nivel')}|{a.get('desde')}"


def consejo(evento: str) -> str:
    e = (evento or "").lower()
    for k, c in CONSEJOS:
        if k in e:
            return c
    return CONSEJO_GENERAL


def _cuando(iso: str) -> str:
    try:
        t = datetime.fromisoformat(iso).astimezone(TZ_AR)
    except (TypeError, ValueError):
        return ""
    return f"el {DIAS[t.weekday()]} {t.day} a las {t.hour} h" + (f" {t.minute:02d}" if t.minute else "")


def vigencia(a: dict) -> str:
    desde, hasta = _cuando(a.get("desde")), _cuando(a.get("hasta"))
    if desde and hasta:
        return f"desde {desde} hasta {hasta}"
    return f"desde {desde}" if desde else (f"hasta {hasta}" if hasta else "")


def evento_corto(a: dict) -> str:
    return " ".join((a.get("evento") or "fenómenos severos").split()).lower()


def placa(a: dict, destino: Path) -> Path:
    """La imagen del reel (1080x1350): roja, «ALERTA ROJA», el fenómeno, Chivilcoy y la vigencia."""
    from nacionales import placa as P
    from reels import portada as POR
    W, H = 1080, 1350
    img = Image.new("RGB", (W, H), ROJO)
    d = ImageDraw.Draw(img)
    for y in range(H):                                  # un degradé al rojo oscuro abajo
        k = y / H
        d.line((0, y, W, y), fill=tuple(round(ROJO[i] * (1 - k * 0.55) + ROJO_OSCURO[i] * k * 0.55) for i in range(3)))
    POR._marca(img, 72, 72, 54, BLANCO, iso_blanco=True)
    # El triángulo de advertencia dibujado (el «⚠» no está en todas las fuentes).
    d.polygon([(72, 380), (162, 230), (252, 380)], fill=BLANCO)
    d.text((162, 335), "!", font=P.fuente(110, 900), fill=ROJO, anchor="mm")
    fa, la, lha = P._encajar(d, "ALERTA ROJA", W - 144, 300, 190, 110, 900, 1.0, 2)
    y = 420
    for ln in la:
        d.text((72, y), ln, font=fa, fill=BLANCO)
        y += lha
    fe, le, lhe = P._encajar(d, f"por {evento_corto(a)}", W - 144, 220, 90, 54, 800, 1.08, 2)
    y += 20
    for ln in le:
        d.text((72, y), ln, font=fe, fill=BLANCO)
        y += lhe
    y += 30
    d.text((72, y), "CHIVILCOY Y LA ZONA", font=P.fuente(48, 800), fill=(255, 220, 220))
    y += 80
    fv, lv, lhv = P._encajar(d, vigencia(a).capitalize(), W - 144, 160, 44, 32, 600, 1.15, 3)
    for ln in lv:
        d.text((72, y), ln, font=fv, fill=BLANCO)
        y += lhv
    d.text((72, H - 80), "Fuente: Servicio Meteorológico Nacional", font=P.fuente(32, 600), fill=(255, 210, 210))
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    img.save(destino, "JPEG", quality=92)
    return destino


def guion(a: dict) -> dict:
    ev = evento_corto(a)
    return {"volanta": "ALERTA ROJA", "titular": f"Alerta roja por {ev} en Chivilcoy",
            "bajada": f"El Servicio Meteorológico Nacional la emitió {vigencia(a)}. {consejo(a.get('evento'))}"[:280],
            "portada": f"Alerta roja por {ev} en Chivilcoy"}


def texto(a: dict) -> str:
    ev = evento_corto(a)
    partes = [f"🔴 ALERTA ROJA por {ev} en Chivilcoy y la zona.",
              f"El Servicio Meteorológico Nacional la emitió {vigencia(a)}." if vigencia(a) else
              "La emitió el Servicio Meteorológico Nacional.",
              "⚠️ Qué hacer: " + consejo(a.get("evento")),
              "En una emergencia: Bomberos 100 · Defensa Civil 103 · Emergencias 911.",
              f"📲 Si pasa algo en tu barrio, mandanos tu video o foto por WhatsApp al {WHATSAPP}.",
              "🌐 www.diariolacampaña.com.ar",
              "#Chivilcoy #AlertaRoja #Clima #SMN #DiarioLaCampaña"]
    return "\n\n".join(partes)


def correr(mem: dict, alertas: list, publicar: bool, carpeta: Path, ahora: datetime, log=print,
           armar=None, publicador=None) -> dict:
    """Si hay alerta roja nueva para Chivilcoy, arma y (publicando) sube el reel en @diarioyradio. Anota en
    mem["alertas_rojas"] (la memoria de la vigía del tiempo) para no repetirla."""
    if not activo():
        return {"estado": "apagado"}
    a = de_chivilcoy(alertas)
    if not a:
        return {"estado": "sin_alerta_roja"}
    hechas = mem.setdefault("alertas_rojas", {})
    k = clave(a)
    if k in hechas and (hechas[k].get("publicado") or not publicar):
        return {"estado": "ya_salio", "alerta": k}
    log(f"   🔴 ALERTA ROJA para Chivilcoy: {a.get('evento')} ({vigencia(a)})")
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    foto = placa(a, carpeta / "alerta_roja.jpg")
    g = guion(a)
    propio = armar is None
    if propio:
        from reels import reel_bot as R
        armar = lambda g_, salida, foto_: R.armar(g_, salida, foto=str(foto_), tema="grafito")  # noqa: E731
    video = armar(g, carpeta / "alerta_roja.mp4", foto)
    if propio and not video.get("portada"):
        try:
            video["portada"] = R.portada(g, Path(video["archivo"]), foto=str(foto), tema="grafito") or ""
        except Exception:                                # noqa: BLE001 — sin portada, la elige Instagram
            pass
    cap = texto(a)
    (carpeta / "texto.txt").write_text(cap, encoding="utf-8")
    inf = {"estado": "simulado", "alerta": k, "archivo": video.get("archivo"), "texto": cap}
    if not publicar:
        return inf
    hechas[k] = {"cuando": ahora.isoformat(timespec="minutes"), "evento": a.get("evento"), "publicado": None}
    pz = {"descripcion_tiktok": cap, "formato": "reel", "localidad": "Chivilcoy", "guion": g,
          "video": {"archivo": video.get("archivo"), "portada": video.get("portada") or "",
                    "duracion": video.get("duracion") or 0, "alto": video.get("alto") or 1920}}
    res = (publicador or _publicar_en_el_diario)(pz, Path(video["archivo"]), log)
    hechas[k]["publicado"] = {r: v for r, v in res.items() if isinstance(v, dict) and v.get("id")} or None
    inf.update(estado="ok" if hechas[k]["publicado"] else "fallo", resultado=res)
    return inf


def _publicar_en_el_diario(pz: dict, mp4: Path, log=print) -> dict:
    """Instagram y Facebook de @diarioyradio, como reel normal. Verifica que las credenciales sean las del diario."""
    from agro import publicar as PUB
    from reels import publicador as PB
    PUB.credenciales_diario()                            # salvaguarda: tienen que ser las de @diarioyradio
    res = {}
    for red, fn in (("instagram", lambda: PB.publicar_instagram(pz, mp4, f"alerta_roja_{mp4.parent.name}.mp4")),
                    ("facebook", lambda: PB.publicar_facebook(pz, mp4, ""))):
        try:
            res[red] = fn() or {}
        except Exception as e:                           # noqa: BLE001 — una red no frena a la otra
            res[red] = {"error": f"{type(e).__name__}: {str(e)[:200]}"}
        log(f"   @diarioyradio {red}: {res[red].get('id') or res[red].get('error')}")
    return res
