# Panel editorial — Diario y Radio
Actualizado: 14/12/2026 23:51 (hora AR). Se rehace al final de cada pasada.

Íconos: ✅ salió · ⏳ esperando otra temática · 🚫 cupo · — no le tocaba · ❌ falló · ⛔ rechazado · ❔ sin confirmar

## Hoy (2026-12-14)

### 22:30 — 4 de 6 hechos policiales
Notas policiales leídas: 54 · fuera del radio: 33 · ubicación pendiente: 0 · repetidas: 0 · armadas: 9

| Hecho | Lugar | YouTube | Web | Facebook | Instagram |
|---|---|---|---|---|---|
| Recuperan moto robada tras un operativo en un descampado a 4 kilómetro | Chacabuco (50.1 km) | ✅ | ✅ | ✅ | ✅ |
| Denuncian hostigamiento y violencia de género en la planta de reciclad | Bragado (28.1 km) | ✅ | ✅ | ✅ | ✅ |
| Recuperan una moto robada en Bragado y atrapan a un joven en Alberti | Bragado (49.3 km) | ✅ | ✅ | ✅ | ✅ |
| Secuestran motos y detienen a un motociclista con marihuana | 25 de Mayo (61.1 km) | ✅ | ✅ | ✅ | ✅ |

**No salieron en esta pasada:**
- Comienza la temporada en el Natatorio municipal de Chacabuco — no apta: No es del temario de policiales (según la IA): Anuncio de la temporada de pileta en el natatorio municipal
- Conocé los horarios y detalles del Baile del Egresado en Chacabuco — no apta: No es del temario de policiales (según la IA): Anuncio de horarios y organización del Baile del Egresado municipal
- Falleció Rosario Donato Frontera a los 98 años en Chacabuco — no apta: No es del temario de policiales (según la IA): Es una necrológica o aviso fúnebre
- Aprobaron presupuesto municipal con nuevos semáforos y un puesto policial — no apta: No es del temario de policiales (según la IA): la nota trata sobre el presupuesto municipal, la colocación de nuevos semáforos y la instalación de un puesto policial, lo cual corresponde a gestión y obras pú
- Secuestran motos y retienen una licencia en controles de tránsito — no apta: No es del temario de policiales (según la IA): Controles de tránsito y labrado de infracciones municipales.

**Fuera del radio de 100 km:**
- 9 de Julio (99.4 km) ×8 · Junín (91.2 km) ×7 · Pergamino (122.9 km) ×5 · San Carlos de Bolívar (178.3 km) ×4 · Pehuajó (198.5 km) ×3 · Trenque Lauquen (273.4 km) ×2 · Cañuelas (115.9 km) ×1 · General Villegas (273.4 km) ×1 · Luján (90.1 km) ×1 · Corrientes (None km) ×1

## Últimos 7 días: volumen por destino

| Origen | YouTube | Web | Facebook (reel/posteo) | FB enlace | Instagram | IG prueba |
|---|---:|---:|---:|---:|---:|---:|
| Policiales | 22 | 23 | 17 | 6 | 23 | 0 |
| Nacionales | 46 | 344 | 0 | 0 | 0 | 56 |

Topes vigentes: policiales 3 hechos por pasada (6 pasadas); nacionales 3 por pasada y 12 por día (1 de las categorías nuevas); X y TikTok en el [panel del distribuidor](https://github.com/dlcchivilcoy/social_publisher/blob/main/state/distribuidor_panel.md).
Ajuste semanal: con esto y las métricas de abajo se decide a mano; nada sube solo.

## Métricas a 24-72 h de publicadas (últimos 7 días)

### YouTube — 56 piezas · mediana vistas 143 · mediana likes 0

- **Por categoría:** policiales: 39, vistas 144, likes 0 · virales: 17, vistas 142, likes 1
- **Por franja:** madrugada (0-6): 20, vistas 171, likes 0.5 · noche (18-24): 25, vistas 121, likes 0 · tarde (12-18): 11, vistas 38, likes 1
- **Por día:** domingo: 12, vistas 126, likes 1 · jueves: 6, vistas 163, likes 0.5 · martes: 5, vistas 575, likes 2 · miércoles: 6, vistas 481, likes 0 · sábado: 12, vistas 94, likes 0 · viernes: 15, vistas 38, likes 1
- **Por distancia:** 50 a 100 km: 15, vistas 172, likes 0 · hasta 50 km: 6, vistas 131.5, likes 0

### Instagram — 23 piezas · mediana vistas s/d · mediana likes 7

- **Por categoría:** policiales: 23, likes 7
- **Por franja:** madrugada (0-6): 3, likes 9 ⚠️muestra chica · noche (18-24): 20, likes 6.5
- **Por día:** domingo: 5, likes 5 · jueves: 4, likes 12 ⚠️muestra chica · martes: 4, likes 3.5 ⚠️muestra chica · miércoles: 4, likes 4.5 ⚠️muestra chica · sábado: 4, likes 6.5 ⚠️muestra chica · viernes: 2, likes 13.5 ⚠️muestra chica
- **Por distancia:** 50 a 100 km: 17, likes 7 · hasta 50 km: 6, likes 5

_No disponible: Instagram: alcance, reproducciones, guardados, compartidos y retención — falta el permiso instagram_manage_insights en el token. Facebook: alcance (falta read_insights) y los posteos con placa de nacionales (falta pages_read_user_content). Web: vistas por nota — sin integración en este sistema._
_Con menos de 5 piezas por grupo no se saca conclusión (franja, día o categoría)._

## Shorts en Radio del Centro (memoria de 5-7 días)

procesado: 54 · subido, se verifica en la pasada siguiente: 15

## Controles (sin tocar código)

Variables del repo policiales-bsas (Settings → Secrets and variables → Actions → Variables):
- `PUBLICAR_REDES` — sin él, todo simula. `MAX_POLICE_REELS_PER_PASS` — hechos por pasada (3; 0 pausa
  policiales). `POLICE_RADIUS_KM` — radio (100). `INTERCALADO=0` — apaga el intercalado de IG/FB.
- `NACIONALES=0` — nacionales solo simula. `NAC_PASADA_<CATEGORIA>` / `NAC_CUPO_<CATEGORIA>` — variedad por
  pasada / por día. `NAC_INSTAGRAM=0` — nacionales sin Instagram.
- `FILA_15=0` — apaga la fila de 15 minutos compartida (policiales vuelve a 30 min). `FILA_POR_PASADA` (12).
- `IG_POR_PASADA`, `FB_POR_PASADA`, `YT_SHORTS_POR_DIA` — topes por red.
X y TikTok: `DISTRIBUIDOR_ACTIVO`, `CUPO_<ORIGEN>_<RED>`, `INTERCALADO` en el ENV_FILE de social_publisher.
