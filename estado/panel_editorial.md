# Panel editorial — Diario y Radio
Actualizado: 29/12/2026 23:17 (hora AR). Se rehace al final de cada pasada.

Íconos: ✅ salió · ⏳ esperando otra temática · 🚫 cupo · — no le tocaba · ❌ falló · ⛔ rechazado · ❔ sin confirmar

## Hoy (2026-12-29)

### 22:30 — 2 de 6 hechos policiales
Notas policiales leídas: 57 · fuera del radio: 40 · ubicación pendiente: 1 · repetidas: 0 · armadas: 6

| Hecho | Lugar | YouTube | Web | Facebook | Instagram |
|---|---|---|---|---|---|
| Rayos, árboles caídos y cortes de luz por el temporal en Mechita y O'B | Bragado (40.8 km) | ✅ | ✅ | ✅ | ✅ |
| Feroz incendio rural exigió un gran despliegue de bomberos en Bragado | Bragado (49.3 km) | ✅ | ✅ | ✅ | ✅ |

**No salieron en esta pasada:**
- Reflexión sobre los hechos delictivos sufridos por vecinos de Chacabuco — no apta: No es del temario de policiales (según la IA): La nota aborda una reflexión general sobre la inseguridad y no un hecho policial puntual investigado.
- Impulsan proyecto de ley con pensión económica contra la violencia de género — no apta: No es del temario de policiales (según la IA): Presentación de un proyecto legislativo sobre violencia de género
- Incidente callejero en la ciudad — no apta: No es del temario de policiales (según la IA): El hecho central es una pelea en la vía pública sin gravedad ni intervenciones judiciales o policiales de relevancia.
- Bomberos de Bragado cerraron el 2026 con 506 servicios y más rescates — no apta: No es del temario de policiales (según la IA): Balance estadístico anual de intervenciones de bomberos voluntarios

**Fuera del radio de 100 km:**
- Junín (91.2 km) ×12 · Pergamino (122.9 km) ×5 · Las Flores (149.6 km) ×4 · General Villegas (273.4 km) ×3 · Arrecifes (92.6 km) ×3 · Rojas (101.6 km) ×3 · 9 de Julio (99.4 km) ×2 · General Arenales (135.1 km) ×2 · Lincoln (137.8 km) ×1 · Luján (90.1 km) ×1 · Pehuajó (198.5 km) ×1 · San Antonio de Areco (88.2 km) ×1 · Trenque Lauquen (273.4 km) ×1 · Solís (92.1 km) ×1

**Ubicación sin resolver (no salen solas):**
- Alerta amarilla por tormentas en el centro-este bonaerense — pendiente, ubicación sin resolver: «centro/este bonaerense» no está en el catálogo de Georef de la provincia

## Últimos 7 días: volumen por destino

| Origen | YouTube | Web | Facebook (reel/posteo) | FB enlace | Instagram | IG prueba |
|---|---:|---:|---:|---:|---:|---:|
| Policiales | 21 | 21 | 21 | 0 | 21 | 0 |
| Nacionales | 65 | 296 | 8 | 0 | 0 | 34 |

Topes vigentes: policiales 3 hechos por pasada (6 pasadas); nacionales 3 por pasada y 12 por día (1 de las categorías nuevas); X y TikTok en el [panel del distribuidor](https://github.com/dlcchivilcoy/social_publisher/blob/main/state/distribuidor_panel.md).
Ajuste semanal: con esto y las métricas de abajo se decide a mano; nada sube solo.

## Métricas a 24-72 h de publicadas (últimos 7 días)

### YouTube — 82 piezas · mediana vistas 230.5 · mediana likes 1

- **Por categoría:** policiales: 66, vistas 454.5, likes 1 · virales: 16, vistas 83.5, likes 1
- **Por franja:** madrugada (0-6): 19, vistas 92, likes 1 · noche (18-24): 41, vistas 710, likes 1 · tarde (12-18): 22, vistas 191.5, likes 1.5
- **Por día:** domingo: 12, vistas 121, likes 0 · jueves: 11, vistas 904, likes 2 · lunes: 15, vistas 89, likes 1 · martes: 2, vistas 2793, likes 8 ⚠️muestra chica · miércoles: 16, vistas 102, likes 1 · sábado: 15, vistas 893, likes 2 · viernes: 11, vistas 967, likes 3
- **Por distancia:** 50 a 100 km: 17, vistas 710, likes 1 · hasta 50 km: 8, vistas 736.5, likes 1

### Instagram — 24 piezas · mediana vistas s/d · mediana likes 12

- **Por categoría:** policiales: 24, likes 12
- **Por franja:** madrugada (0-6): 3, likes 22 ⚠️muestra chica · noche (18-24): 21, likes 12
- **Por día:** domingo: 3, likes 6 ⚠️muestra chica · jueves: 3, likes 20 ⚠️muestra chica · lunes: 4, likes 5 ⚠️muestra chica · martes: 2, likes 19 ⚠️muestra chica · miércoles: 5, likes 18 · sábado: 4, likes 12 ⚠️muestra chica · viernes: 3, likes 6 ⚠️muestra chica
- **Por distancia:** 50 a 100 km: 16, likes 16 · hasta 50 km: 8, likes 8

_No disponible: Instagram: alcance, reproducciones, guardados, compartidos y retención — falta el permiso instagram_manage_insights en el token. Facebook: alcance (falta read_insights) y los posteos con placa de nacionales (falta pages_read_user_content). Web: vistas por nota — sin integración en este sistema._
_Con menos de 5 piezas por grupo no se saca conclusión (franja, día o categoría)._

## Shorts en Radio del Centro (memoria de 5-7 días)

procesado: 82 · subido, se verifica en la pasada siguiente: 10

## Controles (sin tocar código)

Variables del repo policiales-bsas (Settings → Secrets and variables → Actions → Variables):
- `PUBLICAR_REDES` — sin él, todo simula. `MAX_POLICE_REELS_PER_PASS` — hechos por pasada (3; 0 pausa
  policiales). `POLICE_RADIUS_KM` — radio (100). `INTERCALADO=0` — apaga el intercalado de IG/FB.
- `NACIONALES=0` — nacionales solo simula. `NAC_PASADA_<CATEGORIA>` / `NAC_CUPO_<CATEGORIA>` — variedad por
  pasada / por día. `NAC_INSTAGRAM=0` — nacionales sin Instagram.
- `FILA_15=0` — apaga la fila de 15 minutos compartida (policiales vuelve a 30 min). `FILA_POR_PASADA` (12).
- `IG_POR_PASADA`, `FB_POR_PASADA`, `YT_SHORTS_POR_DIA` — topes por red.
X y TikTok: `DISTRIBUIDOR_ACTIVO`, `CUPO_<ORIGEN>_<RED>`, `INTERCALADO` en el ENV_FILE de social_publisher.
