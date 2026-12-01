#!/usr/bin/env python3
"""Gera data/autocarros.json: a estação de autocarros real de cada cidade com paragem no jogo.

Entrada: pasta com ficheiros GeoJSON (osmium export) só com amenity=bus_station do OpenStreetMap,
um por grupo de países (workflow "Gerar estações de autocarros").
Cidades com paragem: 50 000 habitantes ou mais, capitais e capitais de distrito (as mesmas do jogo).
Cada cidade fica com a estação mais próxima do centro, até 5 km.
Saída: {"v":1,"s":{idDaCidade:[lon,lat,"nome"]}}
Dados do OpenStreetMap: licença ODbL.
"""
import glob, json, math, os, sys
import numpy as np
from scipy.spatial import cKDTree

AQUI = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(AQUI, '..', 'data')
MAX_M = 5000
HAB_MIN = 50000


def xyz(lon, lat):
    lo, la = np.radians(lon), np.radians(lat)
    return np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], axis=-1) * 6371000.0


def centro(g):
    t, c = g.get('type'), g.get('coordinates')
    if t == 'Point': return c[0], c[1]
    if t == 'Polygon': pts = c[0]
    elif t == 'MultiPolygon': pts = c[0][0]
    elif t == 'LineString': pts = c
    elif t == 'MultiLineString': pts = c[0]
    else: return None
    if not pts: return None
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def main():
    pasta = sys.argv[1] if len(sys.argv) > 1 else 'gj'
    est = []
    for f in sorted(glob.glob(os.path.join(pasta, '*.geojson'))):
        try:
            j = json.load(open(f, encoding='utf-8'))
        except Exception as e:  # noqa
            print('ficheiro ilegível', f, e); continue
        n0 = len(est)
        for ft in j.get('features', []):
            c = centro(ft.get('geometry') or {})
            if not c: continue
            nome = ((ft.get('properties') or {}).get('name') or '').strip()
            est.append((c[0], c[1], nome))
        print(os.path.basename(f), len(est) - n0, 'estações')
    print('estações no total:', len(est))
    if not est:
        sys.exit('sem estações')
    cid = json.load(open(os.path.join(DATA, 'cidades.json'), encoding='utf-8'))
    hubs = [c for c in cid if c[6] >= HAB_MIN or c[7] or (len(c) > 8 and c[8])]
    A = xyz(np.array([e[0] for e in est]), np.array([e[1] for e in est]))
    B = xyz(np.array([h[4] for h in hubs]), np.array([h[5] for h in hubs]))
    d, i = cKDTree(A).query(B, distance_upper_bound=MAX_M)
    out = {}
    for k, h in enumerate(hubs):
        if not math.isfinite(d[k]): continue
        e = est[i[k]]
        out[str(h[0])] = [round(e[0], 5), round(e[1], 5), e[2][:40]]
    print('cidades:', len(hubs), '| com estação de autocarros:', len(out))
    with open(os.path.join(DATA, 'autocarros.json'), 'w', encoding='utf-8') as f:
        json.dump({'v': 1, 's': out}, f, ensure_ascii=False, separators=(',', ':'))
    print('autocarros.json:', os.path.getsize(os.path.join(DATA, 'autocarros.json')) // 1024, 'KB')


if __name__ == '__main__':
    main()
