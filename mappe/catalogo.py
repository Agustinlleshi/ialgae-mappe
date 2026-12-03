#!/usr/bin/env python3
"""Unisce il catalogo esistente con le mappe appena create. Uso: catalogo.py vecchio.json cartella-meta nuovo.json"""
import json, sys, os, glob
vecchio, cartella, out = sys.argv[1:4]
try: cat = json.load(open(vecchio))
except Exception: cat = {"mappe": []}
per = {m["id"]: m for m in cat.get("mappe", [])}
for f in glob.glob(os.path.join(cartella, "**", "*.json"), recursive=True):
    m = json.load(open(f)); per[m["id"]] = m
cat = {"v": 2, "schema": "protomaps", "aggiornato": max([m.get("ver", "") for m in per.values()] or [""]),
       "mappe": sorted(per.values(), key=lambda m: m["id"])}
json.dump(cat, open(out, "w"), ensure_ascii=False, separators=(",", ":"))
print(len(cat["mappe"]), "mappe nel catalogo")
