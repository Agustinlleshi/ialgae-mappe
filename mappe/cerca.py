#!/usr/bin/env python3
"""iAlgae Maps - crea il file "cerca" (ricerca offline) da un estratto OpenStreetMap (.osm.pbf).

Uso:  python3 cerca.py zona.osm.pbf zona.cerca.tsv

Righe (separate da tab): nome, tipo, lat, lon, località, civici
  tipo: C città, T paese, V frazione/villaggio, Q quartiere, L località, R via, P:chiave=valore luogo
  civici (solo vie): "numero:lat,lon;numero:lat,lon"
Dati (c) OpenStreetMap contributors, ODbL.
"""
import sys
import numpy as np
import osmium
from scipy.spatial import cKDTree

LUOGHI = {"city": "C", "town": "T", "village": "V", "suburb": "Q", "quarter": "Q", "neighbourhood": "Q",
          "hamlet": "L", "locality": "L", "isolated_dwelling": "L", "borough": "Q"}
VIE = {"motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential", "living_street",
       "pedestrian", "service", "road", "motorway_link", "trunk_link", "primary_link", "secondary_link", "tertiary_link"}
POI = {
    "amenity": {"restaurant", "cafe", "bar", "pub", "fast_food", "fuel", "pharmacy", "hospital", "clinic", "doctors", "dentist",
                "school", "university", "college", "kindergarten", "bank", "atm", "post_office", "police", "fire_station",
                "townhall", "library", "theatre", "cinema", "place_of_worship", "parking", "charging_station", "marketplace",
                "bus_station", "ferry_terminal", "car_rental", "veterinary", "courthouse", "embassy", "ice_cream", "nightclub"},
    "shop": None, "tourism": {"hotel", "guest_house", "hostel", "motel", "apartment", "camp_site", "caravan_site", "attraction",
                              "museum", "viewpoint", "zoo", "theme_park", "gallery", "information", "chalet", "alpine_hut"},
    "historic": {"castle", "monument", "memorial", "ruins", "archaeological_site", "fort", "church", "city_gate", "tower"},
    "leisure": {"park", "stadium", "sports_centre", "swimming_pool", "water_park", "golf_course", "marina", "beach_resort"},
    "railway": {"station", "halt"}, "aeroway": {"aerodrome", "terminal"}, "natural": {"peak", "beach", "cave_entrance"},
    "office": {"government"}, "healthcare": {"hospital", "clinic"},
}
MAX_CIVICI = 4_000_000


def tipo_poi(t):
    for k, vals in POI.items():
        v = t.get(k)
        if v and (vals is None or v in vals): return "P:%s=%s" % (k, v)
    return None


def pulisci(s): return s.replace("\t", " ").replace("\n", " ").strip()


class Lettore(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.luoghi = []   # (nome, tipo, lat, lon, popolazione)
        self.vie = {}      # nome -> lista di (lat, lon) (punto centrale di ogni strada)
        self.poi = []      # (nome, tipo, lat, lon)
        self.civ = []      # (via, numero, lat, lon)

    def _tratta(self, t, lat, lon, e_via=False, punti=None):
        nome = t.get("name")
        pl = t.get("place")
        if nome and pl in LUOGHI and not e_via:
            try: pop = int(str(t.get("population", "0")).replace(".", "").replace(",", "").split(";")[0] or 0)
            except ValueError: pop = 0
            self.luoghi.append((pulisci(nome), LUOGHI[pl], lat, lon, pop)); return
        if e_via and nome:
            self.vie.setdefault(pulisci(nome), []).append((lat, lon))
        elif nome:
            tp = tipo_poi(t)
            if tp: self.poi.append((pulisci(nome), tp, lat, lon))
        hn = t.get("addr:housenumber"); st = t.get("addr:street")
        if hn and st and len(self.civ) <= MAX_CIVICI:
            for n in hn.replace(",", ";").split(";")[:4]:
                n = pulisci(n)
                if n and len(n) <= 10: self.civ.append((pulisci(st), n.replace(":", " "), lat, lon))

    def node(self, n):
        if not n.tags: return
        self._tratta(n.tags, n.location.lat, n.location.lon)

    def way(self, w):
        t = w.tags
        if not t: return
        e_via = t.get("highway") in VIE
        if not (e_via or t.get("name") or t.get("addr:housenumber")): return
        pts = [(n.location.lat, n.location.lon) for n in w.nodes if n.location.valid()]
        if not pts: return
        if e_via:
            la, lo = pts[len(pts) // 2]
        else:
            la = sum(p[0] for p in pts) / len(pts); lo = sum(p[1] for p in pts) / len(pts)
        self._tratta(t, la, lo, e_via=e_via)


def xy(lat, lon):
    lat = np.asarray(lat, float); lon = np.asarray(lon, float)
    return np.c_[lon * np.cos(np.radians(lat)) * 111.32, lat * 110.57]


def main(src, dst):
    L = Lettore()
    L.apply_file(src, locations=True, idx="flex_mem")
    ordine = {"C": 0, "T": 1, "V": 2, "Q": 3, "L": 4}
    luoghi = sorted(L.luoghi, key=lambda r: (ordine[r[1]], -r[4], r[0]))
    print("luoghi", len(luoghi), "vie", len(L.vie), "poi", len(L.poi), "civici", len(L.civ), file=sys.stderr)

    grandi = [r for r in luoghi if r[1] in "CT"]
    abitati = [r for r in luoghi if r[1] in "CTV"]
    k_grandi = cKDTree(xy([r[2] for r in grandi], [r[3] for r in grandi])) if grandi else None
    k_abit = cKDTree(xy([r[2] for r in abitati], [r[3] for r in abitati])) if abitati else None

    def vicino(lat, lon, albero, lista, escludi=None, kmax=40):
        if albero is None or not len(lat): return [""] * len(lat)
        d, i = albero.query(xy(lat, lon), k=min(2, len(lista)))
        if d.ndim == 1: d = d[:, None]; i = i[:, None]
        out = []
        for r in range(len(lat)):
            nome = ""
            for c in range(d.shape[1]):
                if d[r, c] > kmax: break
                cand = lista[i[r, c]][0]
                if escludi is not None and cand == escludi[r]: continue
                nome = cand; break
            out.append(nome)
        return out

    righe = []
    # luoghi: città e paesi senza località; frazioni e quartieri con il paese più vicino
    for gruppo in ("CT", "QVL"):
        sel = [r for r in luoghi if r[1] in gruppo]
        if not sel: continue
        if gruppo == "CT": ctx = [""] * len(sel)
        else:
            la = [r[2] for r in sel]; lo = [r[3] for r in sel]; nomi = [r[0] for r in sel]
            ctx = vicino(la, lo, k_grandi, grandi, nomi, 25)
            ctx2 = vicino(la, lo, k_abit, abitati, nomi, 15)
            ctx = [a or b for a, b in zip(ctx, ctx2)]
        for r, c in zip(sel, ctx): righe.append([r[0], r[1], r[2], r[3], c, ""])

    # vie: una riga per via e paese (le strade con lo stesso nome nello stesso paese si uniscono)
    vie = []
    if L.vie:
        nomi_v = list(L.vie.keys()); quale = []; pla = []; plo = []
        for k, nome in enumerate(nomi_v):
            for la, lo in L.vie[nome]: quale.append(k); pla.append(la); plo.append(lo)
        ctx = vicino(pla, plo, k_abit, abitati)
        per = {}
        for k, la, lo, c in zip(quale, pla, plo, ctx): per.setdefault((k, c), []).append((la, lo))
        for (k, c), ps in per.items():
            ps.sort(); la, lo = ps[len(ps) // 2]
            vie.append([nomi_v[k], "R", la, lo, c, []])
    # civici: alla via con lo stesso nome più vicina
    if L.civ and vie and len(L.civ) <= MAX_CIVICI:
        per_nome = {}
        for k, v in enumerate(vie): per_nome.setdefault(v[0], []).append(k)
        for st, n, la, lo in L.civ:
            ks = per_nome.get(st)
            if not ks: continue
            k = min(ks, key=lambda k: (vie[k][2] - la) ** 2 + ((vie[k][3] - lo) * 0.7) ** 2)
            vie[k][5].append("%s:%.5f,%.5f" % (n, la, lo))
    for v in vie:
        v[5] = ";".join(v[5][:400]); righe.append(v)

    # luoghi di interesse con il paese più vicino
    if L.poi:
        la = [p[2] for p in L.poi]; lo = [p[3] for p in L.poi]
        ctx = vicino(la, lo, k_abit, abitati)
        for p, c in zip(L.poi, ctx): righe.append([p[0], p[1], p[2], p[3], c, ""])

    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        f.write("#iAlgae cerca v1\tDati (c) OpenStreetMap contributors, ODbL\n")
        for r in righe:
            f.write("%s\t%s\t%.5f\t%.5f\t%s\t%s\n" % (r[0], r[1], r[2], r[3], r[4], r[5]))
    print("righe", len(righe), file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
