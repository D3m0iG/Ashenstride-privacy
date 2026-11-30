#!/usr/bin/env python3
"""Gera os dados de transportes e de medalhas do Stepyssey.

Saídas (em data/):
  paises.json     por país: [km da rede a pé, nós do grafo]. Serve para as
                  medalhas dos países pequenos (rede com menos de 200 km).
                  Calcula-se só com ficheiros do repositório.
  aeroportos.json aeroportos grandes e médios com serviço regular
                  (OurAirports, domínio público). Precisa de internet.

Uso:
  python3 tools/build_transport.py            # os dois ficheiros
  python3 tools/build_transport.py --so-paises  # só paises.json (sem internet)
"""
import csv, io, json, os, sys, urllib.request, collections

AQUI = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(AQUI, '..', 'data')
CSV_URL = 'https://davidmegginson.github.io/ourairports-data/airports.csv'


def paises():
    cidades = json.load(open(os.path.join(DATA, 'cidades.json'), encoding='utf-8'))
    cc_de = {r[0]: r[3] for r in cidades}
    g = json.load(open(os.path.join(DATA, 'etapas', 'grafo.json'), encoding='utf-8'))
    net = collections.Counter()
    nos = collections.Counter()
    for n in g['nodes']:
        nos[cc_de.get(n[0], '')] += 1
    for a, b, m in g['edges']:
        ca, cb = cc_de.get(a), cc_de.get(b)
        if ca and ca == cb:
            net[ca] += m
    out = {cc: [round(net[cc] / 1000), nos[cc]] for cc in sorted(nos) if cc}
    with open(os.path.join(DATA, 'paises.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
    print('paises.json:', len(out), 'países')


# Aeroportos que o OurAirports marca sem serviço regular mas que o jogo quer ter (fechados desde 2022: incluídos para o jogo ser jogável).
EXTRAS = [['KBP', 30.8947, 50.345, 'L', 'Boryspil International Airport', 'UA'],
          ['IEV', 30.445, 50.4017, 'M', 'Kyiv Zhuliany International Airport', 'UA'],
          ['LWO', 23.9561, 49.8125, 'M', 'Lviv Danylo Halytskyi International Airport', 'UA'],
          ['ODS', 30.6769, 46.4268, 'M', 'Odesa International Airport', 'UA'],
          ['HRK', 36.29, 49.9248, 'M', 'Kharkiv International Airport', 'UA'],
          ['DNK', 35.1006, 48.3572, 'M', 'Dnipro International Airport', 'UA']]


def aeroportos():
    req = urllib.request.Request(CSV_URL, headers={'User-Agent': 'stepyssey-build'})
    txt = urllib.request.urlopen(req, timeout=120).read().decode('utf-8')
    rows = []
    for r in csv.DictReader(io.StringIO(txt)):
        tipo = r.get('type')
        if tipo not in ('large_airport', 'medium_airport'):
            continue
        if r.get('scheduled_service') != 'yes':
            continue
        try:
            lat, lon = float(r['latitude_deg']), float(r['longitude_deg'])
        except (KeyError, ValueError):
            continue
        cod = r.get('iata_code') or r.get('ident') or ''
        rows.append([cod, round(lon, 4), round(lat, 4), 'L' if tipo == 'large_airport' else 'M',
                     (r.get('name') or '')[:60], r.get('iso_country') or ''])
    tem = {x[0] for x in rows}
    rows += [e for e in EXTRAS if e[0] not in tem]
    rows.sort(key=lambda x: (x[3] != 'L', x[0]))
    with open(os.path.join(DATA, 'aeroportos.json'), 'w', encoding='utf-8') as f:
        json.dump(rows, f, ensure_ascii=False, separators=(',', ':'))
    print('aeroportos.json:', len(rows), 'aeroportos',
          sum(1 for x in rows if x[3] == 'L'), 'grandes')


if __name__ == '__main__':
    paises()
    if '--so-paises' not in sys.argv:
        aeroportos()
