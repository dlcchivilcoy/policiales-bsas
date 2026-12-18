# Panel editorial — Diario y Radio
Actualizado: 17/12/2026 23:33 (hora AR). Se rehace al final de cada pasada.

Íconos: ✅ salió · ⏳ esperando otra temática · 🚫 cupo · — no le tocaba · ❌ falló · ⛔ rechazado · ❔ sin confirmar

## Hoy (2026-12-17)

### 22:30 — 3 de 6 hechos policiales
Notas policiales leídas: 53 · fuera del radio: 40 · ubicación pendiente: 0 · repetidas: 1 · armadas: 7

| Hecho | Lugar | YouTube | Web | Facebook | Instagram |
|---|---|---|---|---|---|
| Dos choques y despistes en Chacabuco bajo la lluvia con heridos hospit | Chacabuco (50.1 km) | ✅ | ✅ | ✅ | ✅ |
| Una motociclista fue derivada al Hospital tras chocar con un auto en C | Chacabuco (50.1 km) | ✅ | ✅ | ✅ | ✅ |
| Volcó una tolva con semillas de soja en un camino rural del Cuartel II | Chacabuco (50.1 km) | ✅ | ✅ | ✅ | ✅ |

**No salieron en esta pasada:**
- Mix de noticias locales sobre compras, controles e inclemencias climáticas — no apta: No es del temario de policiales (según la IA): La nota recopila varios temas institucionales y un aviso meteorológico general sin un hecho policial o siniestro concreto de relevancia
- Madre de niña lesionada pide ayuda en Chacabuco — no apta: No es del temario de policiales (según la IA): reclamo de ayuda de una madre por una lesión de su hija
- Falleció Roberto Luis Levato a los 93 años — no apta: No es del temario de policiales (según la IA): Es una necrológica o aviso fúnebre
- Falleció Elsa Braulia Barrera a los 88 años — no apta: No es del temario de policiales (según la IA): Es una necrológica o aviso fúnebre

**Fuera del radio de 100 km:**
- Junín (91.2 km) ×12 · Arrecifes (92.6 km) ×7 · 9 de Julio (99.4 km) ×3 · San Carlos de Bolívar (178.3 km) ×3 · Carlos Casares (146.5 km) ×2 · General Pinto (171.5 km) ×2 · Lincoln (137.8 km) ×2 · Luján (90.1 km) ×2 · Rojas (101.6 km) ×2 · Pergamino (122.9 km) ×2 · San Andrés de Giles (72.7 km) ×1 · Pehuajó (198.5 km) ×1 · Trenque Lauquen (273.4 km) ×1

## Últimos 7 días: volumen por destino

| Origen | YouTube | Web | Facebook (reel/posteo) | FB enlace | Instagram | IG prueba |
|---|---:|---:|---:|---:|---:|---:|
| Policiales | 23 | 25 | 25 | 0 | 25 | 0 |
| Nacionales | 74 | 374 | 0 | 0 | 0 | 48 |

Topes vigentes: policiales 3 hechos por pasada (6 pasadas); nacionales 3 por pasada y 12 por día (1 de las categorías nuevas); X y TikTok en el [panel del distribuidor](https://github.com/dlcchivilcoy/social_publisher/blob/main/state/distribuidor_panel.md).
Ajuste semanal: con esto y las métricas de abajo se decide a mano; nada sube solo.

## Métricas a 24-72 h de publicadas (últimos 7 días)

### YouTube — 81 piezas · mediana vistas 64 · mediana likes 0

- **Por categoría:** policiales: 60, vistas 72, likes 0 · virales: 21, vistas 25, likes 0
- **Por franja:** madrugada (0-6): 22, vistas 25, likes 0 · noche (18-24): 37, vistas 81, likes 0 · tarde (12-18): 22, vistas 50, likes 1
- **Por día:** domingo: 12, vistas 126, likes 1 · lunes: 15, vistas 53, likes 0 · martes: 11, vistas 49, likes 0 · miércoles: 16, vistas 46, likes 1 · sábado: 12, vistas 94, likes 0 · viernes: 15, vistas 38, likes 1
- **Por distancia:** 50 a 100 km: 13, vistas 103, likes 0 · hasta 50 km: 6, vistas 94, likes 0

### Instagram — 21 piezas · mediana vistas s/d · mediana likes 6

- **Por categoría:** policiales: 21, likes 6
- **Por franja:** madrugada (0-6): 1, likes 8 ⚠️muestra chica · noche (18-24): 20, likes 6
- **Por día:** domingo: 5, likes 5 · lunes: 4, likes 8 ⚠️muestra chica · martes: 3, likes 8 ⚠️muestra chica · miércoles: 3, likes 2 ⚠️muestra chica · sábado: 4, likes 6.5 ⚠️muestra chica · viernes: 2, likes 13.5 ⚠️muestra chica
- **Por distancia:** 50 a 100 km: 15, likes 6 · hasta 50 km: 6, likes 6

_No disponible: Instagram: alcance, reproducciones, guardados, compartidos y retención — falta el permiso instagram_manage_insights en el token. Facebook: alcance (falta read_insights) y los posteos con placa de nacionales (falta pages_read_user_content). Web: vistas por nota — sin integración en este sistema._
_Con menos de 5 piezas por grupo no se saca conclusión (franja, día o categoría)._

## Shorts en Radio del Centro (memoria de 5-7 días)

procesado: 84 · subido, se verifica en la pasada siguiente: 15

## Controles (sin tocar código)

Variables del repo policiales-bsas (Settings → Secrets and variables → Actions → Variables):
- `PUBLICAR_REDES` — sin él, todo simula. `MAX_POLICE_REELS_PER_PASS` — hechos por pasada (3; 0 pausa
  policiales). `POLICE_RADIUS_KM` — radio (100). `INTERCALADO=0` — apaga el intercalado de IG/FB.
- `NACIONALES=0` — nacionales solo simula. `NAC_PASADA_<CATEGORIA>` / `NAC_CUPO_<CATEGORIA>` — variedad por
  pasada / por día. `NAC_INSTAGRAM=0` — nacionales sin Instagram.
- `FILA_15=0` — apaga la fila de 15 minutos compartida (policiales vuelve a 30 min). `FILA_POR_PASADA` (12).
- `IG_POR_PASADA`, `FB_POR_PASADA`, `YT_SHORTS_POR_DIA` — topes por red.
X y TikTok: `DISTRIBUIDOR_ACTIVO`, `CUPO_<ORIGEN>_<RED>`, `INTERCALADO` en el ENV_FILE de social_publisher.
