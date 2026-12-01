#!/usr/bin/env python3
"""Pede ao Overpass (OpenStreetMap) as estações de autocarros (amenity=bus_station) por quadrículas de 3 graus,
só onde há cidades com paragem no jogo, e grava um GeoJSON de pontos para o build_bus.py.
Uso: bus_overpass.py SAIDA.geojson INDICE TOTAL   (este grupo trata as quadrículas INDICE, INDICE+TOTAL, ...)
Dados do OpenStreetMap: licença ODbL."""
import json, math, os, sys, time, urllib.parse, urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
SERVIDORES = ['https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter',
              'https://overpass.private.coffee/api/interpreter']
CEL = 3
MARGEM = 0.1


def pedir(q, tent=6):
    for t in range(tent):
        srv = SERVIDORES[t % len(SERVIDORES)]
        try:
            req = urllib.request.Request(srv, data=urllib.parse.urlencode({'data': q}).encode(), headers={'User-Agent': 'Stepyssey-build/1.0 (github.com/D3m0iG/Ashenstride-privacy)'})
            with urllib.request.urlopen(req, timeout=150) as r:
                j = json.loads(r.read().decode('utf-8'))
            if 'elements' in j and not j.get('remark', '').startswith('runtime error'): return j
        except Exception as e:  # noqa
            print('  tentativa %d (%s): %s' % (t + 1, srv.split('/')[2], str(e)[:100]), flush=True)
        time.sleep(8 + 6 * t)
    return None


def main():
    saida, idx, tot = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    cid = json.load(open(os.path.join(AQUI, '..', 'data', 'cidades.json'), encoding='utf-8'))
    cels = sorted({(math.floor(c[5] / CEL) * CEL, math.floor(c[4] / CEL) * CEL) for c in cid if c[6] >= 50000 or c[7] or (len(c) > 8 and c[8])})
    meus = cels[idx::tot]
    print('quadrículas deste grupo:', len(meus), 'de', len(cels), flush=True)
    feats = []; falhas = []; vistos = set()
    for (la, lo) in meus:
        s, w, n, e = la - MARGEM, lo - MARGEM, la + CEL + MARGEM, lo + CEL + MARGEM
        j = pedir('[out:json][timeout:120];nwr["amenity"="bus_station"](%.2f,%.2f,%.2f,%.2f);out center tags;' % (s, w, n, e))
        if j is None:
            falhas.append((la, lo)); print((la, lo), 'FALHOU', flush=True); continue
        for el in j['elements']:
            c = el.get('center') or ({'lat': el['lat'], 'lon': el['lon']} if 'lat' in el else None)
            k = (el['type'], el['id'])
            if not c or k in vistos: continue
            vistos.add(k)
            feats.append({'type': 'Feature', 'properties': {'name': (el.get('tags') or {}).get('name', '')}, 'geometry': {'type': 'Point', 'coordinates': [c['lon'], c['lat']]}})
        time.sleep(1.5)
    os.makedirs(os.path.dirname(os.path.abspath(saida)), exist_ok=True)
    json.dump({'type': 'FeatureCollection', 'features': feats}, open(saida, 'w', encoding='utf-8'), ensure_ascii=False)
    print('total', len(feats), 'falhas', len(falhas), falhas)


if __name__ == '__main__':
    main()
