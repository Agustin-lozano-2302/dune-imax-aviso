# dune-imax-aviso

Revisa la cartelera **IMAX THEATRE (Norcenter)** de
[todoshowcase.com](https://www.todoshowcase.com/) y, cuando aparece una película de Dune
(*Parte 1*, *Parte 2* o *Parte 3*), manda una notificación urgente al celular por
[ntfy](https://ntfy.sh) con el link de compra.

- Cada parte se avisa una sola vez; las ya avisadas quedan en `avisados.json`
  (el workflow lo actualiza solo). Para volver a avisar una parte, sacala de ahí.
- Un "Dune" a secas cuenta como Parte 1. Una maratón/función doble avisa aparte, como `maratón`.
- Cuando las tres partes están avisadas, el chequeo se apaga solo.
- Canal de ntfy: secreto `NTFY_TOPIC` del repo.
- Probar: Actions → aviso → *Run workflow* → tildar *prueba* (manda lo que hay hoy en IMAX).
- Si la página cambia de formato y falla dos veces seguidas, llega un aviso de advertencia.
- Tests: `python -m unittest discover -s tests`

## Frecuencia

El `schedule` de GitHub Actions no se cumple: aunque diga cada 5 minutos, GitHub lo
corre cada 4-6 horas. Para chequear seguido, un servicio externo (p. ej.
[cron-job.org](https://cron-job.org)) dispara el workflow cada 5 minutos:

- `POST https://api.github.com/repos/Agustin-lozano-2302/dune-imax-aviso/actions/workflows/aviso.yml/dispatches`
- Headers: `Authorization: Bearer <token>`, `Accept: application/vnd.github+json`
- Body: `{"ref":"main","inputs":{"prueba":"false"}}`
- Token: *fine-grained* con acceso solo a este repo y permiso **Actions: Read and write**.

El repo es público, así que los minutos de Actions no tienen límite.
