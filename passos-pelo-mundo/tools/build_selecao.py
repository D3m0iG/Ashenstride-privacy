#!/usr/bin/env python3
"""Selecao nacional de locais para a medalha de diamante e ficha basica de cada pais.

Le data/cidades.json, data/monumentos.json, data/etapas/grafo.json e (opcional) a base
mledoze/countries (ODbL). Escreve data/selecao.json e data/paises_info.json.

Regras da selecao (5 a 15 locais por pais, menos se o pais tiver menos pontos):
 - a capital entra sempre;
 - cerca de metade sao cidades (as maiores) e metade monumentos (os mais conhecidos);
 - so entram locais alcancaveis a pe: cidades ligadas a rede de etapas e monumentos a
   menos de 15 km de uma cidade ligada (2 km para vulcoes, parques e cascatas);
 - cidades escolhidas a mais de 25 km umas das outras (primeira passagem);
 - no maximo um estadio e dois monumentos a volta da mesma cidade, para espalhar pelo pais;
 - paises sem rede a pe: capital e locais a menos de 15 km de uma cidade do pais.
A selecao ja publicada nunca perde locais: so se acrescenta com --refazer.
"""
import json, math, os, sys
BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data')
NATURAL = {'vulcão', 'parque nacional', 'cascata'}
def hav(a, b):
    R = 6371000.0; p1, p2 = math.radians(a[1]), math.radians(b[1])
    x = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(b[0] - a[0]) / 2) ** 2
    return 2 * R * math.asin(math.sqrt(x))
def main():
    cities = json.load(open(os.path.join(BASE, 'cidades.json'), encoding='utf8'))
    mons = json.load(open(os.path.join(BASE, 'monumentos.json'), encoding='utf8'))
    g = json.load(open(os.path.join(BASE, 'etapas', 'grafo.json'), encoding='utf8'))
    linked = set()
    for e in g['edges']: linked.add(e[0]); linked.add(e[1])
    by_cc = {}
    for r in cities: by_cc.setdefault(r[3], {'c': [], 'm': []})['c'].append(r)
    for r in mons: by_cc.setdefault(r[3], {'c': [], 'm': []})['m'].append(r)
    out = {}
    for cc, d in sorted(by_cc.items()):
        if not cc: continue
        cs = sorted(d['c'], key=lambda r: (-(1 if len(r) > 7 and r[7] else 0), -r[6]))
        ms = sorted(d['m'], key=lambda r: -r[6])
        total = len(cs) + len(ms)
        size = total if total <= 5 else min(15, max(5, round(math.sqrt(total))))
        has_net = any(r[0] in linked for r in cs)
        anchors = [r for r in cs if (r[0] in linked) or not has_net]
        def near_anchor(m):
            lim = 2000 if m[7] in NATURAL else 15000
            best = None
            for a in anchors:
                if abs(a[5] - m[5]) > 0.3: continue
                dd = hav((a[4], a[5]), (m[4], m[5]))
                if dd <= lim and (best is None or dd < best[0]): best = (dd, a[0])
            return best
        n_city = max(1, math.ceil(size / 2)) if ms else size
        pick_c = []
        for r in cs:
            is_cap = len(r) > 7 and r[7]
            if not is_cap and has_net and r[0] not in linked: continue
            if any(hav((r[4], r[5]), (o[4], o[5])) < 25000 for o in pick_c): continue  # nao repetir a mesma area urbana
            pick_c.append(r)
            if len(pick_c) >= n_city: break
        pick_m, per_anchor, stadium = [], {}, 0
        for m in ms:
            if len(pick_c) + len(pick_m) >= size: break
            a = near_anchor(m)
            if not a: continue
            if m[7] == 'estádio':
                if stadium: continue
            if per_anchor.get(a[1], 0) >= 2: continue
            if m[7] == 'estádio': stadium += 1
            per_anchor[a[1]] = per_anchor.get(a[1], 0) + 1; pick_m.append(m)
        if len(pick_c) + len(pick_m) < size:  # completa com mais cidades ligadas
            have = set(r[0] for r in pick_c)
            for r in cs:
                if len(pick_c) + len(pick_m) >= size: break
                if r[0] in have or (has_net and r[0] not in linked): continue
                pick_c.append(r)
        out[cc] = ['g%s' % r[0] for r in pick_c] + ['w%s' % m[0] for m in pick_m]
    path = os.path.join(BASE, 'selecao.json')
    if os.path.exists(path) and '--refazer' not in sys.argv:
        old = json.load(open(path, encoding='utf8')).get('s', {})
        for cc, ids in old.items(): out[cc] = ids  # congelada: o que ja existe nao muda
    json.dump({'v': 1, 's': out}, open(path, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    print('selecao:', len(out), 'paises;', sum(len(v) for v in out.values()), 'locais')
    src = next((a for a in sys.argv[1:] if a.endswith('.json')), None)
    if src:
        info = {}
        for c in json.load(open(src, encoding='utf8')):
            cc = c.get('cca2')
            if not cc: continue
            info[cc] = [c.get('region') or '', (c.get('capital') or [''])[0], round(c.get('area') or 0),
                        sorted((c.get('languages') or {}).keys())[:4], sorted((c.get('currencies') or {}).keys())[:2]]
        json.dump({'v': 1, 'i': info}, open(os.path.join(BASE, 'paises_info.json'), 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
        print('info:', len(info), 'paises')
if __name__ == '__main__': main()
