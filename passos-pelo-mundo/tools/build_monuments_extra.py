#!/usr/bin/env python3
"""Acrescenta monumentos ao data/monumentos.json, país a país, a partir do Wikidata (CC0).

Dois passos:
  fatia <i> <n> <saida.json>   procura os monumentos dos países desta fatia (países em fatias para
                               não sobrecarregar o servidor do Wikidata). Grava depois de cada país.
  juntar <pasta> [saida]       junta as fatias com o monumentos.json que já existe, dá país aos que
                               não têm (pela cidade mais próxima) e guarda alguns por cidade:
                               capitais e cidades de 1 milhão ou mais 30, de 300 000 15,
                               de 100 000 8, as outras 4 (UNESCO e muito famosos ficam sempre).
Linhas: [qid, nome pt, nome en, país, lon, lat, edições da Wikipédia, classe]
Só usa a biblioteca padrão do Python. Precisa de internet (query.wikidata.org).
"""
import json, math, os, sys, time, urllib.parse, urllib.request
from collections import Counter, defaultdict

AQUI = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(AQUI, '..', 'data')
UA = 'Stepyssey-build-monuments/1.0 (https://github.com/D3m0iG/Ashenstride-privacy)'

CLASSES = {
    'Q570116': 'atração turística', 'Q2319498': 'marco', 'Q4989906': 'monumento', 'Q23413': 'castelo',
    'Q16560': 'palácio', 'Q2977': 'catedral', 'Q16970': 'igreja', 'Q44539': 'templo', 'Q32815': 'mesquita',
    'Q33506': 'museu', 'Q12280': 'ponte', 'Q12518': 'torre', 'Q839954': 'sítio arqueológico',
    'Q179700': 'estátua', 'Q1081138': 'sítio histórico', 'Q57821': 'fortaleza', 'Q39715': 'farol',
    'Q46169': 'parque nacional', 'Q34038': 'cascata', 'Q8072': 'vulcão', 'Q483110': 'estádio',
    'Q1107656': 'jardim', 'Q153562': 'ópera', 'Q24354': 'teatro',
}
# países cujo Wikidata guarda os monumentos noutra entidade (ex.: Reino dos Países Baixos)
EXTRA_PAIS = {'NL': 'Q29999'}


def sparql(q):
    url = 'https://query.wikidata.org/sparql?format=json&query=' + urllib.parse.quote(q)
    for i in range(3):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/sparql-results+json'})
            return json.load(urllib.request.urlopen(req, timeout=90))['results']['bindings']
        except Exception as e:  # noqa
            print('   falha SPARQL', i + 1, str(e)[:100], flush=True); time.sleep(12 * (i + 1))
    return None


def one(b, k): return b.get(k, {}).get('value')


def paises():
    cid = json.load(open(os.path.join(DATA, 'cidades.json'), encoding='utf-8'))
    n = Counter(c[3] for c in cid)
    return sorted(n.items(), key=lambda x: (-x[1], x[0]))   # (código, nº de cidades), os maiores primeiro


def parametros(ncid):
    if ncid >= 1000: return 6, 700
    if ncid >= 300: return 5, 400
    if ncid >= 100: return 4, 200
    if ncid >= 30: return 3, 100
    return 2, 40


def filtro_pais(cc):
    base = '{ ?item wdt:P17 ?c . ?c wdt:P297 "%s" }' % cc
    if cc in EXTRA_PAIS: base += ' UNION { ?item wdt:P17 wd:%s }' % EXTRA_PAIS[cc]
    return base


def consulta(cc, classes, minsl, lim, unesco=False):
    if unesco:
        corpo = '%s ?item wdt:P1435 wd:Q9259 ; wdt:P625 ?coord ; wikibase:sitelinks ?sl . BIND("UNESCO" AS ?cls)' % filtro_pais(cc)
    else:
        corpo = '%s VALUES ?cls { %s } ?item wdt:P31 ?cls ; wdt:P625 ?coord ; wikibase:sitelinks ?sl .' % (
            filtro_pais(cc), ' '.join('wd:' + c for c in classes))
    return ('SELECT ?item ?coord ?sl ?cls ?lpt ?len WHERE { %s FILTER(?sl >= %d) '
            'OPTIONAL{?item rdfs:label ?lpt FILTER(lang(?lpt)="pt")} OPTIONAL{?item rdfs:label ?len FILTER(lang(?len)="en")} } '
            'ORDER BY DESC(?sl) LIMIT %d') % (corpo, minsl, lim)


def linhas(res, cc, achados):
    n = 0
    for b in res or []:
        qid = one(b, 'item').rsplit('/', 1)[-1]
        c = one(b, 'coord') or ''
        if not c.startswith('Point('): continue
        lon, lat = [float(x) for x in c[6:-1].split()]
        en = one(b, 'len'); pt = one(b, 'lpt') or en
        if not (en or pt): continue
        cls = one(b, 'cls') or ''
        nome = 'UNESCO' if cls == 'UNESCO' else CLASSES.get(cls.rsplit('/', 1)[-1], 'monumento')
        if qid not in achados:
            achados[qid] = [qid, pt or en, en or pt, cc, round(lon, 4), round(lat, 4), int(one(b, 'sl')), nome]; n += 1
    return n


def fatia(i, n, saida):
    todos = paises()
    minhas = [p for k, p in enumerate(todos) if k % n == i]
    print('fatia %d/%d: %d países' % (i, n, len(minhas)), flush=True)
    achados = {}
    for cc, ncid in minhas:
        minsl, lim = parametros(ncid)
        antes = len(achados)
        res = sparql(consulta(cc, list(CLASSES), minsl, lim)); time.sleep(2)
        if res is None:   # país grande demais para uma só pergunta: classe a classe
            print('  %s: a repetir classe a classe' % cc, flush=True)
            for cls in CLASSES:
                r = sparql(consulta(cc, [cls], minsl, max(20, lim // 4))); time.sleep(2)
                linhas(r, cc, achados)
        else:
            linhas(res, cc, achados)
        linhas(sparql(consulta(cc, [], 1, 150, unesco=True)), cc, achados); time.sleep(2)
        print('  %s: +%d (cidades %d, sl>=%d, limite %d)' % (cc, len(achados) - antes, ncid, minsl, lim), flush=True)
        with open(saida, 'w', encoding='utf-8') as f:
            json.dump(list(achados.values()), f, ensure_ascii=False, separators=(',', ':'))
    print('fatia pronta:', len(achados), 'monumentos')


def consulta_caixa(sw, ne, classes, minsl, lim, unesco=False):
    """Mesma pergunta, mas por caixa de coordenadas: serve para territórios cujos lugares no Wikidata
    não têm o país certo (Guadalupe, Macau…) e para países em que a pergunta por país devolveu zero."""
    caixa = ('SERVICE wikibase:box { ?item wdt:P625 ?coord . bd:serviceParam wikibase:cornerSouthWest "Point(%.4f %.4f)"^^geo:wktLiteral ; '
             'wikibase:cornerNorthEast "Point(%.4f %.4f)"^^geo:wktLiteral } ') % (sw[0], sw[1], ne[0], ne[1])
    if unesco:
        corpo = caixa + '?item wdt:P1435 wd:Q9259 ; wikibase:sitelinks ?sl . BIND("UNESCO" AS ?cls)'
    else:
        corpo = caixa + 'VALUES ?cls { %s } ?item wdt:P31 ?cls ; wikibase:sitelinks ?sl .' % ' '.join('wd:' + c for c in classes)
    return ('SELECT ?item ?coord ?sl ?cls ?lpt ?len WHERE { %s FILTER(?sl >= %d) '
            'OPTIONAL{?item rdfs:label ?lpt FILTER(lang(?lpt)="pt")} OPTIONAL{?item rdfs:label ?len FILTER(lang(?len)="en")} } '
            'ORDER BY DESC(?sl) LIMIT %d') % (corpo, minsl, lim)


def caixa(saida, forcar=''):
    """Países com cidades e sem nenhum monumento (mais os pedidos em 'forcar'), por caixa de coordenadas."""
    cid = json.load(open(os.path.join(DATA, 'cidades.json'), encoding='utf-8'))
    mons = json.load(open(os.path.join(DATA, 'monumentos.json'), encoding='utf-8'))
    com = set(m[3] for m in mons)
    por = defaultdict(list)
    for c in cid: por[c[3]].append(c)
    alvo = sorted(set(cc for cc in por if cc not in com) | set(x for x in forcar.split(',') if x))
    grade = defaultdict(list)
    for c in cid: grade[(int(c[4] // 1), int(c[5] // 1))].append(c)

    def pais_perto(lon, lat, maxm=40000):
        melhor, bd = None, maxm
        gx, gy = int(lon // 1), int(lat // 1)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for c in grade.get((gx + dx, gy + dy), ()):
                    d = hav(lon, lat, c[4], c[5])
                    if d < bd: bd, melhor = d, c[3]
        return melhor
    print('caixa: %d países: %s' % (len(alvo), ' '.join(alvo)), flush=True)
    achados = {}
    for cc in alvo:
        cs = por[cc]; n = len(cs)
        sw = (min(c[4] for c in cs) - 0.2, min(c[5] for c in cs) - 0.2); ne = (max(c[4] for c in cs) + 0.2, max(c[5] for c in cs) + 0.2)
        minsl, lim = (4, 400) if n >= 100 else (2, 100)
        tmp = {}
        res = sparql(consulta_caixa(sw, ne, list(CLASSES), minsl, lim)); time.sleep(2)
        if res is None:
            for cls in CLASSES:
                linhas(sparql(consulta_caixa(sw, ne, [cls], minsl, max(20, lim // 4))), cc, tmp); time.sleep(2)
        else: linhas(res, cc, tmp)
        linhas(sparql(consulta_caixa(sw, ne, [], 1, 100, unesco=True)), cc, tmp); time.sleep(2)
        bons = 0
        for q, m in tmp.items():   # só os que ficam mesmo neste país (a caixa apanha vizinhos)
            if pais_perto(m[4], m[5]) == cc: achados[q] = m; bons += 1
        print('  %s: caixa %d, ficam %d (cidades %d, sl>=%d)' % (cc, len(tmp), bons, n, minsl), flush=True)
        with open(saida, 'w', encoding='utf-8') as f:
            json.dump(list(achados.values()), f, ensure_ascii=False, separators=(',', ':'))
    print('caixa pronta:', len(achados), 'monumentos')


def hav(lon1, lat1, lon2, lat2):
    R = 6371008.8
    p1, p2 = math.radians(lat1), math.radians(lat2)
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def juntar(pasta, saida=None):
    saida = saida or os.path.join(DATA, 'monumentos.json')
    mons = {m[0]: m for m in json.load(open(os.path.join(DATA, 'monumentos.json'), encoding='utf-8'))}
    antigos = set(mons); antes = len(mons)   # os que já existiam nunca saem
    for f in sorted(os.listdir(pasta)):
        if f.endswith('.json'):
            for m in json.load(open(os.path.join(pasta, f), encoding='utf-8')):
                if m[0] not in mons: mons[m[0]] = m
    cid = json.load(open(os.path.join(DATA, 'cidades.json'), encoding='utf-8'))
    grade = defaultdict(list)
    for c in cid: grade[(int(c[4] // 1), int(c[5] // 1))].append(c)

    def cidade_perto(lon, lat, maxm=60000):
        melhor, bd = None, maxm
        gx, gy = int(lon // 1), int(lat // 1)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for c in grade.get((gx + dx, gy + dy), []):
                    d = hav(lon, lat, c[4], c[5])
                    if d < bd: bd, melhor = d, c
        return melhor
    por_cidade = defaultdict(list); soltos = []
    for m in mons.values():
        c = cidade_perto(m[4], m[5])
        if c and not m[3]: m[3] = c[3]          # sem país: o da cidade mais próxima (ex.: Países Baixos)
        if c: por_cidade[c[0]].append((m, c))
        else: soltos.append(m)
    def limite(c):
        if c[7] or c[6] >= 1000000: return 30
        if c[6] >= 300000: return 15
        if c[6] >= 100000: return 8
        return 4
    saem = []
    for cid_, lst in por_cidade.items():
        c = lst[0][1]; lst.sort(key=lambda x: -x[0][6])
        for k, (m, _) in enumerate(lst):
            if k >= limite(c) and m[0] not in antigos and m[7] != 'UNESCO' and m[6] < 40: saem.append(m[0])
    for q in saem: mons.pop(q, None)
    out = sorted(mons.values(), key=lambda x: -x[6])[:30000]
    json.dump(out, open(saida, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    por_pais = Counter(m[3] for m in out)
    classes = Counter(m[7] for m in out)
    json.dump(dict(classes), open(os.path.join(DATA, 'monumentos_por_classe.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    st_p = os.path.join(DATA, 'estatisticas.json')
    try: st = json.load(open(st_p, encoding='utf-8'))
    except Exception: st = {}  # noqa
    st['monumentos'] = len(out); st['monumentos_sem_pais'] = sum(1 for m in out if not m[3])
    json.dump(st, open(st_p, 'w'), ensure_ascii=False, indent=1)
    print('monumentos: antes %d, depois %d; sem país %d; países com monumentos %d; soltos %d; retirados por limite de cidade %d' % (
        antes, len(out), sum(1 for m in out if not m[3]), len(por_pais), len(soltos), len(saem)))


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) == 4 and a[0] == 'fatia': fatia(int(a[1]), int(a[2]), a[3])
    elif a and a[0] == 'caixa' and len(a) in (2, 3): caixa(a[1], a[2] if len(a) == 3 else '')
    elif len(a) in (2, 3) and a[0] == 'juntar': juntar(a[1], a[2] if len(a) == 3 else None)
    else:
        print(__doc__); sys.exit(2)
