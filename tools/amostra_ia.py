#!/usr/bin/env python3
"""Gera imagens de amostra (FLUX schnell no Cloudflare, cota gratuita; sem a chave, FLUX pelo pollinations.ai) a partir de content/capas/amostras/pedidos.json:
[{"slug": "...", "prompt": "..."}]. Salva content/capas/amostras/<slug>.jpg (só as que faltam)."""
import base64, io, json, os, urllib.request
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__))
PASTA = os.path.join(os.path.dirname(AQUI), 'content', 'capas', 'amostras')
for p in json.load(open(os.path.join(PASTA, 'pedidos.json'), encoding='utf-8')):
    destino = os.path.join(PASTA, f"{p['slug']}.jpg")
    if os.path.exists(destino):
        continue
    if not os.environ.get('CF_ACCOUNT_ID'):
        import urllib.parse, time
        q = urllib.parse.quote(p['prompt'])
        u = f"https://image.pollinations.ai/prompt/{q}?width=1080&height=1350&model=flux&nologo=true&private=true&enhance=false&seed={p.get('seed', 7)}"
        for t in range(3):
            try:
                dados = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'drhenriquefigueiredo-capas/1.0'}), timeout=120).read()
                Image.open(io.BytesIO(dados)).convert('RGB').save(destino, quality=92)
                print('ok (pollinations)', p['slug']); break
            except Exception as e:
                print('tentativa', t + 1, 'falhou', p['slug'], e); time.sleep(20)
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
