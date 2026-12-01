#!/usr/bin/env python3
"""2.ª passagem dos autocarros: para cada capital ou cidade com 200 000 habitantes ou mais que ainda não tem estação
em data/autocarros.json, pede ao Overpass (OpenStreetMap) as estações de autocarros num raio de 5 km (pedidos pequenos,
5 cidades por pedido). Uso: bus_cidade.py SAIDA.json INDICE TOTAL   |   bus_cidade.py --juntar PASTA
Dados do OpenStreetMap: licença ODbL."""
import glob, json, math, os, sys, time, urllib.parse, urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(AQUI, '..', 'data')
SERVIDORES = ['https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter',
              'https://overpass.private.coffee/api/interpreter']
RAIO = 5000
LOTE = 5
ORCAMENTO = 85 * 60
MORTOS = {}


def pedir(q, tent=6):
    for t in range(tent):
        vivos = [x for x in SERVIDORES if MORTOS.get(x, 0) < time.time()] or SERVIDORES
        srv = vivos[t % len(vivos)]
        try:
            req = urllib.request.Request(srv, data=urllib.parse.urlencode({'data': q}).encode(), headers={'User-Agent': 'Stepyssey-build/1.0 (github.com/D3m0iG/Ashenstride-privacy)'})
            with urllib.request.urlopen(req, timeout=60) as r:
                j = json.loads(r.read().decode('utf-8'))
            if 'elements' in j and not j.get('remark', '').startswith('runtime error'): return j
            raise RuntimeError('resposta sem dados')
        except Exception as e:  # noqa
            print('  tentativa %d (%s): %s' % (t + 1, srv.split('/')[2], str(e)[:80]), flush=True)
            MORTOS[srv] = time.time() + 60
        time.sleep(3 + 3 * t)
    return None


def dist(a, b, c, d):
    x = math.radians(c - a) * math.cos(math.radians((b + d) / 2)); y = math.radians(d - b)
    return 6371000 * math.hypot(x, y)


def em_falta():
    cid = json.load(open(os.path.join(DATA, 'cidades.json'), encoding='utf-8'))
    tem = json.load(open(os.path.join(DATA, 'autocarros.json'), encoding='utf-8'))['s']
    return [c for c in cid if (c[6] >= 200000 or c[7]) and str(c[0]) not in tem]


def juntar(pasta):
    p = os.path.join(DATA, 'autocarros.json'); j = json.load(open(p, encoding='utf-8')); n0 = len(j['s'])
    for f in sorted(glob.glob(os.path.join(pasta, '**', '*.json'), recursive=True)):
        try: j['s'].update(json.load(open(f, encoding='utf-8')))
        except Exception as e: print('ilegível', f, e)
    json.dump(j, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('estações:', n0, '->', len(j['s']))


def main():
    if sys.argv[1] == '--juntar': return juntar(sys.argv[2])
    saida, idx, tot = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    t0 = time.time(); falta = em_falta(); meus = falta[idx::tot]
    print('cidades em falta:', len(falta), '| deste grupo:', len(meus), flush=True)
    out = {}; sem = 0
    for k in range(0, len(meus), LOTE):
        if time.time() - t0 > ORCAMENTO: print('orçamento esgotado; faltam', len(meus) - k, flush=True); break
        lote = meus[k:k + LOTE]
        q = '[out:json][timeout:50];(' + ''.join('nwr["amenity"="bus_station"](around:%d,%.5f,%.5f);' % (RAIO, c[5], c[4]) for c in lote) + ');out center tags;'
        j = pedir(q)
        if j is None: print('FALHOU', [c[2] for c in lote], flush=True); continue
        est = []
        for el in j['elements']:
            c = el.get('center') or ({'lat': el['lat'], 'lon': el['lon']} if 'lat' in el else None)
            if c: est.append((c['lon'], c['lat'], ((el.get('tags') or {}).get('name') or '').strip()))
        for c in lote:
            best = None
            for e in est:
                d = dist(c[4], c[5], e[0], e[1])
                if d <= RAIO and (best is None or d < best[0]): best = (d, e)
            if best: out[str(c[0])] = [round(best[1][0], 5), round(best[1][1], 5), best[1][2][:40]]
            else: sem += 1
        json.dump(out, open(saida, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        time.sleep(2)
    print('com estação:', len(out), '| sem estação no raio:', sem)


if __name__ == '__main__':
    main()
