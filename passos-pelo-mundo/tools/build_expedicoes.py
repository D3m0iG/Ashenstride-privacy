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

def X(id, pt, en, cadeia, parte, cc, tit, souv, pref, kmr, pts):
    return {'id': id, 'pt': pt, 'en': en, 'cadeia': cadeia, 'parte': parte, 'cc': cc, 'titulo': tit, 'souv': souv, 'pref': pref, 'kmr': kmr, 'pts': pts}


# nível pelo tamanho: 1 fácil (< 60 km), 2 média (até 120 km), 3 difícil (mais); recompensas por nível
RECOMP = {1: (1500, 500), 2: (4000, 1500), 3: (8000, 3000)}

EXPS = [
    X('santiago-pt', 'Caminho Português: de Tui a Santiago', 'Portuguese Way: Tui to Santiago', 'santiago', 1, ['ES'], ['Peregrino de Santiago', 'Pilgrim of Santiago'],
      ['concha', 'Concha de vieira do peregrino', "Pilgrim's scallop shell"], ['catedral', 'cathedral'], (95, 125),
      [('Tui', -8.6446, 42.0463), ('O Porriño', -8.6197, 42.1613), ('Redondela', -8.6104, 42.2842), ('Pontevedra', -8.6446, 42.4310),
       ('Caldas de Reis', -8.6370, 42.6033), ('Padrón', -8.6592, 42.7370), ('Santiago de Compostela', -8.5449, 42.8806)]),
    X('fatima', 'Caminho de Fátima: de Lisboa ao Santuário', 'Fátima Way: Lisbon to the Sanctuary', 'fatima', 1, ['PT'], ['Peregrino de Fátima', 'Pilgrim of Fátima'],
      ['vela', 'Vela de peregrino', "Pilgrim's candle"], ['santuário', 'sanctuary', 'basílica', 'basilica'], (120, 150),
      [('Lisboa', -9.1330, 38.7101), ('Alverca do Ribatejo', -9.0393, 38.8939), ('Vila Franca de Xira', -8.9899, 38.9553), ('Azambuja', -8.8689, 39.0678),
       ('Santarém', -8.6866, 39.2369), ('Alcanena', -8.6667, 39.4608), ('Fátima', -8.6733, 39.6313)]),
    X('frances-1', 'Caminho Francês 1: de St-Jean a Pamplona', 'French Way 1: St-Jean to Pamplona', 'frances', 1, ['FR', 'ES'], ['Peregrino dos Pirenéus', 'Pilgrim of the Pyrenees'],
      ['cabaca', 'Cabaça do peregrino', "Pilgrim's gourd"], ['catedral', 'cathedral', 'plaza del castillo'], (55, 85),
      [('Saint-Jean-Pied-de-Port', -1.2370, 43.1633), ('Roncesvalles', -1.3195, 43.0092), ('Zubiri', -1.5036, 42.9306), ('Larrasoaña', -1.5330, 42.9010), ('Pamplona', -1.6432, 42.8125)]),
    X('frances-2', 'Caminho Francês 2: de Pamplona a Logroño', 'French Way 2: Pamplona to Logroño', 'frances', 2, ['ES'], ['Peregrino de Navarra', 'Pilgrim of Navarre'],
      ['credencial', 'Credencial do peregrino', "Pilgrim's passport"], ['logroño', 'redonda', 'catedral', 'cathedral'], (75, 110),
      [('Pamplona', -1.6432, 42.8125), ('Puente la Reina', -1.8147, 42.6715), ('Estella', -1.9764, 42.6717), ('Los Arcos', -2.1900, 42.5700), ('Logroño', -2.4450, 42.4650)]),
    X('edimburgo-stirling', 'De Edimburgo a Stirling', 'Edinburgh to Stirling', 'escocia', 1, ['GB'], ['Caminhante da Escócia', 'Scottish Walker'],
      ['cardo', 'Cardo escocês', 'Scottish thistle'], ['stirling castle', 'castelo de stirling', 'wallace'], (50, 100),
      [('Edimburgo', -3.1883, 55.9533), ('Linlithgow', -3.6020, 55.9770), ('Falkirk', -3.7830, 55.9990), ('Stirling', -3.9369, 56.1165)]),
    X('nakasendo', 'Nakasendo: de Magome a Narai', 'Nakasendo: Magome to Narai', 'nakasendo', 1, ['JP'], ['Viajante do Nakasendo', 'Nakasendo Traveller'],
      ['chochin', 'Lanterna chochin', 'Chochin lantern'], ['narai', 'juku'], (50, 100),
      [('Magome', 137.5646, 35.5256), ('Tsumago', 137.5906, 35.5740), ('Nojiri', 137.6420, 35.7590), ('Kiso-Fukushima', 137.6940, 35.8430), ('Narai', 137.8160, 35.9990)]),
    X('kumano', 'Kumano Kodo: de Takijiri a Nachi', 'Kumano Kodo: Takijiri to Nachi', 'kumano', 1, ['JP'], ['Peregrino de Kumano', 'Kumano Pilgrim'],
      ['yatagarasu', 'Corvo de três patas', 'Three-legged crow'], ['nachi', 'taisha', 'waterfall'], (60, 130),
      [('Takijiri-oji', 135.4545, 33.7745), ('Chikatsuyu', 135.5600, 33.7690), ('Hongu Taisha', 135.7740, 33.8400), ('Hayatama Taisha', 135.9860, 33.7270), ('Nachi Taisha', 135.8920, 33.6690)]),
    X('cabo-boa-esperanca', 'Cidade do Cabo ao Cabo da Boa Esperança', 'Cape Town to the Cape of Good Hope', 'cabo', 1, ['ZA'], ['Explorador do Cabo', 'Cape Explorer'],
      ['pinguim', 'Pinguim-africano', 'African penguin'], ['cabo', 'cape point', 'cape of good hope'], (55, 120),
      [('Cidade do Cabo', 18.4241, -33.9249), ('Camps Bay', 18.3770, -33.9500), ('Hout Bay', 18.3500, -34.0370), ('Noordhoek', 18.3790, -34.1050), ('Simon\'s Town', 18.4330, -34.1900), ('Cape Point', 18.4960, -34.3570)]),
    X('marraquexe-imlil', 'De Marraquexe a Imlil, aos pés do Atlas', 'Marrakech to Imlil, at the foot of the Atlas', 'atlas', 1, ['MA'], ['Caminhante do Atlas', 'Atlas Walker'],
      ['cha', 'Bule de chá de menta', 'Mint tea pot'], ['imlil', 'toubkal'], (45, 100),
      [('Marraquexe', -7.9811, 31.6295), ('Tahanaout', -7.9560, 31.3590), ('Asni', -7.9990, 31.2480), ('Imlil', -7.9190, 31.1380)]),
    X('sf-santa-cruz', 'Costa da Califórnia: de Pacifica a Santa Cruz', 'California coast: Pacifica to Santa Cruz', 'california', 1, ['US'], ['Viajante da Costa Oeste', 'West Coast Traveller'],
      ['cablecar', 'Cable car de São Francisco', 'San Francisco cable car'], ['santa cruz', 'boardwalk', 'wharf'], (85, 150),
      [('Pacifica', -122.4869, 37.6138), ('Half Moon Bay', -122.4286, 37.4636), ('Pescadero', -122.3830, 37.2550), ('Santa Cruz', -122.0308, 36.9741)]),
    X('niagara-toronto', 'Waterfront Trail: de Niagara-on-the-Lake a Toronto', 'Waterfront Trail: Niagara-on-the-Lake to Toronto', 'ontario', 1, ['CA'], ['Viajante dos Grandes Lagos', 'Great Lakes Traveller'],
      ['acer', 'Garrafa de xarope de ácer', 'Maple syrup bottle'], ['cn tower', 'torre cn'], (100, 150),
      [('Niagara-on-the-Lake', -79.0711, 43.2550), ('St. Catharines', -79.2469, 43.1594), ('Grimsby', -79.5650, 43.2000), ('Hamilton', -79.8711, 43.2557), ('Burlington', -79.7990, 43.3255),
       ('Oakville', -79.6877, 43.4675), ('Torre CN, Toronto', -79.3871, 43.6426)]),
    X('machu-picchu', 'Cusco a Machu Picchu', 'Cusco to Machu Picchu', 'andes', 1, ['PE'], ['Viajante Inca', 'Inca Traveller'],
      ['chakana', 'Chakana de pedra', 'Stone chakana'], ['machu'], (90, 150),
      [('Cusco', -71.9675, -13.5320), ('Chinchero', -72.0480, -13.3920), ('Urubamba', -72.1170, -13.3050), ('Ollantaytambo', -72.2630, -13.2580), ('Aguas Calientes', -72.5250, -13.1550, True), ('Machu Picchu', -72.5450, -13.1631, True)]),
    X('great-ocean-walk', 'Great Ocean Walk: de Apollo Bay a Port Campbell', 'Great Ocean Walk: Apollo Bay to Port Campbell', 'oceano', 1, ['AU'], ['Caminhante do Grande Oceano', 'Great Ocean Walker'],
      ['farol', 'Farol do Cabo Otway', 'Cape Otway lighthouse'], ['apóstolos', 'apostles', 'port campbell'], (70, 120),
      [('Apollo Bay', 143.6700, -38.7570), ('Cape Otway', 143.5120, -38.8560), ('Princetown', 143.1680, -38.6870), ('Doze Apóstolos', 143.1040, -38.6640), ('Port Campbell', 142.9940, -38.6190)]),
    X('sydney-katoomba', 'De Sydney a Katoomba, nas Blue Mountains', 'Sydney to Katoomba, in the Blue Mountains', 'bluemountains', 1, ['AU'], ['Explorador das Blue Mountains', 'Blue Mountains Explorer'],
      ['bumerangue', 'Bumerangue pintado', 'Painted boomerang'], ['three sisters', 'katoomba', 'blue mountains'], (80, 130),
      [('Sydney', 151.2093, -33.8688), ('Parramatta', 151.0011, -33.8150), ('Penrith', 150.6940, -33.7510), ('Springwood', 150.5640, -33.6980), ('Katoomba', 150.3119, -33.7125)]),
]
from exp_lote2 import LOTE2  # noqa: E402
EXPS += [X(*t) for t in LOTE2]

# tipos (instância de) que servem de ponto de interesse; localidades que servem de postal de etapa
WL_POI = {'Q16970', 'Q1370598', 'Q317557', 'Q108325', 'Q2977', 'Q163687', 'Q44613', 'Q160742', 'Q23413', 'Q57831', 'Q12518', 'Q12280', 'Q537127',
          'Q33506', 'Q16560', 'Q22698', 'Q34038', 'Q39715', 'Q483453', 'Q4989906', 'Q5003624', 'Q697295', 'Q839954', 'Q570116', 'Q2065736',
          'Q1763828', 'Q3947', 'Q1021290', 'Q41176'}
WL_TOWN = {'Q515', 'Q3957', 'Q486972', 'Q2074737', 'Q13217644', 'Q15284', 'Q1549591'}


# postais finais escolhidos à mão (revistos na Commons: licença livre e autor): id -> (ficheiro, nome PT, nome EN)
# fotos que não servem de postal (mapas, esquemas, etc.), revistas à mão
FOTO_MA = {'Corse-photosat.jpg', 'NyamishabaGenocideMemorial02.jpg', 'BP Castlesteads (Camboglanna).png', 'Statue of Ganesha at Victoria\'s Way.jpg', 'Vue arrière du mémorial de Kibuyé.png', 'Exterior of Genocide Memorial Church with Never Again Display in Foreground - Karongi-Kibuye - Western Rwanda.jpg'}
FIM_MANUAL = {
    'edimburgo-stirling': ('Stirling Castle 2017.jpg', 'Castelo de Stirling', 'Stirling Castle'),
    'frances-1': ('Pamplona 2022 - west facade front.jpg', 'Catedral de Pamplona', 'Pamplona Cathedral'),
    'frances-2': ('Logroño - Calle del Laurel 04.jpg', 'Calle del Laurel, Logroño', 'Calle del Laurel, Logroño'),
    'niagara-toronto': ('Sunset Toronto Skyline Panorama Crop from Snake Island.jpg', 'Horizonte de Toronto e Torre CN', 'Toronto skyline and CN Tower'),
    'sf-santa-cruz': ('Santa Cruz Beach Boardwalk 2018.jpg', 'Santa Cruz Beach Boardwalk', 'Santa Cruz Beach Boardwalk'),
    'congo-nile': ('Kibuye Rwanda good view.jpg', 'Vista de Kibuye e do Lago Kivu', 'Kibuye and Lake Kivu'),
    'kilimanjaro': ('Kibo Mawenzi.jpg', 'Kibo e Mawenzi, os picos do Kilimanjaro', 'Kibo and Mawenzi, the peaks of Kilimanjaro'),
    'chilkoot': ('Chilkoot Trail Church in Bennett.jpg', 'Igreja do Chilkoot Trail em Bennett', 'Chilkoot Trail church in Bennett'),
    'torres-paine': ('View of Grey Glacier in Torres del Paine National Park, Chilean Patagonia.jpg', 'Glaciar Grey', 'Grey Glacier'),
    'overland': ('Parque Nacional Lago St Clair-Tasmania-Australia01.JPG', 'Lago St Clair', 'Lake St Clair'),
    'kokoda': ('Kokoda airstrip 2008.jpg', 'Pista de aterragem de Kokoda', 'Kokoda airstrip'),
    'at-smokies': ('Newfound Gap, Great Smoky Mountains National Park, Swain County, NC.jpg', 'Newfound Gap', 'Newfound Gap'),
}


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


def geocoda(pts, cc):
    """Afina cada localidade com o Nominatim (só se o resultado ficar a menos de 25 km da posição indicada)."""
    out = []
    for nome, lon, lat in pts:
        q = urllib.parse.urlencode({'q': nome, 'format': 'json', 'limit': 1, 'countrycodes': ','.join(c.lower() for c in cc)})
        r = pedir('https://nominatim.openstreetmap.org/search?' + q, tries=2)
        novo = (nome, lon, lat)
        if r:
            try:
                p = (float(r[0]['lon']), float(r[0]['lat']))
                if hav(p, (lon, lat)) < 25000: novo = (nome, p[0], p[1])
                else: print('   geocoding fora do esperado para', nome, p, flush=True)
            except Exception: pass
        out.append(novo); time.sleep(1.2)
    return out


def rota_a_pe(pts):
    """Encaminha a pé entre localidades consecutivas. Um ponto com 4.º valor True liga-se ao anterior em linha reta
    (para troços sem caminho no mapa, como a via-férrea de Machu Picchu)."""
    out = []; grupo = [pts[0]]
    def encaminha(g):
        coords = ';'.join('%.5f,%.5f' % (x[1], x[2]) for x in g)
        r = pedir(OSRM + coords + '?overview=full&geometries=geojson&steps=false')
        if not r or r.get('code') != 'Ok': sys.exit('sem rota: %s' % (r and r.get('code')))
        return [tuple(c) for c in r['routes'][0]['geometry']['coordinates']]
    for x in pts[1:]:
        if len(x) > 3 and x[3]:
            if len(grupo) > 1: out += encaminha(grupo)
            elif not out: out.append((grupo[0][1], grupo[0][2]))
            a = (grupo[-1][1], grupo[-1][2]); b = (x[1], x[2])
            n = max(2, int(hav(a, b) // 200))
            out += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(1, n + 1)]
            grupo = [x]
        else:
            grupo.append(x)
    if len(grupo) > 1: out += encaminha(grupo)
    return out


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


def gera(E):
    res = []
    for E in [E]:
        print('==', E['id'], flush=True)
        bruta = rota_a_pe(E['pts'])
        rota = reamostra(bruta, 150.0); cum = acumula(rota); tot = cum[-1]
        print('  rota: %d pontos, %.1f km' % (len(rota), tot / 1000), flush=True)
        if not (E['kmr'][0] <= tot / 1000 <= E['kmr'][1]):
            print('  ERRO: %.1f km fora do esperado %s' % (tot / 1000, E['kmr']), flush=True)
            return {'id': E['id'], 'erro': '%.1f km fora de %s' % (tot / 1000, E['kmr'])}
        nivel = 1 if tot < 60000 else 2 if tot <= 120000 else 3
        E['nivel'] = nivel; E['xp'], E['ac'] = RECOMP[nivel]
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
                    if f.replace('_', ' ') in FOTO_MA: continue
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
        fin = None
        for jan in (2500, 4000, 8000, 15000):
            perto = sorted([it for it in ok if it['d'] > tot - jan], key=lambda t: (0 if tipo(t) else 1, -t['n']))
            pref = [it for it in perto if any(k in nome(it).lower() for k in E['pref'])]
            fin = pref[0] if pref else (perto[0] if perto else None)
            if fin: break
        if not fin:   # sem pontos do Wikidata: procura na Commons uma foto do destino
            termo = E['pref'][0] if E['pref'] else E['pts'][-1][0]
            r = pedir('https://commons.wikimedia.org/w/api.php', data=urllib.parse.urlencode({
                'action': 'query', 'format': 'json', 'list': 'search', 'srsearch': termo, 'srnamespace': 6, 'srlimit': 30}).encode())
            nomes = [x['title'][5:] for x in (r or {}).get('query', {}).get('search', []) if re.search(r'\.jpe?g$', x['title'], re.I)]
            info = {}; commons_info(nomes, info, 'final')
            for nv in (0, 1):
                for f in nomes:
                    x = info.get(f) or info.get(f.replace(' ', '_'))
                    if aceita(x, nv):
                        art = (x[1] or 'Wikimedia Commons')[:77]
                        fin = {'q': 'C:' + f, 'pt': E['pts'][-1][0], 'en': E['pts'][-1][0], 'dp': '', 'de': '', 'd': round(tot),
                               'file': [f, art, x[0].replace('Public domain', 'PD'), 1 if x[3] > x[2] * 1.1 else 0]}
                        break
                if fin: break
        if E['id'] in FIM_MANUAL:
            f, npt, nen = FIM_MANUAL[E['id']]
            info = {}; commons_info([f], info, 'manual')
            x = info.get(f) or info.get(f.replace(' ', '_'))
            if aceita(x, 1):
                fin = {'q': 'C:' + f, 'pt': npt, 'en': nen, 'dp': '', 'de': '', 'd': round(tot),
                       'file': [f, (x[1] or 'Wikimedia Commons')[:77], x[0].replace('Public domain', 'PD'), 1 if x[3] > x[2] * 1.1 else 0]}
            else: print('  ATENCAO: foto manual recusada', f, x, flush=True)
        if fin and any(e['pc'] and e['pc']['q'] == fin['q'] for e in etapas):
            for e in etapas:
                if e['pc'] and e['pc']['q'] == fin['q']: e['pc'] = None
        if not fin: print('  ATENCAO: sem foto para o postal final', flush=True)
        res.append({'id': E['id'], 'pt': E['pt'], 'en': E['en'], 'cadeia': E['cadeia'], 'parte': E['parte'], 'nivel': E['nivel'], 'cc': E['cc'],
                    'xp': E['xp'], 'ac': E['ac'], 'titulo': E['titulo'], 'souv': E['souv'], 'km': round(tot / 1000, 1),
                    'rota': [[round(p[0], 5), round(p[1], 5)] for p in rota], 'etapas': etapas,
                    'fim': fmt(fin, {'r': 4}) if fin else None})
    return res[0]


def main():
    a = sys.argv[1:]
    if a and a[0] == '--so':       # uma expedição: --so ID FICHEIRO
        E = [x for x in EXPS if x['id'] == a[1]][0]
        r = gera(E)
        os.makedirs(os.path.dirname(os.path.abspath(a[2])), exist_ok=True)
        json.dump(r, open(a[2], 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        return
    if a and a[0] == '--juntar':   # junta as partes de uma pasta pela ordem de EXPS
        pasta = a[1]; res = []
        try: antigas = json.load(open(os.path.join(DATA, 'expedicoes.json'), encoding='utf-8'))['e']
        except Exception: antigas = []
        for E in EXPS:
            f = os.path.join(pasta, E['id'] + '.json')
            if not os.path.exists(f):
                ant = [x for x in antigas if x['id'] == E['id']]
                if ant: res.append(ant[0])
                else: print('FALTA', E['id'])
                continue
            r = json.load(open(f, encoding='utf-8'))
            if r.get('erro'): print('SEM', E['id'], r['erro']); continue
            res.append(r)
        saida = os.path.join(DATA, 'expedicoes.json')
        json.dump({'v': 1, 'e': res}, open(saida, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print('expedicoes.json: %d expedições, %d KB' % (len(res), os.path.getsize(saida) // 1024)); return
    print('uso: --so ID FICHEIRO | --juntar PASTA'); sys.exit(1)


if __name__ == '__main__':
    main()
