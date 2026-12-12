# Panel editorial — Diario y Radio
Actualizado: 11/12/2026 23:19 (hora AR). Se rehace al final de cada pasada.

Íconos: ✅ salió · ⏳ esperando otra temática · 🚫 cupo · — no le tocaba · ❌ falló · ⛔ rechazado · ❔ sin confirmar

## Hoy (2026-12-11)

### 22:30 — 2 de 6 hechos policiales
Notas policiales leídas: 60 · fuera del radio: 40 · ubicación pendiente: 0 · repetidas: 1 · armadas: 3

| Hecho | Lugar | YouTube | Web | Facebook | Instagram |
|---|---|---|---|---|---|
| Un jubilado de 87 años murió tras ser atacado por tres perros pitbull  | Chacabuco (50.1 km) | ✅ | ✅ | ✅ | ✅ |
| Piden seis años de prisión para Francisco Stechina por la muerte de Ra | Chacabuco (50.1 km) | ✅ | ✅ | ✅ | ✅ |

**No salieron en esta pasada:**
- Quejas, disturbios y un traslado al hospital en la madrugada de Chacabuco — no apta: No es del temario de policiales (según la IA): La nota recopila varios incidentes menores y reclamos nocturnos sin constituir un delito grave o hecho policial de relevancia central.

**Fuera del radio de 100 km:**
- Junín (91.2 km) ×13 · 9 de Julio (99.4 km) ×5 · Trenque Lauquen (273.4 km) ×5 · Pehuajó (198.5 km) ×3 · General Villegas (273.4 km) ×2 · Las Flores (149.6 km) ×2 · Roque Pérez (83.7 km) ×2 · Arrecifes (92.6 km) ×1 · San Carlos de Bolívar (178.3 km) ×1 · Cañuelas (115.9 km) ×1 · Carlos Casares (146.5 km) ×1 · Pergamino (122.9 km) ×1 · Rojas (101.6 km) ×1 · Saladillo (85.3 km) ×1 · San Miguel del Monte (126.0 km) ×1

## Últimos 7 días: volumen por destino

| Origen | YouTube | Web | Facebook (reel/posteo) | FB enlace | Instagram | IG prueba |
|---|---:|---:|---:|---:|---:|---:|
| Policiales | 23 | 23 | 14 | 9 | 24 | 0 |
| Nacionales | 25 | 342 | 0 | 0 | 0 | 60 |

Topes vigentes: policiales 3 hechos por pasada (6 pasadas); nacionales 3 por pasada y 12 por día (1 de las categorías nuevas); X y TikTok en el [panel del distribuidor](https://github.com/dlcchivilcoy/social_publisher/blob/main/state/distribuidor_panel.md).
Ajuste semanal: con esto y las métricas de abajo se decide a mano; nada sube solo.

## Métricas a 24-72 h de publicadas (últimos 7 días)

### YouTube — 39 piezas · mediana vistas 119 · mediana likes 0

- **Por categoría:** policiales: 27, vistas 119, likes 0 · virales: 12, vistas 36, likes 0
- **Por franja:** madrugada (0-6): 17, vistas 46, likes 0 · noche (18-24): 22, vistas 119, likes 0
- **Por día:** domingo: 6, vistas 11, likes 0 · jueves: 6, vistas 163, likes 0.5 · lunes: 7, vistas 66, likes 0 · martes: 5, vistas 575, likes 2 · miércoles: 6, vistas 481, likes 0 · sábado: 7, vistas 20, likes 0 · viernes: 2, vistas 95.5, likes 0 ⚠️muestra chica
- **Por distancia:** 50 a 100 km: 22, vistas 84.5, likes 0 · hasta 50 km: 5, vistas 359, likes 0

### Instagram — 28 piezas · mediana vistas s/d · mediana likes 5.5

- **Por categoría:** policiales: 28, likes 5.5
- **Por franja:** madrugada (0-6): 5, likes 5 · noche (18-24): 23, likes 6
- **Por día:** domingo: 4, likes 3.5 ⚠️muestra chica · jueves: 4, likes 12 ⚠️muestra chica · lunes: 6, likes 5 · martes: 4, likes 3.5 ⚠️muestra chica · miércoles: 4, likes 4.5 ⚠️muestra chica · sábado: 4, likes 7 ⚠️muestra chica · viernes: 2, likes 4.5 ⚠️muestra chica
- **Por distancia:** 50 a 100 km: 23, likes 5 · hasta 50 km: 5, likes 9

_No disponible: Instagram: alcance, reproducciones, guardados, compartidos y retención — falta el permiso instagram_manage_insights en el token. Facebook: alcance (falta read_insights) y los posteos con placa de nacionales (falta pages_read_user_content). Web: vistas por nota — sin integración en este sistema._
_Con menos de 5 piezas por grupo no se saca conclusión (franja, día o categoría)._

## Shorts en Radio del Centro (memoria de 5-7 días)

procesado: 37 · subido, se verifica en la pasada siguiente: 15

## Controles (sin tocar código)

Variables del repo policiales-bsas (Settings → Secrets and variables → Actions → Variables):
- `PUBLICAR_REDES` — sin él, todo simula. `MAX_POLICE_REELS_PER_PASS` — hechos por pasada (3; 0 pausa
  policiales). `POLICE_RADIUS_KM` — radio (100). `INTERCALADO=0` — apaga el intercalado de IG/FB.
- `NACIONALES=0` — nacionales solo simula. `NAC_PASADA_<CATEGORIA>` / `NAC_CUPO_<CATEGORIA>` — variedad por
  pasada / por día. `NAC_INSTAGRAM=0` — nacionales sin Instagram.
- `FILA_15=0` — apaga la fila de 15 minutos compartida (policiales vuelve a 30 min). `FILA_POR_PASADA` (12).
- `IG_POR_PASADA`, `FB_POR_PASADA`, `YT_SHORTS_POR_DIA` — topes por red.
X y TikTok: `DISTRIBUIDOR_ACTIVO`, `CUPO_<ORIGEN>_<RED>`, `INTERCALADO` en el ENV_FILE de social_publisher.
