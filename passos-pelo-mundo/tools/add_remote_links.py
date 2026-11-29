#!/usr/bin/env python3
"""Acrescenta a data/travessias.json as ligações de barco para territórios remotos sem aeroporto nem porto
regular (abastecimento e expedição reais): Papeete→Adamstown (Pitcairn), Saint-Denis (Reunião)→Port-aux-Français
(Kerguelen) e Port Stanley→Grytviken (Geórgia do Sul). Não mexe nas outras ligações."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, '..', 'data')
cities = json.load(open(os.path.join(DATA, 'cidades.json'), encoding='utf-8'))
PAIRS = [('Papeete', 'PF', 'Adamstown', 'PN'), ('Saint-Denis', 'RE', 'Port-aux-Français', 'TF'), ('Port Stanley', 'FK', 'Grytviken', 'GS')]
def find(name, cc):
    n = name.lower(); best = None
    for c in cities:
        if c[3] == cc and (c[2].lower() == n or c[1].lower() == n) and (not best or c[6] > best[6]): best = c
    return best
tp = os.path.join(DATA, 'travessias.json')
cur = json.load(open(tp, encoding='utf-8'))
have = {(l[0], l[2]) for l in cur['links']}
added = 0
for a, ca, b, cb in PAIRS:
    A, B = find(a, ca), find(b, cb)
    if not A or not B: print('não encontrado:', a, b); continue
    if (A[1], B[1]) in have or (B[1], A[1]) in have: continue
    cur['links'].append([A[1], [A[4], A[5]], B[1], [B[4], B[5]]]); have.add((A[1], B[1])); added += 1
json.dump(cur, open(tp, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print('acrescentadas:', added, 'total:', len(cur['links']))
