# -*- coding: utf-8 -*-
"""Tildes y signos escritos en código web («Moquehu&aacute;» → «Moquehuá»).

29/12/2026: Gemini acortó el titular de una placa y lo devolvió con las tildes en código. Nada lo revisaba y salió así
en Instagram, en la foto y en el texto. Se limpia al recibir la respuesta de la IA y otra vez antes de publicar."""
import html
import json
import re

# Con el «;» obligatorio: así «?a=1&copy=2» de una dirección no se toca.
_ENTIDAD = re.compile(r"&(?:#\d{1,7}|#[xX][0-9a-fA-F]{1,6}|[A-Za-z][A-Za-z0-9]{1,31});")


def texto(s, en_json: bool = False):
    """`s` con las entidades convertidas en su letra. `en_json`: `s` es un JSON sin abrir (la comilla va escapada)."""
    if not isinstance(s, str):
        return s
    if en_json:
        s = re.sub(r"\\u0026(?=#|[A-Za-z])", "&", s)

    def letra(m):
        c = html.unescape(m.group(0))
        if c == m.group(0):                             # no es una entidad conocida: queda como está
            return c
        c = c.replace("\xa0", " ")
        return json.dumps(c, ensure_ascii=False)[1:-1] if en_json else c
    for _ in range(3):                                  # «&amp;aacute;» viene codificado dos veces
        if "&" not in s:
            break
        nuevo = _ENTIDAD.sub(letra, s)
        if nuevo == s:
            break
        s = nuevo
    return s


def todo(x):
    """texto() a cada cadena de un dict, lista o tupla. Lo demás (rutas, números) queda igual."""
    if isinstance(x, str):
        return texto(x)
    if isinstance(x, dict):
        return {k: todo(v) for k, v in x.items()}
    if type(x) in (list, tuple):
        return type(x)(todo(v) for v in x)
    return x
