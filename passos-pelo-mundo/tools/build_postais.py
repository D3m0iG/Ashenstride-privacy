#!/usr/bin/env python3
"""Gera data/postais.json: os locais que dão postal, com a foto da Wikimedia Commons.

Candidatos: todos os locais das seleções nacionais, todas as capitais, as 5 maiores cidades de cada
país, os monumentos UNESCO e os 20 monumentos mais famosos de cada país.
Para cada um procura a imagem principal no Wikidata (P18) e, na Commons, o autor, a licença e o
tamanho. Ficam fotos com pelo menos 900 px no lado maior (as em pé levam a marca 1 no fim e usam a
moldura vertical) e licença CC0, domínio público, CC BY ou CC BY-SA (nunca NC nem ND).
O jogo guarda apenas o nome do ficheiro, o autor e a licença; a imagem é pedida à Commons na hora.

Saída: {"v":1,"p":{id: [ficheiro, autor, licença, raridade 0-4, 1 se em pé]}}   (id = "g<geonames>" ou "w<QID>")
Raridade pelo nº de edições da Wikipédia: 4 lendário (3% do topo), 3 épico (9%), 2 raro (20%),
1 incomum (30%), 0 comum.
Só usa a biblioteca padrão do Python. Precisa de internet.
"""
import html, json, os, re, sys, time, urllib.parse, urllib.request
from collections import defaultdict

AQUI = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(AQUI, '..', 'data')
UA = 'Stepyssey-build-postais/1.0 (https://github.com/D3m0iG/Ashenstride-privacy)'
LIC_OK = re.compile(r'^(cc0|public domain|pd\b|cc[ -]by([ -]sa)?[ -]\d)', re.I)


def pedir(url, data=None, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers={'User-Agent': UA, 'Accept': 'application/json'})
            return json.load(urllib.request.urlopen(req, timeout=90))
        except Exception as e:  # noqa
            print('   falha', i + 1, str(e)[:100], flush=True); time.sleep(8 * (i + 1))
    return None


def sparql(q):
    r = pedir('https://query.wikidata.org/sparql', data=urllib.parse.urlencode({'format': 'json', 'query': q}).encode())
    return r['results']['bindings'] if r else []


def ficheiro(url): return urllib.parse.unquote(url.rsplit('/', 1)[-1]).replace('_', ' ')


def candidatos():
    cid = json.load(open(os.path.join(DATA, 'cidades.json'), encoding='utf-8'))
    mon = json.load(open(os.path.join(DATA, 'monumentos.json'), encoding='utf-8'))
    sel = json.load(open(os.path.join(DATA, 'selecao.json'), encoding='utf-8')); sel = sel.get('s', sel)
    em_sel = set(i for v in sel.values() for i in v)
    g, w = set(), {}
    por = defaultdict(list)
    for c in cid:
        if len(c) > 7 and c[7] == 1: g.add(c[0])
        if 'g%s' % c[0] in em_sel: g.add(c[0])
        por[c[3]].append(c)
    for cc, lst in por.items():
        for c in sorted(lst, key=lambda r: -r[6])[:5]: g.add(c[0])
    pm = defaultdict(list)
    for m in mon:
        if m[7] == 'UNESCO' or 'w' + m[0] in em_sel: w[m[0]] = m[6]
        pm[m[3]].append(m)
    for cc, lst in pm.items():
        for m in sorted(lst, key=lambda r: -r[6])[:20]: w[m[0]] = m[6]
    return sorted(g), w


def main():
    saida = sys.argv[1] if len(sys.argv) > 1 else os.path.join(DATA, 'postais.json')
    g, w = candidatos()
    print('candidatos: %d cidades, %d monumentos' % (len(g), len(w)), flush=True)
    img, peso = {}, {}
    qs = sorted(w)
    for i in range(0, len(qs), 250):
        vals = ' '.join('wd:' + q for q in qs[i:i + 250])
        for b in sparql('SELECT ?i (SAMPLE(?im) AS ?img) WHERE { VALUES ?i { %s } ?i wdt:P18 ?im } GROUP BY ?i' % vals):
            q = b['i']['value'].rsplit('/', 1)[-1]; img['w' + q] = ficheiro(b['img']['value']); peso['w' + q] = w[q]
        print('  monumentos', min(i + 250, len(qs)), len(img), flush=True); time.sleep(1.5)
    for i in range(0, len(g), 150):
        vals = ' '.join('"%s"' % x for x in g[i:i + 150])
        for b in sparql('SELECT ?g (SAMPLE(?im) AS ?img) (MAX(?n) AS ?sl) WHERE { VALUES ?g { %s } ?i wdt:P1566 ?g; wdt:P18 ?im; wikibase:sitelinks ?n } GROUP BY ?g' % vals):
            k = 'g' + b['g']['value']; img[k] = ficheiro(b['img']['value']); peso[k] = int(b['sl']['value'])
        print('  cidades', min(i + 150, len(g)), len(img), flush=True); time.sleep(1.5)
    # autor, licença e tamanho na Commons
    info = {}
    nomes = sorted(set(img.values()))
    for i in range(0, len(nomes), 40):
        lote = nomes[i:i + 40]
        r = pedir('https://commons.wikimedia.org/w/api.php', data=urllib.parse.urlencode({
            'action': 'query', 'format': 'json', 'prop': 'imageinfo', 'iiprop': 'extmetadata|size|mime',
            'iiextmetadatafilter': 'LicenseShortName|Artist|Credit', 'titles': '|'.join('File:' + n for n in lote)}).encode())
        if r:
            norm = {x['to']: x['from'] for x in r.get('query', {}).get('normalized', [])}
            for p in r.get('query', {}).get('pages', {}).values():
                ii = (p.get('imageinfo') or [None])[0]
                if not ii: continue
                t = norm.get(p['title'], p['title'])[5:]
                em = ii.get('extmetadata', {})
                art = re.sub(r'<[^>]+>', '', html.unescape(em.get('Artist', {}).get('value', '') or '')).strip()
                art = re.sub(r'\s+', ' ', art)
                info[t] = (em.get('LicenseShortName', {}).get('value', ''), art, ii.get('width', 0), ii.get('height', 0), ii.get('mime', ''))
        if i % 400 == 0: print('  commons', i, len(info), flush=True)
        time.sleep(0.6)
    fica, fora = {}, defaultdict(int)
    for k, f in img.items():
        x = info.get(f) or info.get(f.replace(' ', '_'))
        if not x: fora['sem dados'] += 1; continue
        lic, art, wd, ht, mime = x
        if mime not in ('image/jpeg', 'image/png'): fora['formato'] += 1; continue
        if not LIC_OK.match(lic) or re.search(r'nc|nd', lic, re.I): fora['licença'] += 1; continue
        emp = ht > wd * 1.1  # foto em pé: vai para a moldura vertical
        if max(wd, ht) < 900 or min(wd, ht) < 600 or ht > wd * 2.2 or wd > ht * 2.6: fora['pequena ou demasiado estreita'] += 1; continue
        if not art or len(art) > 80: art = art[:77].rstrip() + '…' if art else 'Wikimedia Commons'
        fica[k] = [f, art, lic.replace('Public domain', 'PD'), peso.get(k, 0)] + ([1] if emp else [])
    ordem = sorted(fica, key=lambda k: -fica[k][3]); n = len(ordem)
    for pos, k in enumerate(ordem):
        fr = pos / max(1, n)
        fica[k][3] = 4 if fr < 0.03 else 3 if fr < 0.12 else 2 if fr < 0.32 else 1 if fr < 0.62 else 0
    json.dump({'v': 1, 'p': fica}, open(saida, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('postais: %d de %d com foto; fora: %s; %d KB' % (n, len(img), dict(fora), os.path.getsize(saida) // 1024))


if __name__ == '__main__':
    main()
