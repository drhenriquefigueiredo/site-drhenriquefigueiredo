#!/usr/bin/env python3
"""Gera imagens de amostra (FLUX schnell no Cloudflare, cota gratuita) a partir de content/capas/amostras/pedidos.json:
[{"slug": "...", "prompt": "..."}]. Salva content/capas/amostras/<slug>.jpg (só as que faltam)."""
import base64, io, json, os, urllib.request
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__))
PASTA = os.path.join(os.path.dirname(AQUI), 'content', 'capas', 'amostras')
for p in json.load(open(os.path.join(PASTA, 'pedidos.json'), encoding='utf-8')):
    destino = os.path.join(PASTA, f"{p['slug']}.jpg")
    if os.path.exists(destino):
        continue
    url = f"https://api.cloudflare.com/client/v4/accounts/{os.environ['CF_ACCOUNT_ID']}/ai/run/@cf/black-forest-labs/flux-1-schnell"
    corpo = json.dumps({'prompt': p['prompt'], 'steps': 8, 'seed': p.get('seed', 7)}).encode()
    req = urllib.request.Request(url, data=corpo, headers={'Authorization': f"Bearer {os.environ['CF_API_TOKEN']}",
                                                         'Content-Type': 'application/json'})
    try:
        r = json.load(urllib.request.urlopen(req, timeout=180))
        Image.open(io.BytesIO(base64.b64decode(r['result']['image']))).convert('RGB').save(destino, quality=92)
        print('ok', p['slug'])
    except Exception as e:
        print('falhou', p['slug'], e)
