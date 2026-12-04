# Panel editorial — Diario y Radio
Actualizado: 03/12/2026 23:49 (hora AR). Se rehace al final de cada pasada.

Íconos: ✅ salió · ⏳ esperando otra temática · 🚫 cupo · — no le tocaba · ❌ falló · ⛔ rechazado · ❔ sin confirmar

## Hoy (2026-12-03)

### 22:30 — 4 de 6 hechos policiales
Notas policiales leídas: 62 · fuera del radio: 12 · ubicación pendiente: 0 · repetidas: 1 · armadas: 7

| Hecho | Lugar | YouTube | Web | Facebook | Instagram |
|---|---|---|---|---|---|
| San Andrés de Giles: murió un motociclista tras chocar con un perro | San Andrés de Giles (72.7 km) | ✅ | ✅ | ✅ | ✅ |
| Se prendió fuego un auto de la Municipalidad de Bragado en la Ruta 5 | Bragado (49.3 km) | ✅ | ✅ | ✅ | ✅ |
| Demoraron a un joven de 26 años tras tres allanamientos por venta de e | Chacabuco (91.2 km) | ✅ | ✅ | ✅ | ✅ |
| Recuperaron una moto robada en O'Higgins y apuntan a tres menores | Chacabuco (71.2 km) | ✅ | ✅ | ✅ | ✅ |

**No salieron en esta pasada:**
- Se incendió un auto en la Ruta 5: viajaban funcionarias de Bragado — no apta: El nota_web copia 68 palabras seguidas de la nota original («ante esta situacion se convoco a los servicios de emergencia trabajaron dotaciones de bomb»), aun después de pedir que lo reescriba.
- Secuestran cocaína y drogas de diseño en Junín: un detenido y una mujer imputada — no apta: El nota_web copia 15 palabras seguidas de la nota original («fue aprehendido por infraccion al articulo 5 inciso c de la ley 23 737 tras»), aun después de pedir que lo reescriba.
- Sin datos sobre el hecho en Luján — no apta: No es del temario de policiales (según la IA): El texto está vacío, por lo que no hay información sobre ningún hecho periodístico.

**Fuera del radio de 100 km:**
- Cañuelas (115.9 km) ×4 · Las Flores (149.6 km) ×3 · Pergamino (122.9 km) ×2 · Lincoln (137.8 km) ×1 · Trenque Lauquen (273.4 km) ×1 · Pehuajó (198.5 km) ×1

## Últimos 7 días: volumen por destino

| Origen | YouTube | Web | Facebook (reel/posteo) | FB enlace | Instagram | IG prueba |
|---|---:|---:|---:|---:|---:|---:|
| Policiales | 30 | 31 | 23 | 8 | 31 | 0 |
| Nacionales | 14 | 353 | 0 | 0 | 0 | 57 |

Topes vigentes: policiales 3 hechos por pasada (6 pasadas); nacionales 3 por pasada y 12 por día (1 de las categorías nuevas); X y TikTok en el [panel del distribuidor](https://github.com/dlcchivilcoy/social_publisher/blob/main/state/distribuidor_panel.md).
Ajuste semanal: con esto y las métricas de abajo se decide a mano; nada sube solo.

## Métricas a 24-72 h de publicadas (últimos 7 días)

### YouTube — 40 piezas · mediana vistas 286.5 · mediana likes 0

- **Por categoría:** policiales: 29, vistas 208, likes 0 · virales: 11, vistas 367, likes 1
- **Por franja:** madrugada (0-6): 18, vistas 298, likes 1 · noche (18-24): 22, vistas 204, likes 0
- **Por día:** domingo: 4, vistas 123, likes 0 ⚠️muestra chica · lunes: 6, vistas 88.5, likes 0.5 · martes: 9, vistas 208, likes 1 · miércoles: 5, vistas 329, likes 1 · sábado: 8, vistas 438, likes 0 · viernes: 8, vistas 352.5, likes 0.5
- **Por distancia:** 50 a 100 km: 22, vistas 298, likes 0 · hasta 50 km: 7, vistas 184, likes 0

### Instagram — 31 piezas · mediana vistas s/d · mediana likes 6

- **Por categoría:** policiales: 31, likes 6
- **Por franja:** madrugada (0-6): 7, likes 5 · noche (18-24): 24, likes 6
- **Por día:** domingo: 5, likes 8 · lunes: 6, likes 3.5 · martes: 6, likes 9 · miércoles: 4, likes 4 ⚠️muestra chica · sábado: 6, likes 4.5 · viernes: 4, likes 5 ⚠️muestra chica
- **Por distancia:** 50 a 100 km: 23, likes 6 · hasta 50 km: 8, likes 5.5

_No disponible: Instagram: alcance, reproducciones, guardados, compartidos y retención — falta el permiso instagram_manage_insights en el token. Facebook: alcance (falta read_insights) y los posteos con placa de nacionales (falta pages_read_user_content). Web: vistas por nota — sin integración en este sistema._
_Con menos de 5 piezas por grupo no se saca conclusión (franja, día o categoría)._

## Shorts en Radio del Centro (memoria de 5-7 días)

procesado: 41 · subido, se verifica en la pasada siguiente: 7

## Controles (sin tocar código)

Variables del repo policiales-bsas (Settings → Secrets and variables → Actions → Variables):
- `PUBLICAR_REDES` — sin él, todo simula. `MAX_POLICE_REELS_PER_PASS` — hechos por pasada (3; 0 pausa
  policiales). `POLICE_RADIUS_KM` — radio (100). `INTERCALADO=0` — apaga el intercalado de IG/FB.
- `NACIONALES=0` — nacionales solo simula. `NAC_PASADA_<CATEGORIA>` / `NAC_CUPO_<CATEGORIA>` — variedad por
  pasada / por día. `NAC_INSTAGRAM=0` — nacionales sin Instagram.
- `FILA_15=0` — apaga la fila de 15 minutos compartida (policiales vuelve a 30 min). `FILA_POR_PASADA` (12).
- `IG_POR_PASADA`, `FB_POR_PASADA`, `YT_SHORTS_POR_DIA` — topes por red.
X y TikTok: `DISTRIBUIDOR_ACTIVO`, `CUPO_<ORIGEN>_<RED>`, `INTERCALADO` en el ENV_FILE de social_publisher.
