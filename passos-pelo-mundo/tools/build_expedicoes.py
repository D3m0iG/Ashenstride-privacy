#!/usr/bin/env python3
"""Gera data/expedicoes.json: o percurso, as etapas, os pontos de interesse e os postais de cada expedição.

Percurso: encaminhamento a pé (OSRM, perfil "foot", dados do OpenStreetMap) por uma lista de localidades por onde
passa o caminho. Pontos e postais: itens do Wikidata com foto, perto do percurso (até 600 m), escolhidos pelo nº de
edições da Wikipédia; a foto, o autor e a licença vêm da Commons (só CC0, domínio público, CC BY e CC BY-SA).
Saída: {"v":1,"e":[ {id, pt, en, cadeia, parte, nivel, km, rota:[[lon,lat],...], etapas:[...], fim:{...}} ]}
Só usa a biblioteca padrão do Python. Precisa de internet.
"""
import json, math, os, re, sys, time, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_postais import pedir, sparql, ficheiro, commons_info, aceita, DATA  # noqa

OSRM = 'https://routing.openstreetmap.de/routed-foot/route/v1/foot/'

EXPS = [
    {'id': 'santiago-pt', 'pt': 'Caminho Português: de Tui a Santiago', 'en': 'Portuguese Way: Tui to Santiago',
     'cadeia': 'santiago', 'parte': 1, 'nivel': 2, 'cc': ['ES'], 'pref': ['catedral', 'cathedral'], 'xp': 4000, 'ac': 1500,
     'titulo': ['Peregrino de Santiago', 'Pilgrim of Santiago'],
     'souv': ['concha', 'Concha de vieira do peregrino', "Pilgrim's scallop shell"],
     'pts': [('Tui', -8.6446, 42.0463), ('O Porriño', -8.6197, 42.1613), ('Redondela', -8.6104, 42.2842),
             ('Pontevedra', -8.6446, 42.4310), ('Caldas de Reis', -8.6370, 42.6033), ('Padrón', -8.6592, 42.7370),
             ('Santiago de Compostela', -8.5449, 42.8806)]},
    {'id': 'fatima', 'pt': 'Caminho de Fátima: de Lisboa ao Santuário', 'en': 'Fátima Way: Lisbon to the Sanctuary',
     'cadeia': 'fatima', 'parte': 1, 'nivel': 3, 'cc': ['PT'], 'pref': ['santuário', 'sanctuary', 'basílica', 'basilica'], 'xp': 8000, 'ac': 3000,
     'titulo': ['Peregrino de Fátima', 'Pilgrim of Fátima'],
     'souv': ['vela', 'Vela de peregrino', "Pilgrim's candle"],
     'pts': [('Lisboa', -9.1330, 38.7101), ('Alverca do Ribatejo', -9.0393, 38.8939), ('Vila Franca de Xira', -8.9899, 38.9553),
             ('Azambuja', -8.8689, 39.0678), ('Santarém', -8.6866, 39.2369), ('Alcanena', -8.6667, 39.4608),
             ('Fátima', -8.6733, 39.6313)]},
]


# tipos (instância de) que servem de ponto de interesse; localidades que servem de postal de etapa
WL_POI = {'Q16970', 'Q1370598', 'Q317557', 'Q108325', 'Q2977', 'Q163687', 'Q44613', 'Q160742', 'Q23413', 'Q57831', 'Q12518', 'Q12280', 'Q537127',
          'Q33506', 'Q16560', 'Q22698', 'Q34038', 'Q39715', 'Q483453', 'Q4989906', 'Q5003624', 'Q697295', 'Q839954', 'Q570116', 'Q2065736',
          'Q1763828', 'Q3947', 'Q1021290', 'Q41176'}
WL_TOWN = {'Q515', 'Q3957', 'Q486972', 'Q2074737', 'Q13217644', 'Q15284', 'Q1549591'}


def tipo(it):
    if it['her'] or (it['ty'] & WL_POI): return 'poi'
    if it['ty'] & WL_TOWN: return 'town'
    return ''


def hav(a, b):
    R = 6371000.0
    la1, la2 = math.radians(a[1]), math.radians(b[1])
    dl = math.radians(b[0] - a[0]); dp = la2 - la1
    h = math.sin(dp / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def acumula(pts):
    d = [0.0]
    for i in range(1, len(pts)): d.append(d[-1] + hav(pts[i - 1], pts[i]))
    return d


def reamostra(pts, passo=150.0):
    """Um ponto a cada ~passo metros (mantém os extremos)."""
    cum = acumula(pts); tot = cum[-1]; out = [pts[0]]; alvo = passo; j = 1
    while alvo < tot:
        while cum[j] < alvo: j += 1
        t = (alvo - cum[j - 1]) / max(1e-9, cum[j] - cum[j - 1])
        out.append((pts[j - 1][0] + (pts[j][0] - pts[j - 1][0]) * t, pts[j - 1][1] + (pts[j][1] - pts[j - 1][1]) * t))
        alvo += passo
    out.append(pts[-1]); return out


def projeta(rota, cum, p):
    """Distância (m) ao longo da rota do ponto mais próximo e distância (m) de p à rota."""
    best = (1e18, 0.0)
    kx = math.cos(math.radians(p[1]))
    for i in range(1, len(rota)):
        a, b = rota[i - 1], rota[i]
        ax, ay, bx, by = a[0] * kx, a[1], b[0] * kx, b[1]
        px, py = p[0] * kx, p[1]
        dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy
        t = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
        q = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
        dd = hav(p, q)
        if dd < best[0]: best = (dd, cum[i - 1] + (cum[i] - cum[i - 1]) * t)
    return best[1], best[0]


def rota_a_pe(pts):
    coords = ';'.join('%.5f,%.5f' % (x[1], x[2]) for x in pts)
    r = pedir(OSRM + coords + '?overview=full&geometries=geojson&steps=false')
    if not r or r.get('code') != 'Ok': sys.exit('sem rota: %s' % (r and r.get('code')))
    return [tuple(c) for c in r['routes'][0]['geometry']['coordinates']]


def candidatos_perto(rota, raio_km=3.5, passo_km=5.0):
    cum = acumula(rota); tot = cum[-1]; out = {}
    alvo = 0.0; j = 0
    while True:
        while j < len(cum) - 1 and cum[j] < alvo: j += 1
        c = rota[min(j, len(rota) - 1)]
        q = ('SELECT ?i ?loc ?n ?im ?lp ?le ?dp ?de ?her ?ty WHERE { SERVICE wikibase:around { ?i wdt:P625 ?loc . bd:serviceParam wikibase:center "Point(%.5f %.5f)"^^geo:wktLiteral . '
             'bd:serviceParam wikibase:radius "%.1f" } ?i wdt:P18 ?im ; wikibase:sitelinks ?n . FILTER(?n >= 2) '
             'OPTIONAL { ?i rdfs:label ?lp FILTER(lang(?lp)="pt") } OPTIONAL { ?i rdfs:label ?le FILTER(lang(?le)="en") } '
             'OPTIONAL { ?i schema:description ?dp FILTER(lang(?dp)="pt") } OPTIONAL { ?i schema:description ?de FILTER(lang(?de)="en") } OPTIONAL { ?i wdt:P1435 ?her } OPTIONAL { ?i wdt:P31 ?ty } }') % (c[0], c[1], raio_km)
        for b in sparql(q):
            qid = b['i']['value'].rsplit('/', 1)[-1]
            loc = b['loc']['value'].replace('Point(', '').replace(')', '').split()
            it = out.setdefault(qid, {'q': qid, 'p': (float(loc[0]), float(loc[1])), 'n': int(b['n']['value']), 'f': [], 'pt': '', 'en': '', 'dp': '', 'de': '', 'her': False, 'ty': set()})
            if 'her' in b: it['her'] = True
            if 'ty' in b: it['ty'].add(b['ty']['value'].rsplit('/', 1)[-1])
            f = ficheiro(b['im']['value'])
            if f not in it['f']: it['f'].append(f)
            for k, kk in (('lp', 'pt'), ('le', 'en'), ('dp', 'dp'), ('de', 'de')):
                if k in b and not it[kk]: it[kk] = b[k]['value']
        time.sleep(1.5)
        if alvo >= tot: break
        alvo = min(tot, alvo + passo_km * 1000)
    return out


def main():
    saida = sys.argv[1] if len(sys.argv) > 1 else os.path.join(DATA, 'expedicoes.json')
    res = []
    for E in EXPS:
        print('==', E['id'], flush=True)
        bruta = rota_a_pe(E['pts'])
        rota = reamostra(bruta, 150.0); cum = acumula(rota); tot = cum[-1]
        print('  rota: %d pontos, %.1f km' % (len(rota), tot / 1000), flush=True)
        # etapas: entre localidades consecutivas
        fins = [projeta(rota, cum, (x[1], x[2]))[0] for x in E['pts']]
        fins[-1] = tot
        for i in range(1, len(fins)): fins[i] = max(fins[i], fins[i - 1] + 500)
        fins[-1] = tot
        cand = candidatos_perto(rota)
        print('  candidatos com foto:', len(cand), flush=True)
        lista = []
        for it in cand.values():
            d, dist = projeta(rota, cum, it['p'])
            if dist <= 600 and (it['pt'] or it['en']) and not re.search(r'esta[cç][aã]o|estaci[oó]n|railway station|train station|bus station', (it['pt'] + ' ' + it['en']).lower()): it['d'] = d; it['dist'] = dist; lista.append(it)
        info = {}
        commons_info([f for it in lista for f in it['f']], info, E['id'])
        def foto(it, nivel=0):
            for niv in (nivel, 1):
                for f in it['f']:
                    x = info.get(f) or info.get(f.replace(' ', '_'))
                    if aceita(x, niv): return f, x
            return None, None
        ok = []
        for it in lista:
            f, x = foto(it)
            if f:
                art = x[1] or 'Wikimedia Commons'
                if len(art) > 80: art = art[:77].rstrip() + '…'
                it['file'] = [f, art, x[0].replace('Public domain', 'PD'), 1 if x[3] > x[2] * 1.1 else 0]
                ok.append(it)
        print('  com foto aceite perto do percurso:', len(ok), flush=True)
        def nome(it): return it['pt'] or it['en'] or it['q']
        def fmt(it, extra=None):
            o = {'q': it['q'], 'pt': it['pt'] or it['en'], 'en': it['en'] or it['pt'], 'dp': it['dp'][:140], 'de': it['de'][:140], 'd': round(it['d']),
                 'f': it['file'][0], 'a': it['file'][1], 'l': it['file'][2]}
            if it['file'][3]: o['up'] = 1
            if extra: o.update(extra)
            return o
        usados = set(); etapas = []
        ini = 0.0
        for i in range(1, len(E['pts'])):
            fim = fins[i]
            ultima = i == len(E['pts']) - 1
            ordT = {'poi': 0, 'town': 1, '': 2}
            dentro = sorted([it for it in ok if ini <= it['d'] < fim + 1200 and it['q'] not in usados and (not ultima or it['d'] < tot - 1500)], key=lambda t: (ordT[tipo(t)], -t['n']))
            pc = dentro[0] if dentro else None
            if pc: usados.add(pc['q'])
            pois = []
            for it in dentro[1:]:
                if len(pois) >= 4: break
                if it['q'] in usados: continue
                if all(abs(it['d'] - p['d']) >= 1800 for p in pois) and (not pc or abs(it['d'] - pc['d']) >= 1200):
                    pois.append(it); usados.add(it['q'])
            pois.sort(key=lambda t: t['d'])
            etapas.append({'pt': '%s → %s' % (E['pts'][i - 1][0], E['pts'][i][0]), 'en': '%s → %s' % (E['pts'][i - 1][0], E['pts'][i][0]),
                           'fim': round(fim), 'pc': fmt(pc, {'r': 2}) if pc else None, 'pois': [fmt(p) for p in pois]})
            print('  etapa %d %s: %.1f km, postal=%s, %d pontos' % (i, etapas[-1]['pt'], (fim - ini) / 1000, pc and nome(pc), len(pois)), flush=True)
            ini = fim
        # postal lendário de conclusão: a melhor foto junto ao destino
        perto = sorted([it for it in ok if it['d'] > tot - 2500], key=lambda t: -t['n'])
        pref = [it for it in perto if any(k in nome(it).lower() for k in E['pref'])]
        fin = pref[0] if pref else (perto[0] if perto else None)
        if fin and any(e['pc'] and e['pc']['q'] == fin['q'] for e in etapas):
            for e in etapas:
                if e['pc'] and e['pc']['q'] == fin['q']: e['pc'] = None
        if not fin: print('  ATENCAO: sem foto para o postal final', flush=True)
        res.append({'id': E['id'], 'pt': E['pt'], 'en': E['en'], 'cadeia': E['cadeia'], 'parte': E['parte'], 'nivel': E['nivel'], 'cc': E['cc'],
                    'xp': E['xp'], 'ac': E['ac'], 'titulo': E['titulo'], 'souv': E['souv'], 'km': round(tot / 1000, 1),
                    'rota': [[round(p[0], 5), round(p[1], 5)] for p in rota], 'etapas': etapas,
                    'fim': fmt(fin, {'r': 4}) if fin else None})
    json.dump({'v': 1, 'e': res}, open(saida, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('expedicoes.json: %d KB' % (os.path.getsize(saida) // 1024))


if __name__ == '__main__':
    main()
