# -*- coding: utf-8 -*-
"""Las tildes en código («Moquehu&aacute;», 29/12/2026) no salen publicadas.  python tools/test_entidades.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from reels import entidades as E  # noqa: E402
from reels import ia as IA  # noqa: E402
from reels import publicador as PUB  # noqa: E402

ok = total = 0


def chequear(nombre, cond):
    global ok, total
    total += 1
    ok += bool(cond)
    print(("OK    " if cond else "FALLA ") + nombre)


chequear("tildes, eñe y comillas", E.texto("Moquehu&aacute; venci&oacute; &quot;s&iacute;&quot; en a&ntilde;os&nbsp;&#243;")
         == 'Moquehuá venció "sí" en años ó')
chequear("codificado dos veces", E.texto("pas&amp;oacute;") == "pasó")
chequear("lo normal y las direcciones quedan igual", all(E.texto(t) == t for t in (
    "Pérez & Hijos; y más", "https://x.com/?a=1&copy=2&lang=es", "R&B", "")))
chequear("la respuesta de la IA sale limpia, también adentro de listas",
         IA._parsear('```json\n{"titular": "Pas&oacute;", "l": ["dijo &quot;no&quot;", 3], "n": null}\n```')
         == {"titular": "Pasó", "l": ['dijo "no"', 3], "n": None})
vistos = []


class _Cli:
    def request(self, metodo, url, headers=None, **kw):
        vistos.append(kw)


_antes, PUB._cliente = PUB._cliente, lambda: _Cli()
try:
    PUB._pedir("POST", "https://x", "t", data={"message": "Venci&oacute;"}, params={"caption": "a&ntilde;o", "limit": 5})
finally:
    PUB._cliente = _antes
chequear("última red: lo que se manda a las redes va limpio",
         vistos == [{"data": {"message": "Venció"}, "params": {"caption": "año", "limit": 5}}])
print(f"--- {ok}/{total} correctos ---")
sys.exit(ok != total)
