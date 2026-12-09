# Panel editorial — Diario y Radio
Actualizado: 08/12/2026 23:47 (hora AR). Se rehace al final de cada pasada.

Íconos: ✅ salió · ⏳ esperando otra temática · 🚫 cupo · — no le tocaba · ❌ falló · ⛔ rechazado · ❔ sin confirmar

## Hoy (2026-12-08)

### 22:30 — 4 de 6 hechos policiales
Notas policiales leídas: 52 · fuera del radio: 19 · ubicación pendiente: 0 · repetidas: 1 · armadas: 6

| Hecho | Lugar | YouTube | Web | Facebook | Instagram |
|---|---|---|---|---|---|
| Chocaron a un auto estacionado en Chacabuco | Chacabuco (50.1 km) | — ese hecho ya está en el canal de YouTube («Chocó contra un a | · | 🚫 la página ya tiene 30 reels en 24 h (Facebook admite 30); lo | ✅ |
| Choque entre dos camiones y una camioneta en la ruta 7 dejó cuatro her | Junín (60.6 km) | ✅ | ✅ | 🚫 la página ya tiene 30 reels en 24 h (Facebook admite 30); lo | ✅ |
| Bragado: un motociclista de 67 años está grave tras chocar contra un a | Bragado (49.3 km) | ✅ | ✅ | 🚫 la página ya tiene 30 reels en 24 h (Facebook admite 30); lo | ✅ |
| Fuego en un galpón sobre la Ruta 5 y una mujer asistida | 9 de Julio (99.4 km) | ✅ | ✅ | 🚫 la página ya tiene 30 reels en 24 h (Facebook admite 30); lo | ✅ |

**No salieron en esta pasada:**
- Amplían la alerta por tormentas y suman registro de lluvias para Chacabuco y la  — no apta: No es del temario de policiales (según la IA): El hecho central es un registro de lluvia y pronóstico del tiempo sin daños ni impacto extraordinario
- Choque con camiones involucrados en cercanías de Chacabuco — no apta: No es del temario de policiales (según la IA): El texto original de la nota está vacío y no aporta información sobre un hecho concreto.

**Fuera del radio de 100 km:**
- San Carlos de Bolívar (178.3 km) ×6 · Cañuelas (115.9 km) ×2 · Carlos Casares (146.5 km) ×2 · Trenque Lauquen (273.4 km) ×2 · Las Flores (149.6 km) ×2 · Pehuajó (198.5 km) ×1 · Pergamino (122.9 km) ×1 · Loma Negra (225.4 km) ×1 · Balcarce (364.0 km) ×1 · San Pedro (139.6 km) ×1

## Últimos 7 días: volumen por destino

| Origen | YouTube | Web | Facebook (reel/posteo) | FB enlace | Instagram | IG prueba |
|---|---:|---:|---:|---:|---:|---:|
| Policiales | 25 | 25 | 17 | 8 | 26 | 0 |
| Nacionales | 16 | 347 | 0 | 0 | 0 | 48 |

Topes vigentes: policiales 3 hechos por pasada (6 pasadas); nacionales 3 por pasada y 12 por día (1 de las categorías nuevas); X y TikTok en el [panel del distribuidor](https://github.com/dlcchivilcoy/social_publisher/blob/main/state/distribuidor_panel.md).
Ajuste semanal: con esto y las métricas de abajo se decide a mano; nada sube solo.

## Métricas a 24-72 h de publicadas (últimos 7 días)

### YouTube — 41 piezas · mediana vistas 54 · mediana likes 0

- **Por categoría:** policiales: 27, vistas 119, likes 0 · virales: 14, vistas 19, likes 0
- **Por franja:** madrugada (0-6): 19, vistas 21, likes 0 · noche (18-24): 22, vistas 95.5, likes 0
- **Por día:** domingo: 6, vistas 11, likes 0 · jueves: 8, vistas 145, likes 0 · lunes: 7, vistas 66, likes 0 · miércoles: 5, vistas 329, likes 1 · sábado: 7, vistas 20, likes 0 · viernes: 8, vistas 89.5, likes 0
- **Por distancia:** 50 a 100 km: 23, vistas 72, likes 0 · hasta 50 km: 4, vistas 324.5, likes 0 ⚠️muestra chica

### Instagram — 27 piezas · mediana vistas s/d · mediana likes 5

- **Por categoría:** policiales: 27, likes 5
- **Por franja:** madrugada (0-6): 5, likes 5 · noche (18-24): 22, likes 5
- **Por día:** domingo: 4, likes 3.5 ⚠️muestra chica · jueves: 5, likes 9 · lunes: 6, likes 5 · miércoles: 4, likes 4 ⚠️muestra chica · sábado: 4, likes 7 ⚠️muestra chica · viernes: 4, likes 5 ⚠️muestra chica
- **Por distancia:** 50 a 100 km: 23, likes 5 · hasta 50 km: 4, likes 7.5 ⚠️muestra chica

_No disponible: Instagram: alcance, reproducciones, guardados, compartidos y retención — falta el permiso instagram_manage_insights en el token. Facebook: alcance (falta read_insights) y los posteos con placa de nacionales (falta pages_read_user_content). Web: vistas por nota — sin integración en este sistema._
_Con menos de 5 piezas por grupo no se saca conclusión (franja, día o categoría)._

## Shorts en Radio del Centro (memoria de 5-7 días)

procesado: 38 · subido, se verifica en la pasada siguiente: 6

## Controles (sin tocar código)

Variables del repo policiales-bsas (Settings → Secrets and variables → Actions → Variables):
- `PUBLICAR_REDES` — sin él, todo simula. `MAX_POLICE_REELS_PER_PASS` — hechos por pasada (3; 0 pausa
  policiales). `POLICE_RADIUS_KM` — radio (100). `INTERCALADO=0` — apaga el intercalado de IG/FB.
- `NACIONALES=0` — nacionales solo simula. `NAC_PASADA_<CATEGORIA>` / `NAC_CUPO_<CATEGORIA>` — variedad por
  pasada / por día. `NAC_INSTAGRAM=0` — nacionales sin Instagram.
- `FILA_15=0` — apaga la fila de 15 minutos compartida (policiales vuelve a 30 min). `FILA_POR_PASADA` (12).
- `IG_POR_PASADA`, `FB_POR_PASADA`, `YT_SHORTS_POR_DIA` — topes por red.
X y TikTok: `DISTRIBUIDOR_ACTIVO`, `CUPO_<ORIGEN>_<RED>`, `INTERCALADO` en el ENV_FILE de social_publisher.
