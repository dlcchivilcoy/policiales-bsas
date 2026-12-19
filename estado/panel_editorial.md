# Panel editorial — Diario y Radio
Actualizado: 18/12/2026 23:19 (hora AR). Se rehace al final de cada pasada.

Íconos: ✅ salió · ⏳ esperando otra temática · 🚫 cupo · — no le tocaba · ❌ falló · ⛔ rechazado · ❔ sin confirmar

## Hoy (2026-12-18)

### 22:30 — 2 de 6 hechos policiales
Notas policiales leídas: 55 · fuera del radio: 35 · ubicación pendiente: 0 · repetidas: 0 · armadas: 7

| Hecho | Lugar | YouTube | Web | Facebook | Instagram |
|---|---|---|---|---|---|
| Choque de motos en Bragado: un herido hospitalizado y un conductor fug | Bragado (49.3 km) | ✅ | ✅ | ✅ | ✅ |
| Se prendió fuego una camioneta Chevrolet esta madrugada en Chacabuco | Chacabuco (50.1 km) | ✅ | ✅ | ✅ | ✅ |

**No salieron en esta pasada:**
- Pidieron ayuda para una mujer lesionada en Chacabuco — no apta: No es del temario de policiales (según la IA): El hecho central es un pedido de ayuda comunitaria o de salud, no un delito ni un siniestro vial con impacto penal.
- Anuncian cortes programados de energía en Chacabuco — no apta: No es del temario de policiales (según la IA): Cortes programados de energía
- Demoraron a un hombre en la ciudad — no apta: No es del temario de policiales (según la IA): La nota trata sobre una demora policial sin mayores detalles de un hecho delictivo grave o de impacto
- El Senado aprobó nombramientos judiciales que alcanzan a la región — no apta: No es del temario de policiales (según la IA): Designaciones y pliegos judiciales en la Legislatura
- Denunciaron el robo de mercadería a un transportista — no apta: No es del temario de policiales (según la IA): La nota trata sobre una denuncia de robo de mercadería realizada por un transportista, pero no contiene información suficiente sobre el hecho ni detalles clave.

**Fuera del radio de 100 km:**
- Junín (91.2 km) ×10 · 9 de Julio (99.4 km) ×6 · Pergamino (122.9 km) ×5 · Las Flores (149.6 km) ×4 · San Carlos de Bolívar (178.3 km) ×2 · Luján (90.1 km) ×2 · Pehuajó (198.5 km) ×2 · San Antonio de Areco (88.2 km) ×2 · General Villegas (273.4 km) ×1 · Lincoln (137.8 km) ×1

## Últimos 7 días: volumen por destino

| Origen | YouTube | Web | Facebook (reel/posteo) | FB enlace | Instagram | IG prueba |
|---|---:|---:|---:|---:|---:|---:|
| Policiales | 20 | 22 | 22 | 0 | 22 | 0 |
| Nacionales | 69 | 372 | 0 | 0 | 0 | 44 |

Topes vigentes: policiales 3 hechos por pasada (6 pasadas); nacionales 3 por pasada y 12 por día (1 de las categorías nuevas); X y TikTok en el [panel del distribuidor](https://github.com/dlcchivilcoy/social_publisher/blob/main/state/distribuidor_panel.md).
Ajuste semanal: con esto y las métricas de abajo se decide a mano; nada sube solo.

## Métricas a 24-72 h de publicadas (últimos 7 días)

### YouTube — 83 piezas · mediana vistas 49 · mediana likes 0

- **Por categoría:** policiales: 62, vistas 63, likes 0 · virales: 21, vistas 22, likes 0
- **Por franja:** madrugada (0-6): 24, vistas 23.5, likes 0 · noche (18-24): 40, vistas 80, likes 0 · tarde (12-18): 19, vistas 29, likes 0
- **Por día:** domingo: 12, vistas 126, likes 1 · jueves: 16, vistas 15.5, likes 0 · lunes: 15, vistas 53, likes 0 · martes: 11, vistas 49, likes 0 · miércoles: 17, vistas 38, likes 1 · sábado: 12, vistas 94, likes 0
- **Por distancia:** 50 a 100 km: 15, vistas 103, likes 0 · hasta 50 km: 7, vistas 88, likes 0

### Instagram — 24 piezas · mediana vistas s/d · mediana likes 5.5

- **Por categoría:** policiales: 24, likes 5.5
- **Por franja:** madrugada (0-6): 3, likes 8 ⚠️muestra chica · noche (18-24): 21, likes 5
- **Por día:** domingo: 5, likes 5 · jueves: 4, likes 3.5 ⚠️muestra chica · lunes: 4, likes 8 ⚠️muestra chica · martes: 3, likes 8 ⚠️muestra chica · miércoles: 4, likes 1.5 ⚠️muestra chica · sábado: 4, likes 6.5 ⚠️muestra chica
- **Por distancia:** 50 a 100 km: 17, likes 5 · hasta 50 km: 7, likes 7

_No disponible: Instagram: alcance, reproducciones, guardados, compartidos y retención — falta el permiso instagram_manage_insights en el token. Facebook: alcance (falta read_insights) y los posteos con placa de nacionales (falta pages_read_user_content). Web: vistas por nota — sin integración en este sistema._
_Con menos de 5 piezas por grupo no se saca conclusión (franja, día o categoría)._

## Shorts en Radio del Centro (memoria de 5-7 días)

procesado: 92 · subido, se verifica en la pasada siguiente: 10

## Controles (sin tocar código)

Variables del repo policiales-bsas (Settings → Secrets and variables → Actions → Variables):
- `PUBLICAR_REDES` — sin él, todo simula. `MAX_POLICE_REELS_PER_PASS` — hechos por pasada (3; 0 pausa
  policiales). `POLICE_RADIUS_KM` — radio (100). `INTERCALADO=0` — apaga el intercalado de IG/FB.
- `NACIONALES=0` — nacionales solo simula. `NAC_PASADA_<CATEGORIA>` / `NAC_CUPO_<CATEGORIA>` — variedad por
  pasada / por día. `NAC_INSTAGRAM=0` — nacionales sin Instagram.
- `FILA_15=0` — apaga la fila de 15 minutos compartida (policiales vuelve a 30 min). `FILA_POR_PASADA` (12).
- `IG_POR_PASADA`, `FB_POR_PASADA`, `YT_SHORTS_POR_DIA` — topes por red.
X y TikTok: `DISTRIBUIDOR_ACTIVO`, `CUPO_<ORIGEN>_<RED>`, `INTERCALADO` en el ENV_FILE de social_publisher.
