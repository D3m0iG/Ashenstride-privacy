#!/usr/bin/env python3
"""Marca no data/cidades.json a capital de cada distrito / província / região (GeoNames PPLA).

Fonte : GeoNames cities500.zip (CC BY 4.0), linhas com feature code PPLA (sede de uma divisão
        administrativa de 1.º nível). Cidades que já estão no ficheiro ficam marcadas; as que
        faltam (menos de 15 000 habitantes) são acrescentadas, com o nome em português quando existe.
Saída : data/cidades.json, linhas [id, pt, en, país, lon, lat, habitantes, capital(0/1), distrito(1)]
        (a 9.ª coluna só existe nas capitais de distrito).
É seguro correr mais do que uma vez. Depois de correr build_places.py (que refaz o ficheiro de raiz)
é preciso correr este script outra vez.
Só usa a biblioteca padrão do Python. Precisa de internet.
"""
import csv, io, json, os, sys, time, urllib.request, zipfile

AQUI = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(AQUI, '..', 'data')
UA = 'Stepyssey-build-admin/1.0 (https://github.com/D3m0iG/Ashenstride-privacy)'


def get(url, timeout=1800, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': '*/*'})
            return urllib.request.urlopen(req, timeout=timeout).read()
        except Exception as e:  # noqa
            print('  falha', i + 1, url[:90], e, file=sys.stderr); time.sleep(5 * (i + 1))
    raise RuntimeError('não consegui obter ' + url)


def ler_ppla():
    z = zipfile.ZipFile(io.BytesIO(get('https://download.geonames.org/export/dump/cities500.zip')))
    rows = []
    with z.open('cities500.txt') as f:
        for r in csv.reader(io.TextIOWrapper(f, encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE):
            if len(r) < 15 or r[7] != 'PPLA': continue
            rows.append({'id': int(r[0]), 'name': r[1], 'lat': float(r[4]), 'lon': float(r[5]),
                         'cc': r[8], 'pop': int(r[14] or 0)})
    return rows


def nomes_pt(ids):
    pt = {}
    zb = zipfile.ZipFile(io.BytesIO(get('https://download.geonames.org/export/dump/alternateNamesV2.zip')))
    with zb.open('alternateNamesV2.txt') as f:
        for line in io.TextIOWrapper(f, encoding='utf-8'):
            p = line.rstrip('\n').split('\t')
            if len(p) < 9 or p[2] not in ('pt', 'pt-PT', 'pt-BR'): continue
            gid = int(p[1]) if p[1].isdigit() else 0
            if gid not in ids: continue
            if p[6] == '1' or p[7] == '1': continue
            score = (2 if p[2] == 'pt-PT' else 1 if p[2] == 'pt' else 0) * 2 + (1 if p[4] == '1' else 0)
            if gid not in pt or score > pt[gid][0]: pt[gid] = (score, p[3])
    return pt


def main():
    caminho = os.path.join(OUT, 'cidades.json')
    cid = json.load(open(caminho, encoding='utf-8'))
    por_id = {c[0]: c for c in cid}
    ppla = ler_ppla()
    print('capitais de distrito no GeoNames:', len(ppla))
    novos = [r for r in ppla if r['id'] not in por_id]
    pt = nomes_pt({r['id'] for r in novos}) if novos else {}
    marcadas = 0
    for r in ppla:
        c = por_id.get(r['id'])
        if c is not None:
            if len(c) < 9: c.append(1)
            marcadas += 1
    for r in novos:
        n_pt = pt.get(r['id'], (0, r['name']))[1]
        cid.append([r['id'], n_pt, r['name'], r['cc'], round(r['lon'], 4), round(r['lat'], 4), r['pop'], 0, 1])
    cid.sort(key=lambda x: -x[6])
    json.dump(cid, open(caminho, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    st_p = os.path.join(OUT, 'estatisticas.json')
    try:
        st = json.load(open(st_p, encoding='utf-8'))
    except Exception:  # noqa
        st = {}
    st['cidades'] = len(cid); st['capitais_distrito'] = sum(1 for c in cid if len(c) > 8 and c[8])
    json.dump(st, open(st_p, 'w'), ensure_ascii=False, indent=1)
    print('já existiam e ficaram marcadas: %d; acrescentadas: %d; total de cidades: %d' % (marcadas, len(novos), len(cid)))


if __name__ == '__main__':
    main()
