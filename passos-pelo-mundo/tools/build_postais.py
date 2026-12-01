#!/usr/bin/env python3
"""Gera data/postais.json: os locais que dão postal, com a foto da Wikimedia Commons.

Candidatos: todos os locais das seleções nacionais, todas as capitais, as 5 maiores cidades de cada
país, os monumentos UNESCO e os 20 monumentos mais famosos de cada país.
Para cada um procura a imagem principal no Wikidata (P18) e, na Commons, o autor, a licença e o
tamanho. Ficam fotos com pelo menos 900 px no lado maior e 600 no menor, ou, se não houver melhor, 700 e 450
(as em pé levam a marca 1 no fim e usam a moldura vertical). Além da imagem principal (P18) tenta a vista
noturna (P3451), a aérea (P8592) e, nos monumentos, os ficheiros da categoria da Commons (P373) e licença CC0, domínio público, CC BY ou CC BY-SA (nunca NC nem ND).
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


JUNK = re.compile(r'\b(map|mapa|plan|plano|diagram|logo|coat of arms|flag|locator|location|seal|emblem|blason|panorama|stamp|postcard|sketch|drawing|poster|scheme|chart|cover|book|portrait)\b', re.I)
PROPS = 'wdt:P18 wdt:P3451 wdt:P8592'   # imagem principal, vista noturna, vista aérea (por esta ordem)
ORD = {'P18': 0, 'P3451': 1, 'P8592': 2}


def commons_info(nomes, info, rotulo=''):
    nomes = [n for n in sorted(set(nomes)) if n not in info]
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
        if i % 400 == 0: print('  commons %s' % rotulo, i, len(info), flush=True)
        time.sleep(0.6)


def aceita(x, nivel):
    """nivel 0: 900/600 px (como antes); nivel 1: 700/450 px (aceita fotos um pouco mais pequenas)."""
    if not x: return False
    lic, art, wd, ht, mime = x
    if mime not in ('image/jpeg', 'image/png'): return False
    if not LIC_OK.match(lic) or re.search(r'nc|nd', lic, re.I): return False
    lo, hi = (900, 600) if nivel == 0 else (700, 450)
    if max(wd, ht) < lo or min(wd, ht) < hi or ht > wd * 2.2 or wd > ht * 2.6: return False
    return True


def escolhe(files, info, estrito_primeiro=True):
    """Devolve (ficheiro, nivel) da primeira foto aceite: primeiro as de nível 0 (por ordem de prioridade), depois as de nível 1."""
    for nivel in (0, 1):
        for f in files:
            x = info.get(f) or info.get(f.replace(' ', '_'))
            if aceita(x, nivel): return f, nivel
    return None, None


def main():
    saida = sys.argv[1] if len(sys.argv) > 1 else os.path.join(DATA, 'postais.json')
    g, w = candidatos()
    print('candidatos: %d cidades, %d monumentos' % (len(g), len(w)), flush=True)
    cands, peso = defaultdict(list), {}   # chave -> [(prioridade, ficheiro)]
    qs = sorted(w)
    for i in range(0, len(qs), 200):
        vals = ' '.join('wd:' + q for q in qs[i:i + 200])
        for b in sparql('SELECT ?i ?pp ?im WHERE { VALUES ?i { %s } VALUES ?pp { %s } ?i ?pp ?im }' % (vals, PROPS)):
            q = b['i']['value'].rsplit('/', 1)[-1]; k = 'w' + q
            cands[k].append((ORD[b['pp']['value'].rsplit('/', 1)[-1]], ficheiro(b['im']['value']))); peso[k] = w[q]
        print('  monumentos', min(i + 200, len(qs)), len(cands), flush=True); time.sleep(1.5)
    for i in range(0, len(g), 120):
        vals = ' '.join('"%s"' % x for x in g[i:i + 120])
        for b in sparql('SELECT ?g ?pp ?im ?n WHERE { VALUES ?g { %s } VALUES ?pp { %s } ?i wdt:P1566 ?g; ?pp ?im; wikibase:sitelinks ?n }' % (vals, PROPS)):
            k = 'g' + b['g']['value']
            cands[k].append((ORD[b['pp']['value'].rsplit('/', 1)[-1]], ficheiro(b['im']['value']))); peso[k] = max(peso.get(k, 0), int(b['n']['value']))
        print('  cidades', min(i + 120, len(g)), len(cands), flush=True); time.sleep(1.5)
    for k in cands:  # prioridade da propriedade; sem repetidos
        vistos, lst = set(), []
        for pr, f in sorted(cands[k], key=lambda x: x[0]):
            if f not in vistos: vistos.add(f); lst.append(f)
        cands[k] = lst
    info = {}
    commons_info([f for lst in cands.values() for f in lst], info, 'fotos')
    escolha, fonte = {}, defaultdict(int)
    for k, lst in cands.items():
        f, nv = escolhe(lst, info)
        if f:
            escolha[k] = f; fonte['nivel %d' % nv] += 1
    print('1ª passagem:', dict(fonte), 'de', len(cands), flush=True)
    # Monumentos ainda sem foto: ficheiros da categoria da Commons (P373)
    falta = [q for q in qs if 'w' + q not in escolha]
    print('monumentos sem foto aceite:', len(falta), flush=True)
    cat = {}
    for i in range(0, len(falta), 200):
        vals = ' '.join('wd:' + q for q in falta[i:i + 200])
        for b in sparql('SELECT ?i (SAMPLE(?c) AS ?cat) WHERE { VALUES ?i { %s } ?i wdt:P373 ?c } GROUP BY ?i' % vals):
            cat[b['i']['value'].rsplit('/', 1)[-1]] = b['cat']['value']
        time.sleep(1.5)
    print('  com categoria na Commons:', len(cat), flush=True)
    membros = {}
    for n, (q, c) in enumerate(sorted(cat.items())):
        r = pedir('https://commons.wikimedia.org/w/api.php', data=urllib.parse.urlencode({
            'action': 'query', 'format': 'json', 'list': 'categorymembers', 'cmtitle': 'Category:' + c, 'cmtype': 'file', 'cmlimit': '40'}).encode())
        if r:
            nm = [m['title'][5:] for m in r.get('query', {}).get('categorymembers', []) if not JUNK.search(m['title'])]
            if nm: membros[q] = nm
        if n % 200 == 0: print('  categorias', n, len(membros), flush=True)
        time.sleep(0.5)
    commons_info([f for lst in membros.values() for f in lst], info, 'categorias')
    rec = 0
    for q, lst in membros.items():
        best = None
        for nivel in (0, 1):
            ok = [f for f in lst if aceita(info.get(f) or info.get(f.replace(' ', '_')), nivel)]
            if ok:
                # a maior; entre tamanhos parecidos a primeira da lista
                best = max(ok, key=lambda f: min((info.get(f) or info.get(f.replace(' ', '_')))[2:4])); break
        if best: escolha['w' + q] = best; rec += 1; peso.setdefault('w' + q, w[q])
    print('recuperados pela categoria:', rec, flush=True)
    fica, fora = {}, defaultdict(int)
    for k in sorted(set(peso)):
        f = escolha.get(k)
        if not f: fora['sem foto aceite'] += 1; continue
        x = info.get(f) or info.get(f.replace(' ', '_'))
        lic, art, wd, ht, mime = x
        emp = ht > wd * 1.1  # foto em pé: vai para a moldura vertical
        if not art or len(art) > 80: art = art[:77].rstrip() + '…' if art else 'Wikimedia Commons'
        fica[k] = [f, art, lic.replace('Public domain', 'PD'), peso.get(k, 0)] + ([1] if emp else [])
    ordem = sorted(fica, key=lambda k: -fica[k][3]); n = len(ordem)
    for pos, k in enumerate(ordem):
        fr = pos / max(1, n)
        fica[k][3] = 4 if fr < 0.03 else 3 if fr < 0.12 else 2 if fr < 0.32 else 1 if fr < 0.62 else 0
    json.dump({'v': 1, 'p': fica}, open(saida, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('postais: %d de %d candidatos; fora: %s; %d KB' % (n, len(w) + len(g), dict(fora), os.path.getsize(saida) // 1024))


if __name__ == '__main__':
    main()
