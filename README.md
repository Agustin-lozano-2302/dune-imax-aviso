# dune-imax-aviso

Cada 15 minutos revisa la cartelera **IMAX THEATRE (Norcenter)** de
[todoshowcase.com](https://www.todoshowcase.com/) y, cuando aparece *Dune: Parte Tres*,
manda una notificación urgente al celular por [ntfy](https://ntfy.sh) con el link de compra.
Después de avisar se apaga solo.

- Canal de ntfy: secreto `NTFY_TOPIC` del repo.
- Probar: Actions → aviso → *Run workflow* (manda un aviso con lo que hay hoy en IMAX).
- Si la página cambia de formato y falla dos veces seguidas, llega un aviso de advertencia.
- Tests: `python -m unittest discover -s tests`
