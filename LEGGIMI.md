# iAlgae Maps · mappe offline

Questo ramo crea i file che l'app scarica per usare la mappa senza internet:

- `ID.pmtiles` mappa (ritagliata dal mondo Protomaps, zoom fino a 14)
- `ID.cerca.tsv` ricerca offline (città, vie, numeri civici, luoghi)
- `ID.strade` navigatore offline (strade e incroci)
- `base.json` stili giorno/notte, simboli e caratteri
- `catalogo.json` elenco delle mappe pronte

Per creare mappe si modifica `mappe/lavoro.json`:

```json
{ "destinazione": "r2", "paesi": ["fr", "de"], "continenti": ["europa"] }
```

`"paesi": "europa"` crea tutti i Paesi europei. `"destinazione": "prova"` carica su una release GitHub
invece che su Cloudflare R2 (servono i segreti R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY).

Dati © OpenStreetMap contributors (ODbL) · Protomaps · Noto Sans (SIL OFL) · icone tangrams (MIT).
© 2026 iAlgae. Tutti i diritti riservati per il codice.
