# Panel editorial — Diario y Radio
Actualizado: 23/12/2026 23:48 (hora AR). Se rehace al final de cada pasada.

Íconos: ✅ salió · ⏳ esperando otra temática · 🚫 cupo · — no le tocaba · ❌ falló · ⛔ rechazado · ❔ sin confirmar

## Hoy (2026-12-23)

### 22:30 — 4 de 6 hechos policiales
Notas policiales leídas: 67 · fuera del radio: 40 · ubicación pendiente: 0 · repetidas: 0 · armadas: 8

| Hecho | Lugar | YouTube | Web | Facebook | Instagram |
|---|---|---|---|---|---|
| Un menor de 15 años resultó herido tras chocar en moto contra una cami | Bragado (49.3 km) | ✅ | ✅ | ✅ | ✅ |
| Recuperan dos motos robadas y demoran a dos menores en Chacabuco | Chacabuco (50.1 km) | ✅ | ✅ | ✅ | ✅ |
| Robaron una moto Gilera Smash azul en la madrugada de Chacabuco | Chacabuco (50.1 km) | ✅ | ✅ | ✅ | ✅ |
| Choque entre dos vehículos en Balcarce y Belgrano este miércoles 23 | Bragado (49.3 km) | ✅ | ✅ | ✅ | ✅ |

**No salieron en esta pasada:**
- Adolescentes ladrones en una ciudad cercana a Chacabuco — no apta: No es del temario de policiales (según la IA): La nota hace referencia a un hecho delictivo ocurrido en una ciudad cercana y no especifica el caso central ni aporta datos concretos.
- Confusa situación en un domicilio de Chacabuco — no apta: No es del temario de policiales (según la IA): El hecho central es una confusa situación doméstica sin delito confirmado, operativo policial, imputación ni causa penal en curso.
- Le robaron a una vecina de Chacabuco — no apta: No es del temario de policiales (según la IA): La nota es extremadamente genérica y no aporta información sobre un hecho delictivo concreto.
- Doscientos despedidos en una empresa vinculada a Chacabuco — no apta: No es del temario de policiales (según la IA): Despidos en una empresa vinculada a Chacabuco

**Fuera del radio de 100 km:**
- Pergamino (122.9 km) ×9 · Las Flores (149.6 km) ×8 · Junín (91.2 km) ×7 · General Villegas (273.4 km) ×5 · Pehuajó (198.5 km) ×3 · Lobos (89.8 km) ×2 · Cañuelas (115.9 km) ×1 · Carlos Casares (146.5 km) ×1 · Roque Pérez (83.7 km) ×1 · Rojas (101.6 km) ×1 · San Andrés de Giles (72.7 km) ×1 · San Antonio de Areco (88.2 km) ×1

## Últimos 7 días: volumen por destino

| Origen | YouTube | Web | Facebook (reel/posteo) | FB enlace | Instagram | IG prueba |
|---|---:|---:|---:|---:|---:|---:|
| Policiales | 17 | 17 | 17 | 0 | 17 | 0 |
| Nacionales | 63 | 353 | 0 | 0 | 0 | 43 |

Topes vigentes: policiales 3 hechos por pasada (6 pasadas); nacionales 3 por pasada y 12 por día (1 de las categorías nuevas); X y TikTok en el [panel del distribuidor](https://github.com/dlcchivilcoy/social_publisher/blob/main/state/distribuidor_panel.md).
Ajuste semanal: con esto y las métricas de abajo se decide a mano; nada sube solo.

## Métricas a 24-72 h de publicadas (últimos 7 días)

### YouTube — 69 piezas · mediana vistas 207 · mediana likes 1

- **Por categoría:** policiales: 52, vistas 260, likes 1 · virales: 17, vistas 44, likes 1
- **Por franja:** madrugada (0-6): 19, vistas 44, likes 1 · noche (18-24): 32, vistas 556, likes 1 · tarde (12-18): 18, vistas 59.5, likes 0.5
- **Por día:** domingo: 14, vistas 616.5, likes 3 · jueves: 17, vistas 16, likes 0 · lunes: 7, vistas 550, likes 5 · martes: 10, vistas 590.5, likes 1.5 · sábado: 11, vistas 482, likes 1 · viernes: 10, vistas 295, likes 1
- **Por distancia:** 50 a 100 km: 15, vistas 550, likes 0 · hasta 50 km: 2, vistas 448, likes 0.5 ⚠️muestra chica

### Instagram — 17 piezas · mediana vistas s/d · mediana likes 5

- **Por categoría:** policiales: 17, likes 5
- **Por franja:** madrugada (0-6): 2, likes 11 ⚠️muestra chica · noche (18-24): 15, likes 5
- **Por día:** domingo: 1, likes 11 ⚠️muestra chica · jueves: 5, likes 4 · lunes: 1, likes 19 ⚠️muestra chica · martes: 4, likes 4 ⚠️muestra chica · sábado: 4, likes 5.5 ⚠️muestra chica · viernes: 2, likes 4 ⚠️muestra chica
- **Por distancia:** 50 a 100 km: 15, likes 5 · hasta 50 km: 2, likes 11.5 ⚠️muestra chica

_No disponible: Instagram: alcance, reproducciones, guardados, compartidos y retención — falta el permiso instagram_manage_insights en el token. Facebook: alcance (falta read_insights) y los posteos con placa de nacionales (falta pages_read_user_content). Web: vistas por nota — sin integración en este sistema._
_Con menos de 5 piezas por grupo no se saca conclusión (franja, día o categoría)._

## Shorts en Radio del Centro (memoria de 5-7 días)

procesado: 78 · subido, se verifica en la pasada siguiente: 15

## Controles (sin tocar código)

Variables del repo policiales-bsas (Settings → Secrets and variables → Actions → Variables):
- `PUBLICAR_REDES` — sin él, todo simula. `MAX_POLICE_REELS_PER_PASS` — hechos por pasada (3; 0 pausa
  policiales). `POLICE_RADIUS_KM` — radio (100). `INTERCALADO=0` — apaga el intercalado de IG/FB.
- `NACIONALES=0` — nacionales solo simula. `NAC_PASADA_<CATEGORIA>` / `NAC_CUPO_<CATEGORIA>` — variedad por
  pasada / por día. `NAC_INSTAGRAM=0` — nacionales sin Instagram.
- `FILA_15=0` — apaga la fila de 15 minutos compartida (policiales vuelve a 30 min). `FILA_POR_PASADA` (12).
- `IG_POR_PASADA`, `FB_POR_PASADA`, `YT_SHORTS_POR_DIA` — topes por red.
X y TikTok: `DISTRIBUIDOR_ACTIVO`, `CUPO_<ORIGEN>_<RED>`, `INTERCALADO` en el ENV_FILE de social_publisher.
