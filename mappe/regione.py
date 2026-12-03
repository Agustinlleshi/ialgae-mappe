#!/usr/bin/env python3
"""Trova la zona Geofabrik di un Paese (codice ISO) o di un continente e scrive il suo contorno.
Uso: python3 regione.py index-v1.json paesi.json CODICE zona.geojson  -> stampa JSON {pbf, fonte}
"""
import json, sys
indice, paesi, cod, out = sys.argv[1:5]
idx = json.load(open(indice))["features"]
CONT = {"europa": "europe", "asia": "asia", "africa": "africa", "nord-america": "north-america",
        "sud-america": "south-america", "oceania": "australia-oceania"}
scelta = None
if cod in CONT:
    scelta = next(f for f in idx if f["properties"]["id"] == CONT[cod])
else:
    def codici(f):
        p = f["properties"]; out = []
        for k, v in p.items():
            if "3166-1" in k and "alpha2" in k: out += v if isinstance(v, list) else [v]
        return [str(x).upper() for x in out]
    cand = [f for f in idx if cod.upper() in codici(f)]
    NOMI = {"cz": "czech-republic", "mk": "macedonia", "gb": "united-kingdom", "ie": "ireland-and-northern-ireland",
            "gg": "guernsey-jersey", "je": "guernsey-jersey", "ba": "bosnia-herzegovina"}
    if not cand and cod.lower() in NOMI:
        cand = [f for f in idx if f["properties"]["id"] == NOMI[cod.lower()]]
    if not cand:
        en = next((x[2] for x in json.load(open(paesi)) if x[0] == cod.lower()), "")
        slug = en.lower().replace(" and ", "-").replace(" ", "-")
        cand = [f for f in idx if f["properties"]["id"] == slug]
    cand.sort(key=lambda f: (len(codici(f)), f["properties"].get("parent") is not None))
    scelta = cand[0] if cand else None
print("zone nell'indice:", len(idx), "scelta:", scelta and scelta["properties"].get("id"), "contorno:", bool(scelta and scelta.get("geometry")), file=sys.stderr)
if scelta and scelta.get("geometry"):
    json.dump({"type": "Feature", "properties": {}, "geometry": scelta["geometry"]}, open(out, "w"))
    print(json.dumps({"pbf": scelta["properties"]["urls"]["pbf"], "fonte": scelta["properties"]["id"]}))
else:
    # nessun estratto Geofabrik: solo la mappa, ritagliata con i riquadri del Paese
    p = next((x for x in json.load(open(paesi)) if x[0] == cod.lower()), None)
    if not p: raise SystemExit("Paese sconosciuto: " + cod)
    poly = [[[[b[0], b[1]], [b[2], b[1]], [b[2], b[3]], [b[0], b[3]], [b[0], b[1]]]] for b in p[3]]
    json.dump({"type": "Feature", "properties": {}, "geometry": {"type": "MultiPolygon", "coordinates": poly}}, open(out, "w"))
    print(json.dumps({"pbf": None, "fonte": "riquadro"}))
