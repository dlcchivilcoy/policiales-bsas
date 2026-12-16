# -*- coding: utf-8 -*-
"""Los RASGOS de un reel: lo que el aprendiz puede relacionar con cuánto rindió.

Un reel se describe por: el medio de donde salió, los temas del hecho (puede tener varios), el ámbito
(zona, provincia, CABA, otra provincia), la ciudad, la hora y el día de publicación, de qué circuito viene
(prueba nacional, policial de la zona) y si salió como reel de prueba o normal.

Todo es texto plano y sin red, para que las mismas funciones sirvan para las candidatas (antes de
publicar) y para los reels ya publicados (al aprender).
"""
from __future__ import annotations

import re
import unicodedata
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

TZ_AR = timezone(timedelta(hours=-3))


def norm(t: str) -> str:
    t = unicodedata.normalize("NFD", (t or "").lower())
    return "".join(ch for ch in t if unicodedata.category(ch) != "Mn")


def rx(terminos) -> re.Pattern:
    alt = "|".join(sorted((re.escape(norm(x)) for x in terminos), key=len, reverse=True))
    return re.compile(r"\b(?:" + alt + r")\b")


# ─── Temas ────────────────────────────────────────────────────────────────────
# Los de nacionales/prueba.GANCHOS (que eran reglas a mano) más los que faltaban para poder comparar.
# Un hecho puede tener varios temas; si no tiene ninguno, es «otro».
TEMAS = {
    "narcos": rx(["narco", "narcos", "narcotrafico", "narcotraficante", "cocaina", "marihuana", "droga", "drogas",
                  "kilos de", "cartel", "bunker", "cocina de droga", "estupefacientes", "transa", "venta de droga"]),
    "banda": rx(["cayo la banda", "cayo una banda", "cayeron", "desarticularon", "desarticulan", "desbarataron",
                 "desbaratan", "banda de", "red de", "megaoperativo", "allanamientos", "allanamiento"]),
    "filmado": rx(["camara de seguridad", "camaras de seguridad", "quedo filmado", "quedo registrado", "quedo grabado",
                   "fue filmado", "lo filmaron", "filmaron", "el video muestra", "se ve en el video",
                   "las imagenes muestran", "el momento exacto", "el momento en que", "video viral", "en video"]),
    "modalidad": rx(["falsos", "falso operario", "se hacian pasar", "se hacia pasar", "haciendose pasar", "disfrazad",
                     "pirana", "modalidad", "se disfrazaban", "disfrazados", "insolito", "increible", "en segundos",
                     "a plena luz del dia", "mecheras", "motochorros", "entradera", "salidera", "cuento del tio"]),
    "robo": rx(["robo", "robaron", "robo a", "ladron", "ladrones", "asalto", "asaltaron", "hurto", "arrebato",
                "delincuentes", "boqueteros"]),
    "homicidio": rx(["homicidio", "asesinato", "asesinaron", "asesino", "lo mataron", "la mataron", "mato a",
                     "crimen", "femicidio", "muerto", "murio baleado", "a tiros"]),
    "accion": rx(["disparo", "disparos", "balazo", "balazos", "baleo", "le disparo", "ataco", "atacaron", "a golpes",
                  "apunalo", "persecucion", "secuestro", "tiroteo", "golpiza", "brutal"]),
    "transito": rx(["choque", "chocaron", "vuelco", "volco", "accidente", "atropello", "atropellado", "ruta",
                    "camion", "colision", "picada", "alcoholemia"]),
    "incendio": rx(["incendio", "fuego", "bomberos", "se incendio", "llamas"]),
    "estafa": rx(["estafa", "estafas", "estafadores", "estafaron", "fraude", "virtual", "billetera virtual",
                  "phishing", "cuento"]),
    "menores": rx(["menor", "menores", "adolescente", "adolescentes", "nene", "nena", "chico de", "nino", "nina",
                   "bebe", "escuela", "alumno"]),
    "policia": rx(["policia de la ciudad", "un policia", "una policia", "efectivo policial", "comisario", "sargento",
                   "oficial", "policia bonaerense", "agente"]),
    "judicial": rx(["alegatos", "juicio", "condenado", "condena", "condenaron", "peritajes", "peritaje",
                    "causa penal", "nuevas revelaciones", "giro en", "imputado", "indagatoria", "procesado",
                    "elevan a juicio", "debate oral", "fiscal", "fiscalia", "juez", "jueza", "prision preventiva"]),
    "averia": rx(["fuga de gas", "fugas de gas", "evacuan", "perimetro restringido", "derrumbe"]),
}


def temas(texto: str) -> list[str]:
    t = norm(texto)
    out = [k for k, r in TEMAS.items() if r.search(t)]
    return out or ["otro"]


# ─── Lugar ────────────────────────────────────────────────────────────────────
ZONA = ["chivilcoy", "alberti", "bragado", "suipacha", "mercedes", "navarro", "25 de mayo", "veinticinco de mayo",
        "chacabuco", "junin", "9 de julio", "nueve de julio", "carlos casares", "pehuajo", "lobos", "saladillo",
        "roque perez", "las flores", "bolivar", "pergamino", "rojas", "colon", "salto", "arrecifes", "san andres de giles",
        "carmen de areco", "san antonio de areco", "lujan", "general rodriguez", "marcos paz", "canuelas",
        "moquehua", "gorostiaga", "ramon biaus", "henderson", "olavarria", "azul", "tandil", "general viamonte",
        "los toldos", "lincoln", "general pinto", "florentino ameghino", "trenque lauquen", "pellegrini"]
CABA = ["caba", "ciudad de buenos aires", "capital federal", "porteno", "portena", "palermo", "recoleta", "belgrano",
        "caballito", "barrio de flores", "en flores", "barrio de once", "en once", "constitucion", "retiro", "la boca", "barracas", "villa lugano", "mataderos",
        "liniers", "almagro", "balvanera", "san telmo", "puerto madero", "nunez", "villa crespo", "microcentro",
        "villa urquiza", "devoto", "parque patricios", "pompeya", "soldati", "villa 31"]
# 11/12/2026 (el editor: «fijate si los más virales son los nacionales del conurbano»): el conurbano va aparte del
# resto de la provincia. En los 164 nacionales medidos, 5 de 37 del conurbano pasaron las 10.000 vistas (14 %) contra
# 1 de 33 del interior bonaerense, 0 de 21 de CABA y 0 de 27 de otras provincias. Sin apellidos que confunden
# («Moreno», «Martínez», «Pilar» van solo con «en/de» delante).
CONURBANO = ["conurbano", "gran buenos aires", "amba", "quilmes", "lomas de zamora", "la matanza", "en moreno", "de moreno",
             "merlo", "moron", "tigre", "en pilar", "de pilar", "partido de pilar", "san isidro", "lanus", "avellaneda",
             "florencio varela", "berazategui", "almirante brown", "esteban echeverria", "ezeiza", "jose c. paz",
             "jose c paz", "malvinas argentinas", "san martin", "tres de febrero", "hurlingham", "ituzaingo", "escobar",
             "san miguel", "vicente lopez", "san fernando", "laferrere", "gonzalez catan", "ciudadela", "ramos mejia",
             "san justo", "wilde", "bernal", "banfield", "temperley", "burzaco", "longchamps", "glew",
             "jose leon suarez", "villa celina", "isidro casanova", "lomas del mirador", "tapiales", "haedo", "castelar",
             "bella vista", "grand bourg", "los polvorines", "monte grande", "ezpeleta", "olivos", "munro", "boulogne",
             "beccar", "don torcuato", "general pacheco", "garin", "del viso", "fuerte apache", "villa fiorito", "gerli",
             "sarandi", "dock sud", "valentin alsina", "remedios de escalada", "villa madero", "aldo bonzi",
             "rafael castillo", "virrey del pino", "paso del rey", "francisco alvarez", "tristan suarez", "canning",
             "adrogue", "claypole", "rafael calzada", "jose marmol", "don bosco", "panamericana", "acceso oeste",
             "camino negro", "riccheri"]
PROVINCIA = ["provincia de buenos aires", "bonaerense", "bonaerenses", "la plata", "mar del plata", "bahia blanca",
             "zarate", "campana", "san nicolas", "necochea", "berisso", "ensenada", "villa gesell", "pinamar", "miramar",
             "chascomus", "dolores", "tres arroyos", "coronel suarez", "san pedro", "baradero", "brandsen", "magdalena",
             "punta indio", "san clemente", "santa teresita", "mar de ajo", "balcarce", "pigue", "carhue"]
OTRAS = ["cordoba", "santa fe", "rosario", "mendoza", "tucuman", "salta", "jujuy", "neuquen", "rio negro", "chubut",
         "santa cruz", "tierra del fuego", "misiones", "corrientes", "entre rios", "chaco", "formosa", "santiago del estero",
         "catamarca", "la rioja", "san juan", "san luis", "la pampa", "bariloche", "parana", "posadas", "resistencia",
         "ushuaia", "comodoro rivadavia", "mar chiquita"]
_RX = {"zona": rx(ZONA), "caba": rx(CABA), "conurbano": rx(CONURBANO), "provincia": rx(PROVINCIA),
       "otra_provincia": rx(OTRAS)}


def ambito_y_ciudad(*textos: str) -> tuple[str, str]:
    """(ámbito, ciudad) del primer texto que nombre un lugar. Los textos van del más confiable al menos
    (volanta o localidad del hecho, después el titular, después la bajada)."""
    for texto in textos:
        t = norm(texto)
        if not t:
            continue
        for amb in ("zona", "caba", "conurbano", "provincia", "otra_provincia"):
            m = _RX[amb].search(t)
            if m:
                ciudad = "caba" if amb == "caba" else m.group(0)
                return amb, ciudad.replace("veinticinco de mayo", "25 de mayo").replace("nueve de julio", "9 de julio")
    return "sin_dato", ""


# ─── Medio ────────────────────────────────────────────────────────────────────
NACIONALES = {"tn.com.ar": "TN", "infobae.com": "Infobae", "clarin.com": "Clarín", "lanacion.com.ar": "La Nación",
              "cronica.com.ar": "Crónica", "a24.com": "A24"}


def medio_de(url: str = "", nombre: str = "") -> str:
    if nombre:
        return nombre
    host = (urlparse(url or "").hostname or "").removeprefix("www.")
    for dom, n in NACIONALES.items():
        if host.endswith(dom):
            return n
    return host or "?"


# ─── Hora ─────────────────────────────────────────────────────────────────────
def hora_ar(cuando) -> datetime | None:
    """La hora argentina de un texto ISO. Sin zona = UTC (así guarda la nube los policiales de la zona)."""
    if isinstance(cuando, datetime):
        t = cuando
    else:
        try:
            t = datetime.fromisoformat((cuando or "").replace("Z", "+00:00"))
        except ValueError:
            return None
    if t.tzinfo is None:
        t = t.replace(tzinfo=timezone.utc)
    return t.astimezone(TZ_AR)


def tipo_dia(t: datetime) -> str:
    return "sabado" if t.weekday() == 5 else "domingo" if t.weekday() == 6 else "semana"


def rasgos(*, circuito: str, medio: str, texto_lugar: list[str], texto_tema: str, cuando, prueba_ig: bool,
           tiene_video_propio: bool = True) -> dict:
    """El diccionario de rasgos que entra al modelo (y al informe)."""
    t = hora_ar(cuando)
    amb, ciudad = ambito_y_ciudad(*texto_lugar)
    return {
        "circuito": circuito,                 # "nacional" (corridas de prueba 16 y 20) o "zona" (policiales de las 23)
        "medio": medio,
        "temas": temas(texto_tema),
        "ambito": amb,
        "ciudad": ciudad,
        "hora": t.hour if t else None,
        "dia": tipo_dia(t) if t else None,
        "prueba_ig": bool(prueba_ig),
        "video_propio": bool(tiene_video_propio),
    }
