# Gera data/stamps.json com as chaves dos carimbos que existem em assets/stamps/
import os, json
d = os.path.join(os.path.dirname(__file__), '..', 'assets', 'stamps')
keys = sorted(f[:-5] for f in os.listdir(d) if f.endswith('.webp'))
json.dump({'s': keys}, open(os.path.join(os.path.dirname(__file__), '..', 'data', 'stamps.json'), 'w'), separators=(',', ':'))
print(len(keys), 'carimbos')
