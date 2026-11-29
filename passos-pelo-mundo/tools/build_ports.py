#!/usr/bin/env python3
"""Procura no OpenStreetMap o porto real de cada cidade com travessia de barco.

Entrada : data/travessias.json (as cidades dos pares estão no centro da cidade)
Saída   : data/portos.json   {"v":1, "ports": {"lon,lat da cidade": [lon, lat, "nome"]}}
Regras  : 1.º terminais de ferry (amenity=ferry_terminal) até 12 km do centro, o mais próximo;
          2.º se não houver, portos (harbour=yes, seamark:type=harbour, industrial=port).
          Sem resultado, a cidade fica sem porto próprio (o jogo usa o centro da cidade).
Dados do OpenStreetMap: licença ODbL. Precisa de internet (Overpass API).
"""
import json, math, os, sys, time, urllib.parse, urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(AQUI, '..', 'data')
ENDPOINTS = ['https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter',
             'https://overpass.private.coffee/api/interpreter']
RAIO_M = 12000
LOTE = 40


def hav(lon1, lat1, lon2, lat2):
    R = 6371008.8
    p1, p2 = math.radians(lat1), math.radians(lat2)
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def consultar(q):
    erro = None
    for tent in range(6):
        for ep in ENDPOINTS:
            try:
                req = urllib.request.Request(ep, data=urllib.parse.urlencode({'data': q}).encode(),
                                             headers={'User-Agent': 'stepyssey-build-ports/1.0 (github.com/D3m0iG)'})
                with urllib.request.urlopen(req, timeout=240) as r:
                    return json.loads(r.read().decode('utf-8'))
            except Exception as e:  # noqa
                erro = e; time.sleep(8)
    raise SystemExit('Overpass falhou: %s' % erro)


def query(cidades, filtros):
    partes = []
    for lon, lat in cidades:
        for f in filtros:
            partes.append('nwr(around:%d,%.5f,%.5f)%s;' % (RAIO_M, lat, lon, f))
    return '[out:json][timeout:200];(' + ''.join(partes) + ');out center tags;'


def pontos(resp):
    out = []
    for e in resp.get('elements', []):
        lat = e.get('lat') if 'lat' in e else (e.get('center') or {}).get('lat')
        lon = e.get('lon') if 'lon' in e else (e.get('center') or {}).get('lon')
        if lat is None or lon is None: continue
        t = e.get('tags') or {}
        out.append((lon, lat, t.get('name') or t.get('name:en') or t.get('int_name') or ''))
    return out


def melhor(cidade, pts):
    """O ponto mais próximo do centro da cidade, até RAIO_M; prefere os que têm nome."""
    lon, lat = cidade
    cand = [(hav(lon, lat, p[0], p[1]), p) for p in pts]
    cand = [c for c in cand if c[0] <= RAIO_M]
    if not cand: return None
    cand.sort(key=lambda c: c[0])
    return cand[0][1]


def escolher(cidades, pts1, pts2):
    res = {}
    for c in cidades:
        p = melhor(c, pts1) or melhor(c, pts2)
        if p: res['%s,%s' % (c[0], c[1])] = [round(p[0], 5), round(p[1], 5), p[2]]
    return res


def main():
    d = json.load(open(os.path.join(DATA, 'travessias.json'), encoding='utf-8'))
    cidades, vistas = [], set()
    for l in d['links']:
        for pt in (l[1], l[3]):
            k = (pt[0], pt[1])
            if k not in vistas: vistas.add(k); cidades.append(k)
    print('cidades com travessia:', len(cidades))
    portos = {}
    for i in range(0, len(cidades), LOTE):
        lote = cidades[i:i + LOTE]
        p1 = pontos(consultar(query(lote, ['["amenity"="ferry_terminal"]'])))
        time.sleep(4)
        sem = [c for c in lote if not melhor(c, p1)]
        p2 = []
        if sem:
            p2 = pontos(consultar(query(sem, ['["harbour"="yes"]', '["seamark:type"="harbour"]', '["industrial"="port"]'])))
            time.sleep(4)
        portos.update(escolher(lote, p1, p2))
        print(i + len(lote), '/', len(cidades), 'com porto:', len(portos), flush=True)
    with open(os.path.join(DATA, 'portos.json'), 'w', encoding='utf-8') as f:
        json.dump({'v': 1, 'ports': portos}, f, ensure_ascii=False, separators=(',', ':'))
    print('portos.json:', len(portos), 'portos de', len(cidades), 'cidades')


if __name__ == '__main__':
    main()
