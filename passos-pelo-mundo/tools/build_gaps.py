#!/usr/bin/env python3
"""Acrescenta a data/travessias.json as ligações que faltam no grafo de etapas:
 - curadas: mar (4 elementos) e ligações virtuais 'g' (deserto/zonas sem estradas, 5.º elemento);
 - automáticas: cada componente solto liga-se ao ponto mais próximo de outro componente
   ('r' = reta a pé até 40 km, 'g' = ligação virtual acima disso, até MAX_AUTO_KM).
Idempotente: remove primeiro as ligações 'g' e 'r' geradas antes."""
import json, math, os, collections
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, '..', 'data')
cities = json.load(open(os.path.join(DATA, 'cidades.json'), encoding='utf-8'))
g = json.load(open(os.path.join(DATA, 'etapas', 'grafo.json')))
nodes = g['nodes']; edges = g['edges']
byg = {c[0]: c for c in cities}
tp = os.path.join(DATA, 'travessias.json')
cur = json.load(open(tp, encoding='utf-8'))
def _dedupe(ls):
    seen = set(); out = []
    for l in ls:
        k = frozenset((l[0], l[2]))
        if k in seen: continue
        seen.add(k); out.append(l)
    return out
BASE_N = 91  # as 91 travessias originais (build_ferries.py); tudo o resto é gerado aqui, por isso recomeça sempre destas
cur['links'] = _dedupe(cur['links'][:BASE_N])
MAX_AUTO_KM = 1500
SEA = [('Jeddah','SA','Port Sudan','SD'), ('Kingston','JM','Cartagena','CO'),('Lisbon','PT','New York City','US'), ('Honolulu','US','Los Angeles','US'), ('Honolulu','US','Papeete','PF'), ('Key West','US','Havana','CU'), ('Miami','US','Nassau','BS'),
 ('San Juan','PR','Santo Domingo','DO'), ('Santiago de Cuba','CU','Port-au-Prince','HT'), ('Port-au-Prince','HT','Kingston','JM'), ('Cancún','MX','Havana','CU'), ('Juneau','US','Vancouver','CA'),
 ('Nuuk','GL',"St. John's",'CA'),('Mahajanga','MG','Pemba','MZ'), ('Toamasina','MG','Port Louis','MU'), ('Moroni','KM','Mahajanga','MG'),
 ('Moroni','KM','Moutsamoudou','KM'), ('Moroni','KM','Fomboni','KM'), ('Victoria','SC','Mombasa','KE'),
 ('Dar es Salaam','TZ','Zanzibar','TZ'), ('Zanzibar','TZ','Chake Chake','TZ'), ('Kilindoni','TZ','Dar es Salaam','TZ'),
 ('Nansio','TZ','Mwanza','TZ'), ('Kirando','TZ','Kigoma','TZ'), ('Lamu','KE','Mombasa','KE'),
 ('Praia','CV','Dakar','SN'), ('Praia','CV','Mindelo','CV'), ('Mindelo','CV','Espargos','CV'),
 ('Santa Cruz de Tenerife','ES','Las Palmas de Gran Canaria','ES'), ('Las Palmas de Gran Canaria','ES','Puerto del Carmen','ES'),
 ('Malabo','GQ','Douala','CM'), ('Male','MV','Colombo','LK'), ('Praia','CV','Natal','BR'), ('Reykjavík','IS','Nuuk','GL'), ('Buenos Aires','AR','Montevideo','UY'), ('Makassar','ID','Surabaya','ID'), ('Balikpapan','ID','Makassar','ID'), ('Ambon','ID','Makassar','ID'), ('Jayapura','ID','Ambon','ID'), ('Ternate','ID','Manado','ID'), ('Sydney','AU','Auckland','NZ'), ('Auckland','NZ','Apia','WS'), ("Nuku'alofa",'TO','Auckland','NZ'), ('Papeete','PF','Auckland','NZ'), ('Melbourne','AU','Hobart','AU'), ('Darwin','AU','Dili','TL'), ('Port Moresby','PG','Cairns','AU'), ('Busan','KR','Fukuoka','JP'), ('Jeju City','KR','Busan','KR'), ('Manila','PH','Cebu City','PH'), ('Cebu City','PH','Davao','PH'), ('Manila','PH','Iloilo','PH'), ('Cebu City','PH','Cagayan de Oro','PH'), ('Manila','PH','Puerto Princesa','PH'), ('Manila','PH','Davao','PH'), ('Port-Gentil','GA','Libreville','GA')]
GAP = [('Cairo','EG','Wadi Halfa','SD'), ('Wadi Halfa','SD','Khartoum','SD'), ('Ghardaïa','DZ','Tamanghasset','DZ'),
 ('Tamanghasset','DZ','Agadez','NE'), ('Dakhla','MA','Nouadhibou','MR'), ('Nouadhibou','MR','Nouakchott','MR'),
 ('Alexandria','EG','Tobruk','LY'), ('Benghazi','LY','Sirte','LY'), ('Al Jawf','LY','Benghazi','LY'),
 ('Brazzaville','CG','Mindouli','CG'), ('Kinshasa','CD','Mbandaka','CD'), ('Mbandaka','CD','Lisala','CD'), ('Lisala','CD','Kisangani','CD'),
 ('Kinshasa','CD','Nioki','CD'), ('Lubumbashi','CD','Manono','CD'),
 # Médio Oriente
 ('Riyadh','SA','Abu Dhabi','AE'), ('Riyadh','SA','Doha','QA'), ('Abu Dhabi','AE','Muscat','OM'), ('Riyadh','SA','Kuwait City','KW'), ('Sana','YE','Jizan','SA'),
 # Austrália e Sibéria (grandes vazios)
 ('Melbourne','AU','Adelaide','AU'), ('Kalgoorlie','AU','Adelaide','AU'), ('Adelaide','AU','Alice Springs','AU'), ('Alice Springs','AU','Darwin','AU'), ('Ulan-Ude','RU','Chita','RU'), ('Chita','RU','Khabarovsk','RU'), ('Yakutsk','RU','Chita','RU'), ('Tyumen','RU','Omsk','RU'),
 # Ásia Central (só onde a rota actual dá uma volta enorme)
 # América do Norte (vazios das Planícies e do Norte do Canadá)
 ('North Platte','US','Cheyenne','US'), ('Mitchell','US','Rapid City','US'), ('Grand Forks','US','Winnipeg','CA'), ('Duluth','US','Thunder Bay','CA'), ('Thunder Bay','CA','Winnipeg','CA'),
 ('Plattsburgh','US','Montréal','CA'), ('Fredericton','CA','Bangor','US'), ('Fairbanks','US','Whitehorse','CA'), ('Prince George','CA','Edmonton','CA'), ('Tocumen','PA','Turbo','CO'), ('Manaus','BR','Boa Vista','BR'), ('Manaus','BR','Porto Velho','BR'), ('Boa Vista','BR','Ciudad Bolívar','VE'), ('Whitehorse','CA','Fort St. John','CA'),
 # China (vazios do deserto e do planalto)
 ('Jiuquan','CN','Dunhuang','CN'), ('Dunhuang','CN','Hami','CN'), ('Hami','CN','Turpan','CN'), ('Turpan','CN','Ürümqi','CN'), ('Xining','CN','Lhasa','CN'), ('Kangding','CN','Nyingchi','CN'), ('Nyingchi','CN','Lhasa','CN'),
 ('Hohhot','CN','Erenhot','CN'), ('Erenhot','CN','Ulan Bator','MN'), ('Lhasa','CN','Kathmandu','NP'), ('Ulan-Ude','RU','Ulan Bator','MN'),
 ('Chelyabinsk','RU','Kostanay','KZ'),
 ('Almaty','KZ','Balqash','KZ'), ('Balqash','KZ','Karagandy','KZ'), ('Astana','KZ','Kostanay','KZ'), ('Atyrau','KZ','Aktau','KZ'), ('Zhezqazghan','KZ','Karagandy','KZ')]
# pontes e túneis que o Valhalla a pé não usa: reta a pé
WALK = [('Eminönü','TR','Üsküdar','TR'),
 # fronteiras EUA-Canadá-México (pontes e passagens)
 ('Detroit','US','Windsor','CA'), ('Bellingham','US','Abbotsford','CA'), ('Burlington','US','Montréal','CA'), ('Port Huron','US','Sarnia','CA'), ('San Diego','US','Tijuana','MX'), ('El Paso','US','Ciudad Juárez','MX'), ('Laredo','US','Nuevo Laredo','MX'),
 ('McAllen','US','Reynosa','MX'), ('Eagle Pass','US','Piedras Negras','MX'), ('Del Rio','US','Ciudad Acuña','MX'), ('Nogales','US','Nogales','MX'), ('Calexico','US','Mexicali','MX')]
try: FAIL = json.load(open(os.path.join(DATA, 'etapas', 'falhadas.json')))
except Exception: FAIL = {}
def eh_barco(ga, gb): return FAIL.get('%d-%d' % (min(ga, gb), max(ga, gb))) == 'barco'  # o Valhalla só acha caminho de barco
ing = {n[0] for n in nodes}
def find(name, cc):
    n = name.lower(); best = None
    for c in cities:
        if c[3] != cc or c[0] not in ing: continue
        if c[2].lower() == n or c[1].lower() == n:
            if not best or c[6] > best[6]: best = c
    if not best:
        for c in cities:
            if c[3] == cc and c[0] in ing and (n in c[2].lower() or n in c[1].lower()):
                if not best or c[6] > best[6]: best = c
    return best
def hav(lo1, la1, lo2, la2):
    R = 6371000; p1 = math.radians(la1); p2 = math.radians(la2)
    dl = math.radians(lo2 - lo1); dp = p2 - p1
    h = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(h))
idx = {n[0]: i for i, n in enumerate(nodes)}
par = list(range(len(nodes)))
def f(x):
    while par[x] != x: par[x] = par[par[x]]; x = par[x]
    return x
SZ = [1] * len(nodes)
def un(a, b):
    ra, rb = f(a), f(b)
    if ra != rb: par[ra] = rb; SZ[rb] += SZ[ra]
for a, b, m in edges: un(idx[a], idx[b])
grid = collections.defaultdict(list)
for i, n in enumerate(nodes): grid[(int(math.floor(n[1])), int(math.floor(n[2])))].append(i)
def snap(lo, la):
    best = None; bd = 25000
    for i in grid.get((int(math.floor(lo)), int(math.floor(la))), []) + [j for k in [(-1,0),(1,0),(0,-1),(0,1),(-1,-1),(1,1),(-1,1),(1,-1)] for j in grid.get((int(math.floor(lo))+k[0], int(math.floor(la))+k[1]), [])]:
        d = hav(lo, la, nodes[i][1], nodes[i][2])
        if d < bd: bd = d; best = i
    return best
for t in cur['links']:
    a = snap(*t[1]); b = snap(*t[3])
    if a is not None and b is not None: un(a, b)
added = collections.Counter(); miss = []
def add(A, B, kind):
    link = [A[2], [A[4], A[5]], B[2], [B[4], B[5]]]
    if kind: link.append(kind)
    cur['links'].append(link); un(idx[A[0]], idx[B[0]]); added[kind or 'mar'] += 1
for lst, kind in ((SEA, None), (WALK, 'r'), (GAP, 'g')):
    for a, ca, b, cb in lst:
        A, B = find(a, ca), find(b, cb)
        if not A or not B: miss.append((a, ca, b, cb, bool(A), bool(B))); continue
        add(A, B, kind)
# países ainda sem etapas (o grupo ainda não correu): não os ligar às cegas
deg = collections.Counter()
for a_, b_, m_ in edges: deg[a_] += 1; deg[b_] += 1
tot_cc = collections.Counter(byg[n[0]][3] for n in nodes); com_cc = collections.Counter(byg[n[0]][3] for n in nodes if deg[n[0]])
# países cujo grupo ainda está a correr ou por refazer: ficam de fora até estarem completos (variável GAPS_IGNORAR a substituir)
IGNORAR = set(os.environ.get('GAPS_IGNORAR', '').split())
COBERTOS = {cc for cc in tot_cc if cc not in IGNORAR and (com_cc[cc] >= 0.3 * tot_cc[cc] or tot_cc[cc] <= 3)}
def comps():
    d = collections.defaultdict(list)
    for i in range(len(nodes)): d[f(i)].append(i)
    return sorted(d.values(), key=len)
def nearest_outside(c):
    inside = set(f(i) for i in c); root = f(c[0]); best = (1e18, None, None)
    for i in c:
        if byg[nodes[i][0]][3] not in COBERTOS: continue
        lo, la = nodes[i][1], nodes[i][2]; cx, cy = int(math.floor(lo)), int(math.floor(la))
        for r in range(0, 16):
            found = False
            for x in range(cx - r, cx + r + 1):
                for y in range(cy - r, cy + r + 1):
                    if max(abs(x - cx), abs(y - cy)) != r: continue
                    for j in grid.get((x, y), []):
                        if f(j) == root or byg[nodes[j][0]][3] not in COBERTOS: continue
                        d = hav(lo, la, nodes[j][1], nodes[j][2])
                        if d < 200: continue  # cidades sobrepostas: o jogo escolheria uma ao acaso e a ligação perdia-se
                        if d < best[0]: best = (d, i, j)
            if best[1] is not None and best[0] < r * 90000: break
    return best
DESISTIU = set()
while True:
    cs = comps()
    if len(cs) <= 1: break
    done = False
    for c in cs[:-1]:
        if not any(byg[nodes[k][0]][3] in COBERTOS for k in c): continue  # componente só de países por fazer
        if SZ[f(c[0])] != len(c): continue  # já mudou nesta ronda
        if (c[0], len(c)) in DESISTIU: continue
        import time as _t; _t0 = _t.time()
        d, i, j = nearest_outside(c)
        if os.environ.get('DEBUG_GAPS'): print('comp', len(c), byg[nodes[c[0]][0]][3], round(_t.time() - _t0, 2), 's', round(d / 1000) if i is not None else None, flush=True)
        if i is None or d > MAX_AUTO_KM * 1000: DESISTIU.add((c[0], len(c))); continue
        A, B = byg[nodes[i][0]], byg[nodes[j][0]]
        add(A, B, None if eh_barco(A[0], B[0]) else ('r' if d <= 40000 else 'g')); done = True
    if not done: break
# reparação: pares que o servidor de demonstração recusou ('erro') e cuja rota actual é um desvio enorme ou não existe -> reta a pé (g)
import heapq
REPARAR = set(os.environ.get('GAPS_REPARAR', 'CN HK MO').split())
if REPARAR:
    adj = collections.defaultdict(list)
    for a_, b_, m_ in edges:
        i, j = idx[a_], idx[b_]; adj[i].append((j, m_)); adj[j].append((i, m_))
    for t in cur['links']:
        a = snap(*t[1]); b = snap(*t[3])
        if a is None or b is None or a == b: continue
        dd = hav(nodes[a][1], nodes[a][2], nodes[b][1], nodes[b][2])
        w = dd * 1.2 if (len(t) > 4 and t[4] in ('r', 'g')) else max(20000, 0.5 * dd)
        adj[a].append((b, w)); adj[b].append((a, w))
    cand = []
    for k, v in FAIL.items():
        if v != 'erro': continue
        ga, gb = map(int, k.split('-'))
        if ga not in idx or gb not in idx: continue
        if byg[ga][3] not in REPARAR or byg[gb][3] not in REPARAR: continue
        i, j = idx[ga], idx[gb]; cand.append((hav(nodes[i][1], nodes[i][2], nodes[j][1], nodes[j][2]), i, j))
    cand.sort(); rep = 0
    for d, i, j in cand:
        lim = 2.2 * d + 30000; dist = {i: 0}; pq = [(0, i)]; found = False
        while pq:
            du, u = heapq.heappop(pq)
            if u == j: found = True; break
            if du > dist.get(u, 1e18): continue
            for v_, w_ in adj[u]:
                nd = du + w_
                if nd <= lim and nd < dist.get(v_, 1e18): dist[v_] = nd; heapq.heappush(pq, (nd, v_))
        if not found:
            add(byg[nodes[i][0]], byg[nodes[j][0]], 'g'); adj[i].append((j, d * 1.2)); adj[j].append((i, d * 1.2)); rep += 1
    print('reparação: candidatos', len(cand), 'links g adicionados', rep)
# travessias de água que o ligador automático marcou como terra: passam a mar (grátis)
WATER = [{'Aktau','Xaçmaz'}, {'Khasab','Qeshm'}, {'Maşīrah','Badīyah'}, {'Isle of Lewis','Inverness'}, {'Mannar','Rameswaram'}, {'Diglipur','Teknāf'}, {'Male','Kollancode'}, {'Sandwīp','Hāthazāri'}, {'Mapun','Sandakan'}, {'Lundu','Pengerang'}, {'Ishigaki','Hirara'}, {'Ryōtsu-minato','Maki'}, {'Iki','Karatsu'}, {'Kamigotō','Saikai'}, {'Ishigaki','Yilan'}, {'Jeju City','Haenam'}, {'Itoman','Hirara'}, {'Sanchez-Mira','Hengchun'}]
for l in cur['links']:
    if len(l) > 4 and {l[0], l[2]} in WATER: del l[4]
cur['links'] = _dedupe(cur['links'])
cur['nota'] = 'Travessias marítimas e ligações virtuais instantâneas (5.º elemento: g ou r = reta a pé que gasta passos, g = zona sem estradas); sem 5.º elemento = mar, instantânea.'
json.dump(cur, open(tp, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
cs = comps()
print('acrescentadas:', dict(added), 'total:', len(cur['links']), 'em falta:', miss)
print('países por fazer (ignorados):', sorted(set(tot_cc) - COBERTOS)); print('componentes:', [len(c) for c in cs[::-1][:10]], 'total', len(cs))
