#!/usr/bin/env python3
"""Estações de autocarros do Wikidata (instância de estação de autocarros, Q953806) por quadrículas de 5 graus,
só onde há cidades com paragem no jogo. Grava um GeoJSON de pontos para o build_bus.py.  Uso: bus_wikidata.py SAIDA.geojson"""
import json, math, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_postais import sparql  # noqa

AQUI = os.path.dirname(os.path.abspath(__file__))
CEL = 5


def main():
    saida = sys.argv[1]
    cid = json.load(open(os.path.join(AQUI, '..', 'data', 'cidades.json'), encoding='utf-8'))
    cels = sorted({(math.floor(c[5] / CEL) * CEL, math.floor(c[4] / CEL) * CEL) for c in cid if c[6] >= 50000 or c[7] or (len(c) > 8 and c[8])})
    print('quadrículas:', len(cels), flush=True)
    feats = []; vistos = set(); falhas = []
    for (la, lo) in cels:
        q = ('SELECT ?s ?loc ?l WHERE { SERVICE wikibase:box { ?s wdt:P625 ?loc . bd:serviceParam wikibase:cornerSouthWest "Point(%.2f %.2f)"^^geo:wktLiteral . '
             'bd:serviceParam wikibase:cornerNorthEast "Point(%.2f %.2f)"^^geo:wktLiteral } ?s wdt:P31/wdt:P279? wd:Q953806 . '
             'OPTIONAL { ?s rdfs:label ?l FILTER(lang(?l)="en") } }') % (lo - 0.1, la - 0.1, lo + CEL + 0.1, la + CEL + 0.1)
        r = sparql(q)
        n = 0
        for b in r:
            qid = b['s']['value'].rsplit('/', 1)[-1]
            if qid in vistos: continue
            vistos.add(qid)
            xy = b['loc']['value'].replace('Point(', '').replace(')', '').split()
            feats.append({'type': 'Feature', 'properties': {'name': b.get('l', {}).get('value', '')}, 'geometry': {'type': 'Point', 'coordinates': [float(xy[0]), float(xy[1])]}}); n += 1
        if not r: falhas.append((la, lo))
        print((la, lo), n, flush=True)
        time.sleep(1.5)
    os.makedirs(os.path.dirname(os.path.abspath(saida)), exist_ok=True)
    json.dump({'type': 'FeatureCollection', 'features': feats}, open(saida, 'w', encoding='utf-8'), ensure_ascii=False)
    print('total', len(feats), 'sem resposta', len(falhas))


if __name__ == '__main__':
    main()
