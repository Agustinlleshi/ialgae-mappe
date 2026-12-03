#!/usr/bin/env python3
"""iAlgae Maps - crea il file "strade" (navigatore offline) da un estratto OpenStreetMap (.osm.pbf).

Uso:  python3 strade.py zona.osm.pbf zona.strade

Formato (letto dal telefono, vedi lavoratoreStrade in index.html):
  "IASTRADE" + uint32 lunghezza testa + testa JSON + array allineati a 4 byte.
  nodi = incroci; archi = tratti di strada percorribili tra due incroci (un senso);
  len in decimetri, tempo in decimi di secondo, geo = indice del tratto | 1<<31 se al contrario.
  classe: 1 autostrada 2 rampa autostrada 3 superstrada 4 rampa 5 primaria 6 rampa 7 secondaria
          8 rampa 9 terziaria 10 rampa 11 non classificata 12 residenziale 13 zona residenziale
          14 servizio 15 strada generica.
  flag: 1 rotonda, 2 pedaggio, 4 autostrada.
Dati (c) OpenStreetMap contributors, ODbL.
"""
import sys, json, struct, math, re
from array import array
import numpy as np
import osmium

CLASSI = {"motorway": 1, "motorway_link": 2, "trunk": 3, "trunk_link": 4, "primary": 5, "primary_link": 6,
          "secondary": 7, "secondary_link": 8, "tertiary": 9, "tertiary_link": 10, "unclassified": 11,
          "residential": 12, "living_street": 13, "service": 14, "road": 15}
VEL = {1: 120, 2: 60, 3: 95, 4: 50, 5: 70, 6: 45, 7: 60, 8: 40, 9: 50, 10: 35, 11: 40, 12: 30, 13: 10, 14: 15, 15: 30}
NO = {"no", "private", "agricultural", "forestry", "delivery", "emergency", "customers", "permit"}
SERVIZI_NO = {"parking_aisle", "drive-through", "emergency_access"}
ZONE = {"urban": 50, "rural": 90, "motorway": 130, "trunk": 110, "living_street": 20, "zone30": 30, "walk": 10}
MIN_COMPONENTE = 500   # pezzi di rete più piccoli (es. parcheggi chiusi) vengono tolti


def velocita(v):
    if not v: return 0
    v = v.strip().lower()
    m = re.match(r"^(\d+(?:\.\d+)?)\s*(mph|km/h|kmh)?", v)
    if m:
        n = float(m.group(1))
        if m.group(2) == "mph": n *= 1.609
        return int(min(250, round(n)))
    if v == "none": return 130
    m = re.match(r"^[a-z]{2}:(\w+)", v)
    if m and m.group(1) in ZONE: return ZONE[m.group(1)]
    return 0


class Lettore(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.inizio = array("q")      # per ogni strada: dove iniziano i suoi nodi in rif/lat/lon
        self.cls = array("B"); self.senso = array("b"); self.flg = array("B"); self.lim = array("B"); self.nome = array("I")
        self.rif = array("q"); self.lat = array("i"); self.lon = array("i")
        self.nomi = [""]; self.idx_nomi = {"": 0}

    def way(self, w):
        t = w.tags
        hw = t.get("highway")
        c = CLASSI.get(hw)
        if not c or t.get("area") == "yes": return
        acc = t.get("motor_vehicle") or t.get("motorcar") or t.get("vehicle") or t.get("access")
        if acc in NO: return
        if hw == "service" and t.get("service") in SERVIZI_NO: return
        if t.get("construction") or t.get("proposed"): return
        ow = t.get("oneway", "")
        rot = t.get("junction") in ("roundabout", "circular")
        if ow in ("yes", "1", "true"): s = 1
        elif ow in ("-1", "reverse"): s = -1
        elif ow == "no": s = 0
        else: s = 1 if (rot or c == 1) else 0
        if ow == "reversible": return
        f = (1 if rot else 0) | (2 if t.get("toll") == "yes" else 0) | (4 if c in (1, 2) else 0)
        nome = t.get("name") or t.get("ref") or ""
        k = self.idx_nomi.get(nome)
        if k is None:
            k = self.idx_nomi[nome] = len(self.nomi); self.nomi.append(nome)
        nodi = []
        for n in w.nodes:
            if not n.location.valid(): continue
            nodi.append((n.ref, n.location.lat, n.location.lon))
        if len(nodi) < 2: return
        self.inizio.append(len(self.rif))
        for r, la, lo in nodi:
            self.rif.append(r); self.lat.append(int(round(la * 1e6))); self.lon.append(int(round(lo * 1e6)))
        self.cls.append(c); self.senso.append(s); self.flg.append(f)
        self.lim.append(min(255, velocita(t.get("maxspeed")))); self.nome.append(k)


def dist_dm(lat, lon):
    """distanza fra punti consecutivi, in decimetri"""
    la = lat.astype(np.float64) / 1e6; lo = lon.astype(np.float64) / 1e6
    r = math.pi / 180
    x = (lo[1:] - lo[:-1]) * r * np.cos((la[1:] + la[:-1]) / 2 * r)
    y = (la[1:] - la[:-1]) * r
    return np.sqrt(x * x + y * y) * 6371000 * 10


def main(src, dst):
    L = Lettore()
    L.apply_file(src, locations=True, idx="flex_mem")
    W = len(L.cls)
    if W == 0: raise SystemExit("nessuna strada trovata")
    inizio = np.frombuffer(L.inizio, np.int64); rif = np.frombuffer(L.rif, np.int64)
    lat = np.frombuffer(L.lat, np.int32); lon = np.frombuffer(L.lon, np.int32)
    fine = np.append(inizio[1:], len(rif))
    print("strade", W, "punti", len(rif), file=sys.stderr)

    # incroci: nodi usati più volte (anche dalla stessa strada) + estremi delle strade
    uniq, conta = np.unique(rif, return_counts=True)
    inc = np.zeros(len(uniq), bool); inc[conta > 1] = True
    pos = np.searchsorted(uniq, rif)
    inc[pos[inizio]] = True; inc[pos[fine - 1]] = True
    e_inc = inc[pos]   # per ogni punto: è un incrocio?

    # spezza ogni strada agli incroci -> tratti (tutto con numpy, senza giri lenti)
    dd = np.zeros(len(rif)); dd[1:] = dist_dm(lat, lon); cum = np.cumsum(dd)
    wid = np.repeat(np.arange(W), fine - inizio)
    P = np.nonzero(e_inc)[0]
    stessa = wid[P[:-1]] == wid[P[1:]]
    ta = P[:-1][stessa]; tb = P[1:][stessa]
    del P, stessa, dd
    ok = ~((rif[ta] == rif[tb]) & (tb - ta < 2))
    ta = ta[ok]; tb = tb[ok]; tw = wid[ta]
    t_p0 = ta; t_p1 = tb
    t_a = pos[ta]; t_b = pos[tb]
    t_len = np.maximum(1, np.round(cum[tb] - cum[ta])).astype(np.int64)
    cls = np.frombuffer(L.cls, np.uint8); sen = np.frombuffer(L.senso, np.int8); flg = np.frombuffer(L.flg, np.uint8)
    lim = np.frombuffer(L.lim, np.uint8); nom = np.frombuffer(L.nome, np.uint32)
    t_cls = cls[tw]; t_s = sen[tw]; t_f = flg[tw]; t_lim = lim[tw]; t_nome = nom[tw]
    T = len(t_a)
    del wid, cum, e_inc, inc, conta, ta, tb, tw, ok

    # archi: avanti (senso>=0), indietro (senso<=0)
    av = np.nonzero(t_s >= 0)[0]; ind = np.nonzero(t_s <= 0)[0]
    e_da = np.concatenate([t_a[av], t_b[ind]]); e_a = np.concatenate([t_b[av], t_a[ind]])
    e_t = np.concatenate([av, ind]); e_rev = np.concatenate([np.zeros(len(av), np.uint32), np.ones(len(ind), np.uint32)])

    # tiene solo i pezzi di rete grandi (componenti fortemente connesse)
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    usati, inv = np.unique(np.concatenate([e_da, e_a]), return_inverse=True)
    da_i = inv[:len(e_da)]; a_i = inv[len(e_da):]
    n = len(usati)
    g = coo_matrix((np.ones(len(da_i), np.int8), (da_i, a_i)), shape=(n, n)).tocsr()
    nc, lab = connected_components(g, directed=True, connection="strong")
    dim = np.bincount(lab)
    tieni_n = dim[lab] >= min(MIN_COMPONENTE, dim.max())
    tieni_e = tieni_n[da_i] & tieni_n[a_i]
    print("componenti", nc, "nodi tenuti", int(tieni_n.sum()), "di", n, file=sys.stderr)

    # numerazione finale dei nodi: ordinati nello spazio (celle) per leggere più in fretta
    nodi_old = np.nonzero(tieni_n)[0]
    # coordinate di ogni nodo: dal primo punto che lo usa
    primo_punto = np.full(len(uniq), -1, np.int64)
    ordine = np.arange(len(rif))[::-1]
    primo_punto[pos[ordine]] = ordine
    nl = lat[primo_punto[usati[nodi_old]]]; no = lon[primo_punto[usati[nodi_old]]]
    chiave = (nl // 50000).astype(np.int64) * 100000 + (no // 50000)
    ordn = np.lexsort((no, nl, chiave))
    nodi_old = nodi_old[ordn]; nl = nl[ordn]; no = no[ordn]
    nuovo = np.full(n, -1, np.int64); nuovo[nodi_old] = np.arange(len(nodi_old))

    da_n = nuovo[da_i[tieni_e]]; a_n = nuovo[a_i[tieni_e]]; et = e_t[tieni_e]; er = e_rev[tieni_e]
    o = np.lexsort((a_n, da_n)); da_n = da_n[o]; a_n = a_n[o]; et = et[o]; er = er[o]
    N = len(nodi_old); E = len(da_n)

    # tratti usati -> geometria
    tr_usati, tr_inv = np.unique(et, return_inverse=True)
    lungh = (t_p1[tr_usati] - t_p0[tr_usati] + 1)
    gprimo = np.zeros(len(tr_usati) + 1, np.uint32); gprimo[1:] = np.cumsum(lungh)
    tot = int(gprimo[-1])
    idxp = np.repeat(t_p0[tr_usati] - gprimo[:-1].astype(np.int64), lungh) + np.arange(tot)
    glat = lat[idxp]; glon = lon[idxp]

    primo = np.zeros(N + 1, np.uint32); np.add.at(primo, da_n + 1, 1); primo = np.cumsum(primo).astype(np.uint32)
    lenE = t_len[et].astype(np.uint32)
    tabv = np.zeros(256); [tabv.__setitem__(k, v) for k, v in VEL.items()]
    vel = np.where(t_lim[et] > 0, t_lim[et], tabv[t_cls[et]]).astype(np.float64)
    tempo = np.maximum(1, np.round(lenE / 10 / (vel / 3.6) * 10)).astype(np.uint32)
    geo = (tr_inv.astype(np.uint32) | (er << 31)).astype(np.uint32)

    arr = [("nlat", nl.astype(np.int32)), ("nlon", no.astype(np.int32)), ("primo", primo), ("a", a_n.astype(np.uint32)),
           ("len", lenE), ("tempo", tempo), ("nome", t_nome[et].astype(np.uint32)), ("geo", geo),
           ("classe", t_cls[et].astype(np.uint8)), ("lim", t_lim[et].astype(np.uint8)), ("flag", t_f[et].astype(np.uint8)),
           ("gprimo", gprimo), ("glat", glat.astype(np.int32)), ("glon", glon.astype(np.int32))]
    tipi = {np.dtype(np.int32): "int32", np.dtype(np.uint32): "uint32", np.dtype(np.uint8): "uint8"}
    testa = {"v": 1, "nodi": N, "archi": E, "tratti": len(tr_usati), "punti": int(len(glat)),
             "bbox": [round(float(no.min()) / 1e6, 6), round(float(nl.min()) / 1e6, 6), round(float(no.max()) / 1e6, 6), round(float(nl.max()) / 1e6, 6)],
             "nomi": L.nomi, "fonte": "Dati (c) OpenStreetMap contributors, ODbL",
             "array": [[k, tipi[v.dtype], int(len(v))] for k, v in arr]}
    tb = json.dumps(testa, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    with open(dst, "wb") as f:
        f.write(b"IASTRADE"); f.write(struct.pack("<I", len(tb))); f.write(tb)
        p = 12 + len(tb)
        for k, v in arr:
            pad = (4 - p % 4) % 4; f.write(b"\0" * pad); p += pad
            b = v.tobytes(); f.write(b); p += len(b)
    print(json.dumps({k: testa[k] for k in ("nodi", "archi", "tratti", "punti", "bbox")}), file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
