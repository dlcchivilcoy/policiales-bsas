# Panel editorial — Diario y Radio
Actualizado: 28/12/2026 23:33 (hora AR). Se rehace al final de cada pasada.

Íconos: ✅ salió · ⏳ esperando otra temática · 🚫 cupo · — no le tocaba · ❌ falló · ⛔ rechazado · ❔ sin confirmar

## Hoy (2026-12-28)

### 22:30 — 3 de 6 hechos policiales
Notas policiales leídas: 56 · fuera del radio: 32 · ubicación pendiente: 0 · repetidas: 2 · armadas: 5

| Hecho | Lugar | YouTube | Web | Facebook | Instagram |
|---|---|---|---|---|---|
| Principio de incendio en una confitería del centro de Chacabuco | Chacabuco (50.1 km) | ✅ | ✅ | ✅ | ✅ |
| Se prendió fuego un utilitario Fiat en Bragado y sufrió importantes da | Bragado (49.3 km) | ✅ | ✅ | ✅ | ✅ |
| Choque entre una moto y una bicicleta en la ruta 7 dejó dos heridas | Chacabuco (50.1 km) | ✅ | ✅ | ✅ | ✅ |

**No salieron en esta pasada:**
- Dos mujeres heridas y un conductor borracho con 2,66 de alcohol tras choque en S — no apta: El nota_web copia 18 palabras seguidas de la nota original («agentes de transito confirmo un resultado positivo de 2 66 gramos de alcohol por litro de »), aun después de pedir que lo reescriba.
- Prendió fuego un lavarropas en la calle para cocinar porque se quedó sin gas — no apta: No es del temario de policiales (según la IA): Fue una confusión vecinal sin delito ni lesionados, donde una persona prendió fuego dentro de un lavarropas para cocinar por falta de gas.

**Fuera del radio de 100 km:**
- Junín (91.2 km) ×12 · Pehuajó (198.5 km) ×5 · Pergamino (122.9 km) ×4 · Luján (90.1 km) ×2 · Trenque Lauquen (273.4 km) ×2 · 9 de Julio (99.4 km) ×1 · San Carlos de Bolívar (178.3 km) ×1 · Carlos Casares (146.5 km) ×1 · General Villegas (273.4 km) ×1 · General Pinto (171.5 km) ×1 · Lobos (89.8 km) ×1 · Rojas (101.6 km) ×1

## Últimos 7 días: volumen por destino

| Origen | YouTube | Web | Facebook (reel/posteo) | FB enlace | Instagram | IG prueba |
|---|---:|---:|---:|---:|---:|---:|
| Policiales | 23 | 23 | 23 | 0 | 23 | 0 |
| Nacionales | 63 | 337 | 5 | 0 | 0 | 35 |

Topes vigentes: policiales 3 hechos por pasada (6 pasadas); nacionales 3 por pasada y 12 por día (1 de las categorías nuevas); X y TikTok en el [panel del distribuidor](https://github.com/dlcchivilcoy/social_publisher/blob/main/state/distribuidor_panel.md).
Ajuste semanal: con esto y las métricas de abajo se decide a mano; nada sube solo.

## Métricas a 24-72 h de publicadas (últimos 7 días)

### YouTube — 74 piezas · mediana vistas 230.5 · mediana likes 1

- **Por categoría:** policiales: 58, vistas 489.5, likes 1.5 · virales: 16, vistas 115, likes 1
- **Por franja:** madrugada (0-6): 17, vistas 138, likes 1 · noche (18-24): 36, vistas 726, likes 1 · tarde (12-18): 21, vistas 213, likes 2
- **Por día:** domingo: 11, vistas 92, likes 0 · jueves: 11, vistas 904, likes 2 · martes: 10, vistas 590.5, likes 1.5 · miércoles: 16, vistas 102, likes 1 · sábado: 15, vistas 893, likes 2 · viernes: 11, vistas 967, likes 3
- **Por distancia:** 50 a 100 km: 15, vistas 710, likes 1 · hasta 50 km: 7, vistas 826, likes 1

### Instagram — 21 piezas · mediana vistas s/d · mediana likes 12

- **Por categoría:** policiales: 21, likes 12
- **Por franja:** madrugada (0-6): 1, likes 25 ⚠️muestra chica · noche (18-24): 20, likes 12
- **Por día:** domingo: 2, likes 13 ⚠️muestra chica · jueves: 3, likes 20 ⚠️muestra chica · martes: 4, likes 4 ⚠️muestra chica · miércoles: 5, likes 18 · sábado: 4, likes 12 ⚠️muestra chica · viernes: 3, likes 6 ⚠️muestra chica
- **Por distancia:** 50 a 100 km: 14, likes 16 · hasta 50 km: 7, likes 10

_No disponible: Instagram: alcance, reproducciones, guardados, compartidos y retención — falta el permiso instagram_manage_insights en el token. Facebook: alcance (falta read_insights) y los posteos con placa de nacionales (falta pages_read_user_content). Web: vistas por nota — sin integración en este sistema._
_Con menos de 5 piezas por grupo no se saca conclusión (franja, día o categoría)._

## Shorts en Radio del Centro (memoria de 5-7 días)

procesado: 79 · subido, se verifica en la pasada siguiente: 14

## Controles (sin tocar código)

Variables del repo policiales-bsas (Settings → Secrets and variables → Actions → Variables):
- `PUBLICAR_REDES` — sin él, todo simula. `MAX_POLICE_REELS_PER_PASS` — hechos por pasada (3; 0 pausa
  policiales). `POLICE_RADIUS_KM` — radio (100). `INTERCALADO=0` — apaga el intercalado de IG/FB.
- `NACIONALES=0` — nacionales solo simula. `NAC_PASADA_<CATEGORIA>` / `NAC_CUPO_<CATEGORIA>` — variedad por
  pasada / por día. `NAC_INSTAGRAM=0` — nacionales sin Instagram.
- `FILA_15=0` — apaga la fila de 15 minutos compartida (policiales vuelve a 30 min). `FILA_POR_PASADA` (12).
- `IG_POR_PASADA`, `FB_POR_PASADA`, `YT_SHORTS_POR_DIA` — topes por red.
X y TikTok: `DISTRIBUIDOR_ACTIVO`, `CUPO_<ORIGEN>_<RED>`, `INTERCALADO` en el ENV_FILE de social_publisher.
