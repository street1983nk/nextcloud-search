# Issue-Entwurf: 412 als Instanzzustand behandeln (NACH dem 1.7.2-Release posten)

Herkunft: Sekundaerbefund aus 47-11 (47-AUDIT.md, CI shared-storage-64 auf stable33).
Entscheid E-47-14: nicht im Hotfix 1.7.2, eigenes Issue danach. Posten erst nach
Owner-Freigabe (Dauerregel), Repo street1983nk/nextcloud-search.

## Titel

Poller treats AppAPI 412 "ExApp disabled" as a per-file failure

## Text (englisch, kurz)

When AppAPI answers 412 because the ExApp is disabled, the poller treats the
answer as a verdict about the one file it asked about: the row becomes
failed(gateway_error) permanently and is never requeued.

`_OUTAGE_STATUS` in `backend/src/findling/nc/client.py` only holds
408, 429, 502, 503 and 504. Every other status from 400 on counts as "the
gateway is up, the answer belongs to this file". A 412 from AppAPI is neither:
it says the ExApp is disabled right now, which is a statement about the whole
instance, exactly like 503. The window is real: in CI, a disable/enable toggle
after a backend restart opened a short 412 window and one claimed file stayed
failed for good (seen in the shared-storage-64 workflow on stable33; the CI
script works around it by only toggling on first start).

Suggestion: treat 412 like the outage statuses, so the pass stops and the rows
go back with their delivery refunded. If 412 can also mean something per-file
in some setup, checking the AppAPI error body for the disabled message would
narrow it down.

## Hinweise fuer den Post

- Kein "closes/fixes", Issue bleibt offen bis zum Fix-Release.
- Betroffene Zeile beim Posten gegen den dann aktuellen Stand pruefen
  (client.py, Konstante `_OUTAGE_STATUS`).
