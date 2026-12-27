# Panel editorial — Diario y Radio
Actualizado: 26/12/2026 23:47 (hora AR). Se rehace al final de cada pasada.

Íconos: ✅ salió · ⏳ esperando otra temática · 🚫 cupo · — no le tocaba · ❌ falló · ⛔ rechazado · ❔ sin confirmar

## Hoy (2026-12-26)

### 22:30 — 4 de 6 hechos policiales
Notas policiales leídas: 49 · fuera del radio: 34 · ubicación pendiente: 0 · repetidas: 3 · armadas: 5

| Hecho | Lugar | YouTube | Web | Facebook | Instagram |
|---|---|---|---|---|---|
| Un joven de 21 años herido tras un choque entre una camioneta y un aut | Chacabuco (50.1 km) | ✅ | ✅ | ✅ | ✅ |
| Fuego destruyó una cosechadora y un campo de trigo en la Ruta 7 | Chacabuco (50.1 km) | ✅ | ✅ | ✅ | ✅ |
| Murió un hombre de 76 años tras una feroz pelea familiar en el Barrio  | Chacabuco (50.1 km) | ✅ | ✅ | ✅ | ✅ |
| Choque y vuelco en la Ruta 5: un hombre herido levemente el 26/12/2026 | Bragado (28.1 km) | ✅ | ✅ | ✅ | ✅ |

**No salieron en esta pasada:**
- Accidente en la ruta 7 en Chacabuco — no apta: No es del temario de policiales (según la IA): Falta el texto de la nota para procesar el hecho policial.

**Fuera del radio de 100 km:**
- Junín (91.2 km) ×9 · Pergamino (122.9 km) ×7 · 9 de Julio (99.4 km) ×4 · Arrecifes (92.6 km) ×4 · Pehuajó (198.5 km) ×4 · San Carlos de Bolívar (178.3 km) ×3 · Carlos Casares (146.5 km) ×1 · General Villegas (273.4 km) ×1 · Saladillo (85.3 km) ×1

## Últimos 7 días: volumen por destino

| Origen | YouTube | Web | Facebook (reel/posteo) | FB enlace | Instagram | IG prueba |
|---|---:|---:|---:|---:|---:|---:|
| Policiales | 20 | 20 | 20 | 0 | 20 | 0 |
| Nacionales | 63 | 339 | 5 | 0 | 0 | 38 |

Topes vigentes: policiales 3 hechos por pasada (6 pasadas); nacionales 3 por pasada y 12 por día (1 de las categorías nuevas); X y TikTok en el [panel del distribuidor](https://github.com/dlcchivilcoy/social_publisher/blob/main/state/distribuidor_panel.md).
Ajuste semanal: con esto y las métricas de abajo se decide a mano; nada sube solo.

## Métricas a 24-72 h de publicadas (últimos 7 días)

### YouTube — 69 piezas · mediana vistas 550 · mediana likes 2

- **Por categoría:** policiales: 57, vistas 550, likes 2 · virales: 12, vistas 674, likes 5
- **Por franja:** madrugada (0-6): 13, vistas 471, likes 5 · noche (18-24): 34, vistas 726, likes 1.5 · tarde (12-18): 22, vistas 210, likes 2
- **Por día:** domingo: 14, vistas 616.5, likes 3 · jueves: 11, vistas 904, likes 2 · lunes: 7, vistas 550, likes 5 · martes: 10, vistas 590.5, likes 1.5 · miércoles: 16, vistas 102, likes 1 · viernes: 11, vistas 967, likes 3
- **Por distancia:** 50 a 100 km: 11, vistas 550, likes 1 · hasta 50 km: 6, vistas 851.5, likes 1

### Instagram — 17 piezas · mediana vistas s/d · mediana likes 16

- **Por categoría:** policiales: 17, likes 16
- **Por franja:** madrugada (0-6): 1, likes 25 ⚠️muestra chica · noche (18-24): 16, likes 13.5
- **Por día:** domingo: 1, likes 11 ⚠️muestra chica · jueves: 3, likes 20 ⚠️muestra chica · lunes: 1, likes 19 ⚠️muestra chica · martes: 4, likes 4 ⚠️muestra chica · miércoles: 5, likes 18 · viernes: 3, likes 6 ⚠️muestra chica
- **Por distancia:** 50 a 100 km: 11, likes 19 · hasta 50 km: 6, likes 11

_No disponible: Instagram: alcance, reproducciones, guardados, compartidos y retención — falta el permiso instagram_manage_insights en el token. Facebook: alcance (falta read_insights) y los posteos con placa de nacionales (falta pages_read_user_content). Web: vistas por nota — sin integración en este sistema._
_Con menos de 5 piezas por grupo no se saca conclusión (franja, día o categoría)._

## Shorts en Radio del Centro (memoria de 5-7 días)

procesado: 75 · subido, se verifica en la pasada siguiente: 15

## Controles (sin tocar código)

Variables del repo policiales-bsas (Settings → Secrets and variables → Actions → Variables):
- `PUBLICAR_REDES` — sin él, todo simula. `MAX_POLICE_REELS_PER_PASS` — hechos por pasada (3; 0 pausa
  policiales). `POLICE_RADIUS_KM` — radio (100). `INTERCALADO=0` — apaga el intercalado de IG/FB.
- `NACIONALES=0` — nacionales solo simula. `NAC_PASADA_<CATEGORIA>` / `NAC_CUPO_<CATEGORIA>` — variedad por
  pasada / por día. `NAC_INSTAGRAM=0` — nacionales sin Instagram.
- `FILA_15=0` — apaga la fila de 15 minutos compartida (policiales vuelve a 30 min). `FILA_POR_PASADA` (12).
- `IG_POR_PASADA`, `FB_POR_PASADA`, `YT_SHORTS_POR_DIA` — topes por red.
X y TikTok: `DISTRIBUIDOR_ACTIVO`, `CUPO_<ORIGEN>_<RED>`, `INTERCALADO` en el ENV_FILE de social_publisher.
