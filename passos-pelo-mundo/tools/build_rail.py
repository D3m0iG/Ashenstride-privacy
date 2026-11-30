#!/usr/bin/env python3
"""Gera a rede de comboios do Stepyssey a partir do OpenStreetMap.

Dois passos:

  1. extrair  <nome> <ficheiro.osm> <saida.json>
     Lê um extracto XML só com linhas (railway=rail) e estações, e escreve um
     "esqueleto": nós de cruzamento/estação e as ligações entre eles, com os
     metros reais da linha. Corre uma vez por grupo de países (workflow).

  2. juntar   <pasta com os esqueletos> [saida.json]
     Junta os esqueletos (liga as pontas das linhas que atravessam fronteiras),
     escolhe a estação de cada cidade (15 000 habitantes ou mais, capital ou
     capital de distrito) e calcula as ligações directas entre estações vizinhas.
     Escreve data/trens.json:
       {"v":1, "stations":[[lon,lat,"nome"],...], "links":[[i,j,metros],...]}

Dados do OpenStreetMap: licença ODbL.
Só linhas de passageiros prováveis: railway=rail, sem service (pátios, desvios)
e sem usage industrial/militar/turístico.
"""
import json, math, os, sys, heapq, glob
import xml.etree.ElementTree as ET
from array import array
import numpy as np
from scipy.spatial import cKDTree

AQUI = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(AQUI, '..', 'data')

SERVICO_FORA = {'yard', 'siding', 'spur', 'crossover'}
USO_FORA = {'industrial', 'military', 'tourism', 'test'}
ESTACAO_FORA = {'subway', 'light_rail', 'monorail', 'funicular', 'tram', 'miniature'}
SNAP_ESTACAO_M = 800      # estação → nó de linha mais próximo
POR_CIDADE_M = 6000       # estação da cidade: a mais próxima do centro, até 6 km
PONTA_M = 2000            # pontas de linha de regiões vizinhas ligam-se até 2 km
SOBREPOR_M = 25           # nós de regiões diferentes a menos de 25 m são o mesmo sítio
LIGACAO_MAX_M = 700000    # uma ligação directa entre estações vizinhas não passa disto
GEO_M = 200               # desenho das linhas: pontos pelo menos a 200 m uns dos outros (esqueleto)
LINHA_M = 800             # desenho final de cada ligação: pontos pelo menos a 800 m uns dos outros (sobe sozinho se o ficheiro passar de LINHAS_MAX_MB)
ZONA_M = 1500             # à volta de cada estação escolhida: chegar a esta zona é chegar à estação (linhas paralelas não contornam estações)
HAB_MIN = 15000           # cidades com estação: 15 000 habitantes ou mais (antes 50 000), mais capitais e capitais de distrito
POR_ESTACAO = 8           # cada estação fica ligada, no máximo, às 8 vizinhas mais próximas
LINHAS_MAX_MB = 25        # o telemóvel descarrega este ficheiro todo ao comprar o primeiro bilhete


def enc_poly(coords, prec=5):
    """Polyline codificada (mesmo formato que o Valhalla/o jogo lêem)."""
    f = 10 ** prec; out = []; pl = 0; pg = 0
    def enc(v):
        v = ~(v << 1) if v < 0 else v << 1
        while v >= 0x20:
            out.append(chr((0x20 | (v & 0x1f)) + 63)); v >>= 5
        out.append(chr(v + 63))
    for lo, la in coords:
        a, b = int(round(la * f)), int(round(lo * f))
        enc(a - pl); enc(b - pg); pl, pg = a, b
    return ''.join(out)


def dec_poly(s, prec=5):
    f = 10.0 ** prec; i = 0; lat = 0; lng = 0; out = []
    while i < len(s):
        for k in (0, 1):
            shift = 0; res = 0
            while True:
                b = ord(s[i]) - 63; i += 1
                res |= (b & 0x1f) << shift; shift += 5
                if b < 0x20: break
            d = ~(res >> 1) if res & 1 else res >> 1
            if k == 0: lat += d
            else: lng += d
        out.append((lng / f, lat / f))
    return out


def decimar(pts, min_m):
    if len(pts) < 3: return list(pts)
    out = [pts[0]]; last = pts[0]
    for p in pts[1:-1]:
        if hav(last[0], last[1], p[0], p[1]) >= min_m:
            out.append(p); last = p
    out.append(pts[-1])
    return out


def hav(lon1, lat1, lon2, lat2):
    R = 6371008.8
    p1, p2 = math.radians(lat1), math.radians(lat2)
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def xyz(lon, lat):
    """Pontos na esfera (metros): serve para procurar vizinhos com a distância em linha recta."""
    R = 6371008.8
    lo, la = np.radians(np.asarray(lon, dtype=float)), np.radians(np.asarray(lat, dtype=float))
    return np.column_stack((R * np.cos(la) * np.cos(lo), R * np.cos(la) * np.sin(lo), R * np.sin(la)))


def estacao_valida(tags):
    if tags.get('railway') != 'station' and not (tags.get('public_transport') == 'station' and tags.get('train') == 'yes'):
        return False
    if tags.get('station') in ESTACAO_FORA:
        return False
    if tags.get('railway') == 'station' and tags.get('subway') == 'yes' and tags.get('train') != 'yes':
        return False
    return bool(tags.get('name') or tags.get('int_name') or tags.get('name:en'))


def linha_valida(tags):
    if tags.get('railway') != 'rail':
        return False
    if tags.get('service') in SERVICO_FORA:
        return False
    if tags.get('usage') in USO_FORA:
        return False
    return True


def extrair(nome, entrada, saida):
    ids, lons, lats = array('q'), array('d'), array('d')
    vias = []            # listas de ids de nós
    estacoes = []        # (id, lon, lat, nome)
    raiz = None; cont = 0
    for ev, el in ET.iterparse(entrada, events=('start', 'end')):
        if ev == 'start':
            if raiz is None: raiz = el
            continue
        cont += 1
        if cont % 200000 == 0: raiz.clear()
        tag = el.tag
        if tag == 'node':
            ids.append(int(el.get('id'))); lons.append(float(el.get('lon'))); lats.append(float(el.get('lat')))
            if len(el):
                tags = {t.get('k'): t.get('v') for t in el.findall('tag')}
                if tags and estacao_valida(tags):
                    estacoes.append((int(el.get('id')), float(el.get('lon')), float(el.get('lat')),
                                     tags.get('name') or tags.get('int_name') or tags.get('name:en')))
            el.clear()
        elif tag == 'way':
            tags = {t.get('k'): t.get('v') for t in el.findall('tag')}
            if linha_valida(tags):
                nds = [int(n.get('ref')) for n in el.findall('nd')]
                if len(nds) >= 2:
                    vias.append(nds)
            el.clear()
        elif tag == 'relation':
            el.clear()
    ids = np.frombuffer(ids, dtype=np.int64); lons = np.frombuffer(lons, dtype=np.float64); lats = np.frombuffer(lats, dtype=np.float64)
    ordem = np.argsort(ids); ids, lons, lats = ids[ordem], lons[ordem], lats[ordem]

    def pos(refs):
        r = np.asarray(refs, dtype=np.int64)
        i = np.searchsorted(ids, r)
        i[i >= len(ids)] = 0
        ok = ids[i] == r
        return i, ok

    # nós das vias, sem referências a nós que o extracto não trouxe
    vias2 = []
    for nds in vias:
        i, ok = pos(nds)
        i = i[ok]
        if len(i) >= 2:
            vias2.append(i)
    if not vias2:
        json.dump({'nome': nome, 'nodes': [], 'edges': [], 'stations': []}, open(saida, 'w'))
        print(nome, ': sem linhas'); return
    todos = np.concatenate(vias2)
    uso = np.bincount(todos, minlength=len(ids))
    chave = np.zeros(len(ids), dtype=bool)
    chave[uso >= 2] = True
    for i in vias2:
        chave[i[0]] = True; chave[i[-1]] = True

    # estação → nó de linha mais próximo (até 800 m)
    nos_linha = np.unique(todos)
    est_nos = []
    if estacoes and len(nos_linha):
        arv = cKDTree(xyz(lons[nos_linha], lats[nos_linha]))
        pts = xyz([e[1] for e in estacoes], [e[2] for e in estacoes])
        d, k = arv.query(pts, distance_upper_bound=SNAP_ESTACAO_M)
        for e, dd, kk in zip(estacoes, d, k):
            if np.isfinite(dd):
                no = int(nos_linha[kk]); chave[no] = True; est_nos.append((e, no))

    # grafo entre nós-chave, com os metros da linha
    adj = {}   # adj[a][b] = (metros, pontos intermédios de a para b)
    def liga(a, b, m, geo):
        if a == b: return
        x = adj.setdefault(a, {}); y = adj.setdefault(b, {})
        if b not in x or m < x[b][0]: x[b] = (m, geo); y[a] = (m, geo[::-1])
    for i in vias2:
        ult = int(i[0]); acc = 0.0; geo = []; ultp = (float(lons[ult]), float(lats[ult]))
        for q in range(1, len(i)):
            a, b = int(i[q - 1]), int(i[q])
            acc += hav(lons[a], lats[a], lons[b], lats[b])
            if chave[b]:
                liga(ult, b, acc, geo); ult = b; acc = 0.0; geo = []; ultp = (float(lons[b]), float(lats[b]))
            else:
                pb = (float(lons[b]), float(lats[b]))
                if hav(ultp[0], ultp[1], pb[0], pb[1]) >= GEO_M:
                    geo.append(pb); ultp = pb
    # contrai os nós de grau 2 que não são estações
    guarda = {no for _, no in est_nos}
    for no in list(adj.keys()):
        v = adj.get(no)
        if v is None or no in guarda or len(v) != 2: continue
        (a, (ma, ga)), (b, (mb, gb)) = list(v.items())
        if a == b: continue
        del adj[a][no]; del adj[b][no]; del adj[no]
        m = ma + mb
        geo = ga[::-1] + [(float(lons[no]), float(lats[no]))] + gb   # de a para b, passando por no
        if b not in adj[a] or m < adj[a][b][0]: adj[a][b] = (m, geo); adj[b][a] = (m, geo[::-1])
    nos = sorted(adj.keys())
    for e, no in est_nos:
        if no not in adj: adj[no] = {}
    nos = sorted(adj.keys())
    idx = {n: k for k, n in enumerate(nos)}
    edges = []
    for a in nos:
        for b, (m, geo) in adj[a].items():
            if a < b: edges.append([idx[a], idx[b], int(round(m)), enc_poly(geo) if geo else ''])
    estacoes_out = [[round(e[1], 5), round(e[2], 5), e[3], idx[no]] for e, no in est_nos]
    json.dump({'nome': nome, 'nodes': [[round(float(lons[n]), 5), round(float(lats[n]), 5)] for n in nos],
               'edges': edges, 'stations': estacoes_out}, open(saida, 'w'), ensure_ascii=False, separators=(',', ':'))
    print(nome, ':', len(nos), 'nós,', len(edges), 'ligações,', len(estacoes_out), 'estações')


def juntar(pasta, saida=None):
    saida = saida or os.path.join(DATA, 'trens.json')
    lon, lat, reg = [], [], []
    edges, estacoes = [], []   # estações: (lon, lat, nome, nó global)
    off = 0
    for r, f in enumerate(sorted(glob.glob(os.path.join(pasta, '*.json')))):
        j = json.load(open(f, encoding='utf-8'))
        for n in j['nodes']:
            lon.append(n[0]); lat.append(n[1]); reg.append(r)
        for e in j['edges']:
            edges.append((e[0] + off, e[1] + off, e[2], e[3] if len(e) > 3 else ''))
        for s in j['stations']:
            estacoes.append((s[0], s[1], s[2], s[3] + off))
        off += len(j['nodes'])
    N = len(lon)
    print('nós:', N, 'ligações:', len(edges), 'estações brutas:', len(estacoes))
    if N == 0:
        raise SystemExit('sem dados')
    lon = np.array(lon); lat = np.array(lat); reg = np.array(reg)
    adj = [dict() for _ in range(N)]
    geoms = {}   # (a, b) com a < b → polyline de a para b (só onde há desenho)
    def liga(a, b, m, poly=''):
        if a == b: return
        if b not in adj[a] or m < adj[a][b]:
            adj[a][b] = m; adj[b][a] = m
            if poly and a < b: geoms[(a, b)] = poly
            elif poly: geoms[(b, a)] = enc_poly(dec_poly(poly)[::-1])
            else: geoms.pop((min(a, b), max(a, b)), None)
    for a, b, m, poly in edges:
        liga(a, b, m, poly)
    # junta regiões vizinhas
    arv = cKDTree(xyz(lon, lat))
    novas = 0
    for a, b in arv.query_pairs(SOBREPOR_M):
        if reg[a] != reg[b]:
            liga(a, b, int(hav(lon[a], lat[a], lon[b], lat[b]))); novas += 1
    pontas = [i for i in range(N) if len(adj[i]) == 1]
    if pontas:
        pts = xyz(lon[pontas], lat[pontas])
        for i, viz in zip(pontas, arv.query_ball_point(pts, PONTA_M)):
            for k in viz:
                if reg[k] != reg[i]:
                    liga(i, k, int(hav(lon[i], lat[i], lon[k], lat[k]))); novas += 1
    print('ligações entre regiões:', novas, '| pontas de linha:', len(pontas))

    # cidades grandes → estação mais próxima do centro (até 6 km)
    cid = json.load(open(os.path.join(DATA, 'cidades.json'), encoding='utf-8'))
    hubs = [c for c in cid if c[6] >= HAB_MIN or c[7] or (len(c) > 8 and c[8])]   # todas as cidades do ficheiro (15 000 hab. ou mais), capitais e capitais de distrito
    est_pts = xyz([e[0] for e in estacoes], [e[1] for e in estacoes])
    earv = cKDTree(est_pts)
    hub_pts = xyz([c[4] for c in hubs], [c[5] for c in hubs])
    d, k = earv.query(hub_pts, distance_upper_bound=POR_CIDADE_M)
    escolhidas = {}   # nó global → índice de estação escolhida (a primeira por nó)
    for c, dd, kk in zip(hubs, d, k):
        if np.isfinite(dd):
            e = estacoes[kk]
            escolhidas.setdefault(e[3], e)
    print('cidades grandes:', len(hubs), '| com estação:', int(np.isfinite(d).sum()), '| estações distintas:', len(escolhidas))

    # ligações directas entre estações vizinhas: a pesquisa pára ao entrar na zona de outra estação escolhida
    sno = sorted(escolhidas.keys())
    sidx = {n: i for i, n in enumerate(sno)}
    snp = xyz(lon[sno], lat[sno])
    zd, zk = cKDTree(snp).query(xyz(lon, lat), distance_upper_bound=ZONA_M)
    zona = np.where(np.isfinite(zd), zk, -1)
    links = {}   # (a, b) → (metros, caminho de nós até à zona de b)
    for s in sno:
        a = sidx[s]
        dist = {s: 0.0}; prev = {}; pq = [(0.0, s)]
        while pq:
            dd, u = heapq.heappop(pq)
            if dd > dist.get(u, 1e18): continue
            zu = int(zona[u])
            if zu >= 0 and zu != a:
                b = zu
                if a < b:
                    key = (a, b)
                    if key not in links or dd < links[key][0]:
                        cam = [u]
                        while cam[-1] != s: cam.append(prev[cam[-1]])
                        links[key] = (dd, cam[::-1])
                elif (b, a) not in links:
                    links[(b, a)] = None   # a outra ponta ainda vai ligar
                continue   # não atravessa a zona de outra estação
            for v, m in adj[u].items():
                nd = dd + m
                if nd <= LIGACAO_MAX_M and nd < dist.get(v, 1e18):
                    dist[v] = nd; prev[v] = u; heapq.heappush(pq, (nd, v))
    links = {k: v for k, v in links.items() if v}
    # cada estação guarda só as POR_ESTACAO ligações mais curtas (de qualquer das pontas)
    por = {}
    for (a, b), v in links.items():
        por.setdefault(a, []).append((v[0], (a, b))); por.setdefault(b, []).append((v[0], (a, b)))
    manter = set()
    for lst in por.values():
        lst.sort()
        for _, k in lst[:POR_ESTACAO]: manter.add(k)
    print('ligações directas:', len(links), '| depois de limitar a', POR_ESTACAO, 'por estação:', len(manter))
    links = {k: v for k, v in links.items() if k in manter}
    def desenho(a, b, caminho, linha_m):
        pts = [(float(lon[caminho[0]]), float(lat[caminho[0]]))]
        for x, y in zip(caminho, caminho[1:]):
            g = geoms.get((x, y)) if x < y else geoms.get((y, x))
            if g:
                mid = dec_poly(g)
                if x > y: mid = mid[::-1]
                pts.extend(mid)
            pts.append((float(lon[y]), float(lat[y])))
        fim = sno[b]; pts.append((float(lon[fim]), float(lat[fim])))   # até à estação, dentro da zona
        return enc_poly(decimar(pts, linha_m))
    out = {'v': 1,
           'stations': [[round(escolhidas[n][0], 4), round(escolhidas[n][1], 4), escolhidas[n][2]] for n in sno],
           'links': [[a, b, int(round(v[0]))] for (a, b), v in sorted(links.items())]}
    with open(saida, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
    linhas = os.path.join(os.path.dirname(os.path.abspath(saida)), 'trens_linhas.json')
    ordem = sorted(links.items())
    linha_m = LINHA_M
    while True:   # desenhos, na mesma ordem das ligações; se o ficheiro for grande demais, desenha com menos pontos
        paths = [desenho(k[0], k[1], v[1], linha_m) for k, v in ordem]
        tam = sum(len(x) for x in paths) / 1048576.0
        if tam <= LINHAS_MAX_MB or linha_m > 20000: break
        linha_m = int(linha_m * 1.6); print('desenhos com', round(tam, 1), 'MB: a refazer com pontos a', linha_m, 'm')
    with open(linhas, 'w', encoding='utf-8') as f:
        json.dump({'v': 1, 'paths': paths}, f, separators=(',', ':'))
    print('trens_linhas.json:', os.path.getsize(linhas) // 1024, 'KB')
    print('trens.json:', len(out['stations']), 'estações,', len(out['links']), 'ligações,', os.path.getsize(saida) // 1024, 'KB')


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) == 4 and a[0] == 'extrair':
        extrair(a[1], a[2], a[3])
    elif len(a) in (2, 3) and a[0] == 'juntar':
        juntar(a[1], a[2] if len(a) == 3 else None)
    else:
        print(__doc__); sys.exit(2)
