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
LOTE = 12


def hav(lon1, lat1, lon2, lat2):
    R = 6371008.8
    p1, p2 = math.radians(lat1), math.radians(lat2)
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def consultar(q):
    erro = None
    for tent in range(3):
        for ep in ENDPOINTS:
            try:
                req = urllib.request.Request(ep, data=urllib.parse.urlencode({'data': q}).encode(),
                                             headers={'User-Agent': 'stepyssey-build-ports/1.1 (github.com/D3m0iG)'})
                with urllib.request.urlopen(req, timeout=110) as r:
                    return json.loads(r.read().decode('utf-8'))
            except Exception as e:  # noqa
                erro = e; print('  falhou', ep.split('/')[2], str(e)[:80], flush=True); time.sleep(5 + 5 * tent)
    return None   # este lote fica para a segunda passagem


def query(cidades, filtros):
    partes = []
    for lon, lat in cidades:
        for f in filtros:
            partes.append('nwr(around:%d,%.5f,%.5f)%s;' % (RAIO_M, lat, lon, f))
    return '[out:json][timeout:80];(' + ''.join(partes) + ');out center tags;'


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
    """O ponto mais próximo do centro da cidade, até RAIO_M."""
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


def lote(lote_cidades):
    """Devolve (portos do lote, True) ou (None, False) se o Overpass falhou."""
    r1 = consultar(query(lote_cidades, ['["amenity"="ferry_terminal"]']))
    if r1 is None: return None, False
    p1 = pontos(r1); time.sleep(2)
    sem = [c for c in lote_cidades if not melhor(c, p1)]
    p2 = []
    if sem:
        r2 = consultar(query(sem, ['["harbour"="yes"]', '["seamark:type"="harbour"]', '["industrial"="port"]']))
        if r2 is None: return None, False
        p2 = pontos(r2); time.sleep(2)
    return escolher(lote_cidades, p1, p2), True


def cidades_do_ficheiro():
    d = json.load(open(os.path.join(DATA, 'travessias.json'), encoding='utf-8'))
    cidades, vistas = [], set()
    for l in d['links']:
        for pt in (l[1], l[3]):
            k = (pt[0], pt[1])
            if k not in vistas: vistas.add(k); cidades.append(k)
    return cidades


def gravar(caminho, portos, feitas, total):
    with open(caminho, 'w', encoding='utf-8') as f:
        json.dump({'v': 1, 'ports': portos, 'feitas': feitas, 'total': total}, f, ensure_ascii=False, separators=(',', ':'))


def fatia(i, n, saida):
    """Trabalha a fatia i de n e grava o que já tem depois de cada lote (nada se perde se parar a meio)."""
    todas = cidades_do_ficheiro()
    minhas = [c for k, c in enumerate(todas) if k % n == i]
    print('fatia %d/%d: %d cidades de %d' % (i, n, len(minhas), len(todas)), flush=True)
    portos, feitas, falhados = {}, 0, []
    for k in range(0, len(minhas), LOTE):
        lt = minhas[k:k + LOTE]
        r, ok = lote(lt)
        if ok: portos.update(r); feitas += len(lt)
        else: falhados.append(lt)
        gravar(saida, portos, feitas, len(minhas))
        print(k + len(lt), '/', len(minhas), 'portos:', len(portos), '| lotes por repetir:', len(falhados), flush=True)
    for lt in falhados:   # segunda passagem, mais devagar
        time.sleep(20)
        r, ok = lote(lt)
        if ok: portos.update(r); feitas += len(lt)
        gravar(saida, portos, feitas, len(minhas))
        print('repetição:', 'ok' if ok else 'falhou outra vez', 'portos:', len(portos), flush=True)
    print('fatia pronta: %d portos, %d/%d cidades tratadas' % (len(portos), feitas, len(minhas)))


def juntar_fatias(pasta, saida):
    portos, feitas, total = {}, 0, len(cidades_do_ficheiro())
    for f in sorted(os.listdir(pasta)):
        if f.endswith('.json'):
            j = json.load(open(os.path.join(pasta, f), encoding='utf-8'))
            portos.update(j['ports']); feitas += j.get('feitas', 0)
    with open(saida, 'w', encoding='utf-8') as f:
        json.dump({'v': 1, 'ports': portos}, f, ensure_ascii=False, separators=(',', ':'))
    print('portos.json: %d portos; cidades tratadas %d de %d' % (len(portos), feitas, total))


def cidades_de_mar():
    """Cidades que aparecem em ligações de barco (não nas ligações 'g' e 'r')."""
    d = json.load(open(os.path.join(DATA, 'travessias.json'), encoding='utf-8'))
    out, vistas = [], set()
    for l in d['links']:
        if len(l) > 4 and l[4] in ('g', 'r'): continue
        for pt in (l[1], l[3]):
            k = (pt[0], pt[1])
            if k not in vistas: vistas.add(k); out.append(k)
    return out


def completar(caminho, raio_m=35000):
    """Segunda passagem: só as cidades de barco que ficaram sem porto, com um raio maior.
    Cidades grandes têm o porto longe do centro (ex.: Los Angeles, Sassari). Acrescenta ao ficheiro."""
    global RAIO_M, LOTE
    RAIO_M, LOTE = raio_m, 4
    j = json.load(open(caminho, encoding='utf-8'))
    portos = j['ports']
    falta = [c for c in cidades_de_mar() if '%s,%s' % (c[0], c[1]) not in portos]
    print('segunda passagem: %d cidades sem porto, raio %d m' % (len(falta), RAIO_M), flush=True)
    novos = 0
    for k in range(0, len(falta), LOTE):
        r, ok = lote(falta[k:k + LOTE])
        if not ok:
            time.sleep(20); r, ok = lote(falta[k:k + LOTE])
        if ok and r: portos.update(r); novos += len(r)
        with open(caminho, 'w', encoding='utf-8') as f:
            json.dump({'v': 1, 'ports': portos}, f, ensure_ascii=False, separators=(',', ':'))
        print(k + len(falta[k:k + LOTE]), '/', len(falta), 'novos:', novos, flush=True)
    print('segunda passagem pronta: +%d portos, total %d' % (novos, len(portos)))


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == 'completar':
        completar(a[1])
    elif len(a) == 4 and a[0] == 'fatia':
        fatia(int(a[1]), int(a[2]), a[3])
    elif len(a) == 3 and a[0] == 'juntar':
        juntar_fatias(a[1], a[2])
    else:
        print(__doc__); print('uso: build_ports.py fatia <i> <n> <saida.json> | juntar <pasta> <portos.json>'); sys.exit(2)
