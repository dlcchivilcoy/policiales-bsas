# -*- coding: utf-8 -*-
"""CONFIGURACIÓN CENTRAL de las fuentes de informes (28/11/2026, documento del editor «Prompt para Claude: informes
económicos y agropecuarios → reels participativos»).

Cada fuente dice CÓMO se lee (en este orden de preferencia: RSS → HTML de la sección de informes → PDF de la página),
qué temas busca, a qué cuenta va (agro / diario) y su prioridad. Se relevó a mano el 28/11/2026 (las direcciones del
documento; si una cambió se puso su reemplazo oficial y se anota):

  - CAME: www.came.org.ar redirige a www.redcame.org.ar; los informes salen como «novedades».
  - CIARA-CEC: la página se arma con JavaScript y el HTML no trae los informes → PENDIENTE (necesita navegador).
  - OCLA: la sección /documentos/ es una tabla que se carga con JavaScript → se leen los PDF que enlaza la portada.
  - FADA: ya tiene su propio circuito (agro/fada.py, los domingos); acá solo se registra, no se arma dos veces.

28/11/2026, el editor: «todas asignalas en diarioyradioagro»: todas van a @diarioyradioagro.

Para sumar o cambiar una fuente se edita esta lista; nada más.
"""
from __future__ import annotations

# temas → palabras (sin tildes, minúsculas) para la selección editorial. Prioridad del documento: alimentos,
# bolsillo, impuestos, carne, leche, empleo, comercios, costos agropecuarios y producción bonaerense.
TEMAS = {
    "alimentos": ("alimento", "changuito", "canasta", "gondola", "precio de los alimentos", "composicion de precios",
                  "origen y destino", "brecha", "consumidor"),
    "bolsillo": ("salario", "ingreso", "poder adquisitivo", "inflacion", "ipc", "jubilac", "tarifa", "consumo"),
    "impuestos": ("impuesto", "tribut", "recaudacion", "retencion", "derechos de exportacion", "carga fiscal",
                  "tasa municipal", "ingresos brutos", "coparticipacion"),
    "carne": ("carne", "vacun", "bovin", "hacienda", "novillo", "faena", "ganader"),
    "leche": ("leche", "lacteo", "tambo", "tambero"),
    "empleo": ("empleo", "trabajo", "puestos", "desempleo", "laboral"),
    "comercios": ("ventas minoristas", "comercio", "pyme", "actividad pyme", "industria pyme"),
    "costos_agro": ("costo", "margen", "insumo", "fertilizante", "flete", "arrendamiento", "relacion insumo",
                    "rentabilidad", "quebranto"),
    "produccion_bonaerense": ("buenos aires", "bonaerense", "zona nucleo", "chivilcoy", "pampeana"),
    "granos": ("soja", "trigo", "maiz", "girasol", "cosecha", "siembra", "campana"),
    "exportaciones": ("exporta", "comercio exterior", "embarque", "puerto"),
}
PRIORIDAD_TEMAS = ("alimentos", "bolsillo", "impuestos", "carne", "leche", "empleo", "comercios", "costos_agro",
                   "produccion_bonaerense")

FUENTES = [
    {"id": "fada", "nombre": "Fundación FADA", "cuenta": "agro", "prioridad": 10, "frecuencia_dias": 5,
     "rss": "https://fundacionfada.org/informes/feed/", "solo_registro": True,
     "nota": "tiene su propio circuito los domingos (agro/fada.py)"},
    {"id": "came", "nombre": "CAME", "cuenta": "agro", "prioridad": 9, "frecuencia_dias": 7,
     "html": "https://www.redcame.org.ar/", "base": "https://www.redcame.org.ar",
     "patron": r'href="(/novedades/\d+/[^"#?]+)"',
     "filtro": ("brecha", "precios", "ventas-minoristas", "minoristas", "economias-regionales", "produccion-industrial",
                "ipip", "ipod", "indice", "relevamiento", "monitor", "confianza")},
    {"id": "iaraf", "nombre": "IARAF", "cuenta": "agro", "prioridad": 8, "frecuencia_dias": 3,
     "html": "https://www.iaraf.org/", "base": "https://www.iaraf.org",
     "patron": r'href="(/index\.php/13-areas-de-estudio/[^"#?]+/\d+-[^"#?]+)"'},
    {"id": "ieral", "nombre": "IERAL / Fundación Mediterránea", "cuenta": "agro", "prioridad": 6,
     "frecuencia_dias": 3, "html": "https://www.fundmediterranea.org.ar/", "base": "https://www.fundmediterranea.org.ar",
     "patron": r'href="(/noticias/[^"#?]+-\d+\.html)"'},
    {"id": "coninagro", "nombre": "CONINAGRO", "cuenta": "agro", "prioridad": 8, "frecuencia_dias": 30,
     "rss": "https://www.coninagro.org.ar/feed/", "filtro": ("semaforo", "economias-regionales", "informe")},
    {"id": "bcr", "nombre": "Bolsa de Comercio de Rosario", "cuenta": "agro", "prioridad": 7, "frecuencia_dias": 7,
     "html": "https://www.bcr.com.ar/es/mercados/investigacion-y-desarrollo/informativo-semanal",
     "base": "https://www.bcr.com.ar",
     "patron": r'href="(/es/mercados/investigacion-y-desarrollo/informativo-semanal/noticias-informativo-semanal/[^"#?]+)"'},
    {"id": "ipcva", "nombre": "IPCVA", "cuenta": "agro", "prioridad": 8, "frecuencia_dias": 30,
     "html": "https://ipcva.com.ar/", "patron": r'href="(https://api\.carneargentina\.org\.ar/[^"]+\.pdf)"',
     "filtro": ("informe", "resumen", "precios", "exporta", "consumo")},
    {"id": "ocla", "nombre": "OCLA", "cuenta": "agro", "prioridad": 7, "frecuencia_dias": 30,
     "html": "https://www.ocla.org.ar/", "base": "https://www.ocla.org.ar", "patron": r'href="([^"]+\.pdf)"',
     "nota": "la sección /documentos/ se carga con JavaScript: se leen los PDF de la portada"},
    {"id": "crea", "nombre": "CREA", "cuenta": "agro", "prioridad": 7, "frecuencia_dias": 7,
     "html": "https://www.contenidoscrea.org.ar/", "patron": r'href="(https://www\.contenidoscrea\.org\.ar/[a-z-]+/[^"#?]+-n\d+)"',
     "filtro": ("informe", "reporte", "monitor", "flash", "actualidad", "mercados", "margen", "costo")},
    {"id": "crea_agroseries", "nombre": "CREA · Agroseries", "cuenta": "agro", "prioridad": 5, "frecuencia_dias": 14,
     "rss": "https://herramientas.crea.org.ar/feed/"},
    {"id": "bcba", "nombre": "Bolsa de Cereales de Buenos Aires", "cuenta": "agro", "prioridad": 8,
     "frecuencia_dias": 7, "html": "https://www.bolsadecereales.com/", "base": "https://www.bolsadecereales.com",
     "patron": r'href="(https://www\.bolsadecereales\.com/imagenes/(?:informes|informe_climatico|documentos)/[^"]+\.pdf)"'},
    {"id": "ciara", "nombre": "CIARA-CEC", "cuenta": "agro", "prioridad": 5, "frecuencia_dias": 30,
     "html": "https://www.ciaracec.com.ar/", "pendiente": "la página se arma con JavaScript: hace falta un navegador"},
    {"id": "idesa", "nombre": "IDESA", "cuenta": "agro", "prioridad": 6, "frecuencia_dias": 7,
     "rss": "https://idesa.org/feed/"},
    {"id": "cepa", "nombre": "Centro CEPA", "cuenta": "agro", "prioridad": 6, "frecuencia_dias": 7,
     "html": "https://centrocepa.com.ar/documentos/indice", "base": "https://centrocepa.com.ar",
     "patron": r'href="(/documentos/informes/\d+-[^"#?]+)"'},
]


def por_id(fid: str) -> dict:
    return next(f for f in FUENTES if f["id"] == fid)
