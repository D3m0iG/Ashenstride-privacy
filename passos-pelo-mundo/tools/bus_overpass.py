#!/usr/bin/env python3
"""Pede ao Overpass (OpenStreetMap) as estações de autocarros (amenity=bus_station) de uma lista de países (códigos ISO)
e grava um GeoJSON de pontos para o build_bus.py.  Uso: bus_overpass.py SAIDA.geojson XX YY ...
Dados do OpenStreetMap: licença ODbL."""
import json, os, sys, time, urllib.parse, urllib.request

SERVIDORES = ['https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter',
              'https://overpass.private.coffee/api/interpreter']


def pedir(q, tent=8):
    for t in range(tent):
        srv = SERVIDORES[t % len(SERVIDORES)]
        try:
            req = urllib.request.Request(srv, data=urllib.parse.urlencode({'data': q}).encode(), headers={'User-Agent': 'Stepyssey-build/1.0 (github.com/D3m0iG/Ashenstride-privacy)'})
            with urllib.request.urlopen(req, timeout=600) as r:
                txt = r.read().decode('utf-8')
            j = json.loads(txt)
            if 'elements' in j: return j
        except Exception as e:  # noqa
            print('  tentativa %d (%s): %s' % (t + 1, srv.split('/')[2], str(e)[:100]), flush=True)
        time.sleep(15 + 10 * t)
    return None


def main():
    saida = sys.argv[1]; paises = sys.argv[2:]
    feats = []; falhas = []
    for cc in paises:
        q = '[out:json][timeout:500];area["ISO3166-1"="%s"][admin_level=2]->.a;nwr["amenity"="bus_station"](area.a);out center tags;' % cc
        j = pedir(q)
        if j is None:
            falhas.append(cc); print(cc, 'FALHOU', flush=True); continue
        n = 0
        for e in j['elements']:
            c = e.get('center') or ({'lat': e['lat'], 'lon': e['lon']} if 'lat' in e else None)
            if not c: continue
            nome = (e.get('tags') or {}).get('name', '')
            feats.append({'type': 'Feature', 'properties': {'name': nome}, 'geometry': {'type': 'Point', 'coordinates': [c['lon'], c['lat']]}}); n += 1
        print(cc, n, flush=True)
        time.sleep(3)
    os.makedirs(os.path.dirname(os.path.abspath(saida)), exist_ok=True)
    json.dump({'type': 'FeatureCollection', 'features': feats}, open(saida, 'w', encoding='utf-8'), ensure_ascii=False)
    print('total', len(feats), 'falhas', falhas)


if __name__ == '__main__':
    main()
