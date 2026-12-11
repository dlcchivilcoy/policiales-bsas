# Vigía de lo publicado y de los vencimientos

Desde el 11/12/2026. Manda un mail **solo si encuentra algo**. Si no llega nada, está todo normal.

## Qué mira

**13:00, la pasada del mediodía.** Revisa si salió lo de la madrugada y la mañana de hoy en:
- Instagram y Facebook de @diarioyradio;
- Instagram y Facebook de @diarioyradioagro;
- los Shorts del canal de YouTube de Radio del Centro.

**00:40, la pasada de la noche.** Revisa el día que terminó:
- La tarde, la noche y el total del día, en las mismas cuentas.
- Las historias de Instagram del diario y de agro. Instagram solo muestra las últimas 24 horas, así que lo normal se arma con lo que el vigía anota cada noche en `estado/vigia.json`.
- Los Shorts programados que siguen en privado más de 2 horas después de su hora.
- Las corridas de GitHub de social_publisher y policiales-bsas. Si un flujo que corre seguido corrió menos del 40 % de lo normal, es que cron-job.org o el Apps Script dejaron de dispararlo. También avisa si un flujo falló 3 veces o más.
- Los vencimientos:
  - tokens de Meta (`debug_token`): si el token es válido, cuándo vence y cuándo vence el acceso a datos;
  - tokens de YouTube: si Google todavía acepta el refresh token;
  - token de Cloudflare;
  - fechas cargadas a mano en `VENCIMIENTOS_FIJOS` de `run.py`: Buffer y el PAT de cron-job.org.

## Qué es "lo normal"

Es la mediana de los mismos días de las semanas anteriores:
- de lunes a viernes, se compara con los 10 días hábiles anteriores;
- sábados y domingos, con los findes de las últimas 4 semanas.

Si se cambia una grilla a propósito, el vigía avisa una vez y en unos días se acomoda solo.

Los umbrales están arriba de todo en `analisis.py`:
- **Franja (6 horas):** si lo normal son 4 o más y no salió nada, es FALLA. Si salió menos de un tercio de lo normal (cuando lo normal son 6 o más), es AVISO.
- **Día completo:** por debajo del 40 % de lo normal es FALLA; por debajo del 65 %, AVISO.
- **Vencimientos:** avisa desde 15 días antes, una vez por semana. La última semana es FALLA todos los días.

Se calibró con 4 semanas reales (13/11 → 10/12/2026), unas 200 revisiones. Dio un solo aviso: la noche de Facebook del diario bajó de 13 a 4 el 30/11 y quedó así, o sea que fue un cambio real.

## Cómo se usa

```
python -m vigia.run --noche --simular                 # el día de ayer, sin mandar mail
python -m vigia.run --mediodia --simular              # hoy hasta el mediodía
python -m vigia.run --noche --simular --dia 2026-12-10
python tools/test_vigia.py                            # pruebas sin red
```

En la nube corre en `.github/workflows/vigia.yml`, con el `schedule:` de GitHub y no con cron-job.org: si cron-job.org se cae, el vigía tiene que seguir andando para avisarlo.

- **Mail:** se manda con `MAIL_FROM` y `MAIL_APP_PASSWORD`, que son secrets del repo. El destinatario es la variable `VIGIA_MAIL_A`; si no está cargada, va a `MAIL_FROM`.
- **Si no puede mandar el mail y hay una FALLA,** la corrida termina en error para que GitHub avise igual.
- **Para apagarlo:** cargar la variable del repo `VIGIA=0`.

**Seguridad:** en Meta el token viaja en la URL, así que todo error pasa por `fuentes._limpio()` antes de imprimirse. Si no, el token terminaría en el log público del repo.
