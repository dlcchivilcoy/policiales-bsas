# -*- coding: utf-8 -*-
"""LA ESCALA DE IMPORTANCIA DE LOS POLICIALES DE LA ZONA (pedido del editor, 31/12/2026: «que el orden de
publicación sea por subcategoría, que prevalezca asesinato y lo último sea robo o hurto; fijate de hacer una escala
basada en lo que genera mayor cantidad de seguidores y visualizaciones»).

Decide QUÉ se arma primero (flujo._puntaje), cuál es la mejor de cada localidad y en qué ORDEN salen
(publicador.solo_las_que_entran): la más importante a las 00:00.

Los puntos salen de medir lo publicado del 24/10 al 31/12/2026 (269 carruseles en Instagram y sus fotos en Facebook):
vistas en las dos redes y seguidores nuevos. Los extremos los fijó el editor: el asesinato primero (en la zona hubo
muy pocos para medirlo) y el robo y el hurto últimos (están entre los que menos rinden). El suicidio va al final por
cuidado, no por números. POL_ESCALA=0 vuelve al orden de antes.
"""
from __future__ import annotations

import os
import re
import unicodedata

ESCALA = {
    "asesinato": 100, "muerte": 92, "accidente_fatal": 88, "violencia_genero": 78, "ataque": 74, "desaparecido": 70,
    "narcotrafico": 66, "accidente": 62, "clima": 58, "causa_judicial": 52, "incendio": 48, "abuso_sexual": 44,
    "operativo": 38, "otro": 34, "estafa": 28, "robo": 20, "hurto": 12, "suicidio": 10,
}
NOMBRES = {
    "asesinato": "asesinato", "accidente_fatal": "accidente fatal", "muerte": "muerte", "violencia_genero":
    "violencia de género", "ataque": "ataque o pelea", "desaparecido": "persona desaparecida", "narcotrafico": "drogas",
    "accidente": "accidente", "clima": "alerta o temporal", "causa_judicial": "causa judicial", "incendio": "incendio",
    "abuso_sexual": "abuso sexual", "operativo": "operativo o detención", "otro": "otro", "estafa": "estafa",
    "robo": "robo", "hurto": "hurto", "suicidio": "suicidio",
}


def activa() -> bool:
    return (os.environ.get("POL_ESCALA") or "1").strip() != "0"


def _norm(texto) -> str:
    t = unicodedata.normalize("NFD", str(texto or "").lower())
    t = " ".join("".join(c for c in t if unicodedata.category(c) != "Mn").split())
    # Lo que se parece a otra cosa: las armas «de fuego», la violación «de domicilio», el cuerpo «de bomberos».
    return re.sub(r"\barmas? de fuego\b", "arma", re.sub(
        r"\bviolacion de (?:domicilio|\w+ perimetral)\b", "delito", re.sub(
            r"\bcuerpo de (?:bomberos|infanteria|policia)\b|\bglobo de la muerte\b", "personal", t)))


def _rx(cuerpo: str):
    return re.compile(rf"\b(?:{cuerpo})\b")


_ANIMAL = _rx(r"terner\w+|vaca|vacas|novill\w+|caballos?|gatos?|animal(?:es)?|perrit\w+|lechon\w*|ovejas?|corderos?")
_MUERTE = _rx(r"muri\w+|muert[eoa]s?|fallec\w+|fatal(?:es)?|sin vida|perdi\w+ la vida|cadaver\w*|cuerpo del?|restos de")
_CRIMEN = _rx(r"homicid\w+|asesin\w+|femicid\w+|crimen|crimenes|parricid\w+|filicid\w+|ejecutaron|"
              r"(?:lo|la|los|las) mat(?:o|aron)|mat(?:o|aron) a|mat(?:o|aron) de|mataron")
_TENTATIVA = _rx(r"(?:intento|tentativa|grado de tentativa)(?: \w+){0,2} (?:homicidio|femicidio)|(?:intento|quiso) matar|"
                 r"homicidio en grado de tentativa")
_CAUSA = _rx(r"piden|prision|preventiva|libertad|excarcel\w+|juicio|conden\w+|alegat\w+|tribunal|sentencia|perpetua|"
             r"fiscal\w*|autopsia|apelacion|jurado|la causa(?! de)|sigue preso|preso por|dictan|fallo contra|indag\w+|"
             r"a la carcel|imput\w+|acusad[oa]s? (?:por|del?) (?:el |la )?(?:crimen|homicidio|femicidio|asesinato)|"
             r"trasladaron a\w*")
_FRESCO = _rx(r"detuv\w+|detien\w+|apres\w+|aprehend\w+|detenid\w+|hallan|hallaron|encontraron|buscan|cayo")
_SOSPECHA = _rx(r"detuv\w+|detien\w+|detenid\w+|aprehen\w+|apres\w+|demorad\w+|sospechos\w+|acusad\w+")
_DUELO = _rx(r"pesar|dolor por|despid\w+|ultimo adios|homenaje\w*|velatorio|otra muerte|conmemor\w+|aniversario|fallecimiento del?")
_ACCIDENTAL = _rx(r"accidental\w*|electrocutad\w+|aplastad\w+|descarga electrica")
_CHOQUE = _rx(r"choc\w+|choque\w*|siniestros?(?: vial\w*)?|accidentes?|volc\w+|vuelco\w*|atropell\w+|despist\w+|embisti\w+|"
              r"colision\w*|impact\w+ contra|cay\w+ de (?:su|la|una) moto|caer de una moto|caida en moto")
_MOTO = _rx(r"motos?|motociclistas?|automovilistas?|ciclistas?")
_HERIDO = _rx(r"herid\w+|grave\w*|hospital\w*|deriva\w+|lesion\w+|ilesos?|ilesas?|descompens\w+")
_ATAQUE = _rx(r"apunal\w+|punalad\w+|acuchill\w+|balead\w+|balacera\w*|balazo\w*|a tiros|a los tiros|tiroteo\w*|disparos?|"
              r"golpiza\w*|pelea\w*|patota|gresca|machetazo\w*|batalla campal|a golpes|agresion\w*|ataque(?! (?:cardiaco|de panico|de epilepsia|al corazon))s?")
_AGREDIR = _rx(r"agredi\w+|atac\w+")
_PERRO = _rx(r"pitbulls?|perros?")
_GENERO = _rx(r"violencia (?:de genero|familiar|domestica)|ex ?pareja|su pareja|perimetral|hostig\w+|boton antipanico|"
              r"prohibicion de acercamiento|de su ex")
_ABUSO = _rx(r"abus\w+ sexual\w*|abusador\w*|violacion|violador\w*|grooming|pedofil\w+|pornografia infantil|"
             r"integridad sexual|corrupcion de menores|acoso sexual|por (?:presunto )?abusos?(?! de)")
_DESAPARECIDO = _rx(r"desaparecid\w+|desapareci\w+|paradero|intensa busqueda|busqueda de personas?|"
                    r"buscan (?:\w+mente )?a un[ao]? (?:mujer|hombre|joven|adolescente|menor|vecin[oa]|nen[ea]|chic[oa]|abuel[oa])")
_CLIMA = _rx(r"alertas? (?:meteorologic\w+|naranja|amarill\w+|roj\w+)|temporal|tormentas?|granizo|rafagas|milimetros de lluvia")
_FUEGO = _rx(r"incendi\w+|fuego|llamas|explosion|exploto|se quemo|quemadas?")
_ESTAFA = _rx(r"estaf\w+|cuento del tio|phishing|billetes falsos|defraud\w+")
_DROGA = _rx(r"drogas?|narco\w*|cocaina|marihuana|cannabis|estupefacientes?")
_HURTO = _rx(r"hurt\w+|mecher\w+|sustra\w+|sustraj\w+")
_ROBO = _rx(r"rob\w+|asalt\w+|ladron\w*|delincuentes?|motochorros?|saque\w+|botin|encubrimiento|abige\w+|faen\w+|cuatreris\w+|"
            r"escruche\w*|desvalij\w+|entraderas?|se llevaron|caja fuerte")
_OPERATIVO = _rx(r"allan\w+|detenid\w+|detuv\w+|detien\w+|aprehen\w+|apres\w+|arrest\w+|operativos?|secuestr\w+|atrap\w+|"
                 r"cayo|cayeron|captur\w+|demor\w+|controles|alcoholemia\w*|armas?")
_SUICIDIO = _rx(r"suicid\w+|se quito la vida|quitarse la vida|se ahorco")


def _de_un_texto(t: str) -> str:
    """La subcategoría que se lee en este texto, o "" si no dice nada."""
    if _DUELO.search(t) and not (_CRIMEN.search(t) or _CHOQUE.search(t) or _ATAQUE.search(t)):
        return "otro"
    robo = "hurto" if _HURTO.search(t) and not re.search(r"\brob\w+|\basalt\w+", t) else "robo"
    if _SUICIDIO.search(t):
        return "suicidio"
    if _ANIMAL.search(t) and (_CRIMEN.search(t) or _ROBO.search(t)):
        return "robo"
    choque = bool(_CHOQUE.search(t) or (_MOTO.search(t) and _HERIDO.search(t) and not _ATAQUE.search(t)
                                        and not _ROBO.search(t)))
    murio = bool(_MUERTE.search(t)) and not _ANIMAL.search(t)
    crimen = bool(_CRIMEN.search(t)) and not _TENTATIVA.search(t)
    ajena = _PERRO.search(t) or _ACCIDENTAL.search(t)       # la mató un perro o un accidente, no una persona
    if not choque and (crimen or (murio and not ajena and (_ATAQUE.search(t) or _SOSPECHA.search(t)))):
        return "causa_judicial" if _CAUSA.search(t) and not _FRESCO.search(t) else "asesinato"
    if choque and (murio or crimen):
        return "causa_judicial" if _CAUSA.search(t) else "accidente_fatal"
    if murio:
        return "causa_judicial" if _CAUSA.search(t) and not _FRESCO.search(t) else "muerte"
    if _ABUSO.search(t):
        return "abuso_sexual"
    if _GENERO.search(t):
        return "violencia_genero"
    if _TENTATIVA.search(t) or (_ATAQUE.search(t) and not (_ROBO.search(t) and not re.search(r"apunal|punalad|balea|tiro|dispar", t))):
        return "ataque"
    if _AGREDIR.search(t) and not _ROBO.search(t):
        return "ataque"
    if _DESAPARECIDO.search(t) and not _ROBO.search(t):
        return "desaparecido"
    if _CLIMA.search(t) and not choque:
        return "clima"
    if _DROGA.search(t):
        return "narcotrafico"
    if choque:
        return "accidente"
    if _FUEGO.search(t):
        return "incendio"
    if _ESTAFA.search(t):
        return "estafa"
    if _ROBO.search(t) or _HURTO.search(t):
        return robo
    return "operativo" if _OPERATIVO.search(t) else ""


def subcategoria(titular: str, detalle: str = "") -> str:
    """Manda el titular. Solo si no alcanza («Detuvieron a un hombre en Junín») se mira la bajada y el resumen."""
    corto = _de_un_texto(_norm(titular))
    if corto and corto != "operativo":
        return corto
    largo = _de_un_texto(_norm(f"{titular} . {detalle}")) if detalle else ""
    return largo or corto or "otro"


def de_nota(nota: dict) -> str:
    """La subcategoría de una nota scrapeada."""
    return subcategoria(nota.get("titulo") or "", str(nota.get("resumen") or nota.get("copete") or "")[:400])


def de_pieza(pieza: dict) -> str:
    """La de una pieza armada: el titular nuestro y el del medio."""
    g = pieza.get("guion") or {}
    return subcategoria(g.get("titular") or pieza.get("titular") or "",
                        f"{g.get('bajada') or ''} . {pieza.get('titulo_medio') or ''}")


def puntos(sub: str) -> int:
    return ESCALA.get(sub, ESCALA["otro"])


def en_orden(piezas: list, lugar) -> list:
    """Las piezas de la noche, de la más importante a la menos importante, sin dos seguidas del mismo lugar mientras
    quede otra. `piezas` = [(puntos, pieza)] ya ordenadas; `lugar(pieza)` = su localidad."""
    resto, salida, ultimo = list(piezas), [], None
    while resto:
        i = next((k for k, (_p, x) in enumerate(resto) if not ultimo or lugar(x) != ultimo), 0)
        _p, x = resto.pop(i)
        salida.append(x)
        ultimo = lugar(x)
    return salida
