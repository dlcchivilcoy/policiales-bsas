# Panel editorial — Diario y Radio
Actualizado: 01/12/2026 23:47 (hora AR). Se rehace al final de cada pasada.

Íconos: ✅ salió · ⏳ esperando otra temática · 🚫 cupo · — no le tocaba · ❌ falló · ⛔ rechazado · ❔ sin confirmar

## Hoy (2026-12-01)

### 22:30 — 4 de 6 hechos policiales
Notas policiales leídas: 66 · fuera del radio: 20 · ubicación pendiente: 0 · repetidas: 0 · armadas: 8

| Hecho | Lugar | YouTube | Web | Facebook | Instagram |
|---|---|---|---|---|---|
| Emiten alerta amarilla por vientos fuertes con ráfagas de hasta 70 km/ | Mercedes (60.3 km) | ✅ | ✅ | ✅ | ✅ |
| Detuvieron en el centro a dos hombres armados y con pedido de captura | San Andrés de Giles (72.7 km) | ✅ | ✅ | ✅ | ✅ |
| Choque bajo la lluvia en Alem y España: un motociclista al hospital | Bragado (49.3 km) | ✅ | ✅ | ✅ | ✅ |
| Chocó contra una vaca en la Ruta 46 y destrozó su camioneta | Chacabuco (61.1 km) | ✅ | ✅ | ✅ | ✅ |

**No salieron en esta pasada:**
- Sin datos sobre el hecho — no apta: No es del temario de policiales (según la IA): La nota no contiene información sobre un hecho policial o accidente vial, ya que el texto está vacío.
- Herido grave tras chocar un camión y un utilitario en la Ruta 5 en Mercedes — no apta: El nota_web copia 46 palabras seguidas de la nota original («policia cientifica defensa civil y agentes de la concesionaria vial debido al operativo de»), aun después de pedir que lo reescriba.
- Herido grave tras chocar un camión y un utilitario en la Ruta 5 — no apta: El nota_web copia 15 palabras seguidas de la nota original («circulaba en sentido mercedes suipacha cuando impacto contra el lateral izquierdo del furg»), aun después de pedir que lo reescriba.
- Detuvieron a una pareja en el barrio San Cayetano — no apta: No es del temario de policiales (según la IA): El material provisto está vacío y no contiene información sobre el hecho policial mencionado en el título.

**Fuera del radio de 100 km:**
- Cañuelas (115.9 km) ×4 · Pergamino (122.9 km) ×4 · Carlos Casares (146.5 km) ×2 · Pehuajó (198.5 km) ×2 · Rojas (101.6 km) ×2 · Trenque Lauquen (273.4 km) ×2 · General Villegas (273.4 km) ×1 · Lincoln (137.8 km) ×1 · San Carlos de Bolívar (178.3 km) ×1 · Altos Pampa (257.7 km) ×1

## Últimos 7 días: volumen por destino

| Origen | YouTube | Web | Facebook (reel/posteo) | FB enlace | Instagram | IG prueba |
|---|---:|---:|---:|---:|---:|---:|
| Policiales | 29 | 30 | 23 | 7 | 31 | 0 |
| Nacionales | 19 | 356 | 0 | 0 | 0 | 49 |

Topes vigentes: policiales 3 hechos por pasada (6 pasadas); nacionales 3 por pasada y 12 por día (1 de las categorías nuevas); X y TikTok en el [panel del distribuidor](https://github.com/dlcchivilcoy/social_publisher/blob/main/state/distribuidor_panel.md).
Ajuste semanal: con esto y las métricas de abajo se decide a mano; nada sube solo.

## Métricas a 24-72 h de publicadas (últimos 7 días)

### YouTube — 43 piezas · mediana vistas 184 · mediana likes 0

- **Por categoría:** policiales: 27, vistas 179, likes 0 · virales: 16, vistas 352.5, likes 1.5
- **Por franja:** madrugada (0-6): 22, vistas 319.5, likes 1 · noche (18-24): 21, vistas 179, likes 0
- **Por día:** domingo: 4, vistas 123, likes 0 ⚠️muestra chica · jueves: 8, vistas 387, likes 0.5 · lunes: 6, vistas 88.5, likes 0.5 · miércoles: 9, vistas 131, likes 1 · sábado: 8, vistas 438, likes 0 · viernes: 8, vistas 352.5, likes 0.5
- **Por distancia:** 50 a 100 km: 23, vistas 157, likes 0 · hasta 50 km: 4, vistas 181.5, likes 0 ⚠️muestra chica

### Instagram — 29 piezas · mediana vistas s/d · mediana likes 6

- **Por categoría:** policiales: 29, likes 6
- **Por franja:** madrugada (0-6): 6, likes 7.5 · noche (18-24): 23, likes 6
- **Por día:** domingo: 5, likes 8 · jueves: 4, likes 8.5 ⚠️muestra chica · lunes: 6, likes 3.5 · miércoles: 4, likes 6.5 ⚠️muestra chica · sábado: 6, likes 4.5 · viernes: 4, likes 5 ⚠️muestra chica
- **Por distancia:** 50 a 100 km: 24, likes 6 · hasta 50 km: 5, likes 3

_No disponible: Instagram: alcance, reproducciones, guardados, compartidos y retención — falta el permiso instagram_manage_insights en el token. Facebook: alcance (falta read_insights) y los posteos con placa de nacionales (falta pages_read_user_content). Web: vistas por nota — sin integración en este sistema._
_Con menos de 5 piezas por grupo no se saca conclusión (franja, día o categoría)._

## Shorts en Radio del Centro (memoria de 5-7 días)

procesado: 42 · subido, se verifica en la pasada siguiente: 7

## Controles (sin tocar código)

Variables del repo policiales-bsas (Settings → Secrets and variables → Actions → Variables):
- `PUBLICAR_REDES` — sin él, todo simula. `MAX_POLICE_REELS_PER_PASS` — hechos por pasada (3; 0 pausa
  policiales). `POLICE_RADIUS_KM` — radio (100). `INTERCALADO=0` — apaga el intercalado de IG/FB.
- `NACIONALES=0` — nacionales solo simula. `NAC_PASADA_<CATEGORIA>` / `NAC_CUPO_<CATEGORIA>` — variedad por
  pasada / por día. `NAC_INSTAGRAM=0` — nacionales sin Instagram.
- `FILA_15=0` — apaga la fila de 15 minutos compartida (policiales vuelve a 30 min). `FILA_POR_PASADA` (12).
- `IG_POR_PASADA`, `FB_POR_PASADA`, `YT_SHORTS_POR_DIA` — topes por red.
X y TikTok: `DISTRIBUIDOR_ACTIVO`, `CUPO_<ORIGEN>_<RED>`, `INTERCALADO` en el ENV_FILE de social_publisher.
