#!/usr/bin/env python3
"""Publica o story do dia no Instagram pela API oficial da Meta (Graph API), de graça.

O Make gratuito publica foto e carrossel, mas não tem módulo de story. Este script cobre o story:
lê content/redes/feed.xml (gerado por tools/redes.py), pega os itens <category>story</category>
com data <= hoje que ainda não foram publicados e publica cada um como story.

Precisa de dois segredos no GitHub (Settings > Secrets and variables > Actions):
  IG_USER_ID  ID da conta profissional do Instagram (ex.: 17841400171723702)
  IG_TOKEN    token de acesso que não expira (usuário do sistema do Meta Business, permissões
              instagram_basic, instagram_content_publish, pages_show_list, pages_read_engagement)
Sem os segredos o script só avisa e sai sem erro: nada quebra.

Controle: content/redes/stories_publicados.json guarda os guid já publicados (nunca repete).

Story de todo post do feed (pedido do Dr. Henrique em 02/12/2026): depois que o Make publica o post das 18h30,
"python3 tools/stories.py preparar" monta uma arte vertical (1080x1920) com a imagem do post
(content/capas/story-feed-<guid>.jpg, enviada ao GitHub pelo workflow) e "python3 tools/stories.py" publica como story,
só se o post do dia já estiver no Instagram. Fica registrado como "feed:<guid>".
"""
import datetime as dt, json, os, sys, time, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
FEED = os.path.join(RAIZ, 'content', 'redes', 'feed.xml')
FEITOS = os.path.join(RAIZ, 'content', 'redes', 'stories_publicados.json')
API = 'https://graph.facebook.com/v21.0'
RAW = 'https://raw.githubusercontent.com/drhenriquefigueiredo/site-drhenriquefigueiredo/main/'
FUSO = ZoneInfo('America/Sao_Paulo')


def post_de_hoje(hoje):
    """O item do feed (foto ou carrossel) com data de hoje: (guid, caminho local da 1ª imagem) ou None."""
    for it in ET.parse(FEED).getroot().iter('item'):
        if (it.findtext('category') or '') not in ('foto', 'carrossel'):
            continue
        data = dt.datetime.strptime(it.findtext('pubDate'), '%a, %d %b %Y %H:%M:%S %z').date()
        if data == hoje:
            url = it.find('enclosure').get('url')
            return it.findtext('guid'), url.replace(RAW, '') if url.startswith(RAW) else None
    return None


def arte_story_do_post(img_local, guid):
    """Story 1080x1920 com a imagem do post do feed, na identidade do site. Áreas livres para a interface do
    Instagram: cerca de 250 px no topo e 340 px na base."""
    sys.path.insert(0, AQUI)
    from PIL import Image, ImageDraw
    import arte
    W, H = 1080, 1920
    base = Image.new('RGB', (W, H), arte.NAVY)
    d = ImageDraw.Draw(base)
    fr = arte.F('Manrope-Bold.ttf', 32)
    rot = 'NOVO POST NO PERFIL'
    d.text(((W - d.textlength(rot, font=fr)) // 2, 262), rot, font=fr, fill=arte.GOLD)
    post = Image.open(os.path.join(RAIZ, img_local)).convert('RGB')
    w = 800
    post = post.resize((w, round(post.height * w / post.width)), Image.LANCZOS)
    if post.height > 1000:
        post = post.crop((0, 0, w, 1000))
    x, y = (W - w) // 2, 330
    d.rectangle([x - 4, y - 4, x + w + 3, y + post.height + 3], outline=arte.GOLD, width=4)
    base.paste(post, (x, y))
    fc = arte.F('Manrope-Medium.ttf', 34)
    cta = 'Toque no perfil e veja o post completo'
    yc = y + post.height + 34
    d.text(((W - d.textlength(cta, font=fc)) // 2, yc), cta, font=fc, fill=arte.GOLD_SOFT)
    lg = arte.logo('logo-branco.png', 170)
    yl = yc + 74
    base.paste(lg, ((W - lg.width) // 2, yl), lg)
    fa = arte.F('Manrope-Medium.ttf', 22)
    l = 'CRM-SP 199.832 · RQE 102783 / 124871'
    d.text(((W - d.textlength(l, font=fa)) // 2, yl + lg.height + 12), l, font=fa, fill=arte.GOLD_SOFT)
    nome = os.path.join('content', 'capas', f'story-feed-{guid}.jpg')
    base.save(os.path.join(RAIZ, nome), quality=90, optimize=True, progressive=True)
    return nome


def preparar():
    """Gera a arte do story do post de hoje (sem publicar). Só roda com os segredos configurados."""
    if not (os.environ.get('IG_USER_ID') and os.environ.get('IG_TOKEN')):
        print('Stories: segredos IG_USER_ID/IG_TOKEN ainda não configurados; nada a preparar.')
        return
    hoje = dt.datetime.now(FUSO).date()
    p = post_de_hoje(hoje)
    if not p or not p[1]:
        print('Stories: sem post do feed hoje.')
        return
    nome = arte_story_do_post(p[1], p[0])
    print(f'Arte do story preparada: {nome}')


def post_ja_no_instagram(uid, token, hoje):
    q = urllib.parse.urlencode({'fields': 'timestamp,media_product_type', 'limit': 5, 'access_token': token})
    with urllib.request.urlopen(f'{API}/{uid}/media?{q}', timeout=60) as r:
        for m in json.load(r).get('data', []):
            t = dt.datetime.strptime(m['timestamp'], '%Y-%m-%dT%H:%M:%S%z').astimezone(FUSO)
            if t.date() == hoje and m.get('media_product_type', 'FEED') == 'FEED':
                return True
    return False


def publicar_story(uid, token, url):
    cid = chamar(f'{uid}/media', {'image_url': url, 'media_type': 'STORIES', 'access_token': token})['id']
    for _ in range(20):
        if status(cid, token) == 'FINISHED':
            break
        time.sleep(6)
    chamar(f'{uid}/media_publish', {'creation_id': cid, 'access_token': token})


def url_no_ar(url, tentativas=20):
    for _ in range(tentativas):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, method='HEAD'), timeout=30) as r:
                if r.status == 200:
                    return True
        except urllib.error.URLError:
            pass
        time.sleep(6)
    return False


def chamar(caminho, dados):
    corpo = urllib.parse.urlencode(dados).encode()
    with urllib.request.urlopen(urllib.request.Request(f'{API}/{caminho}', data=corpo), timeout=120) as r:
        return json.load(r)


def status(cid, token):
    q = urllib.parse.urlencode({'fields': 'status_code', 'access_token': token})
    with urllib.request.urlopen(f'{API}/{cid}?{q}', timeout=60) as r:
        return json.load(r).get('status_code')


def main():
    uid, token = os.environ.get('IG_USER_ID'), os.environ.get('IG_TOKEN')
    if not (uid and token):
        print('Stories: segredos IG_USER_ID/IG_TOKEN ainda não configurados; nada a fazer.')
        return
    lanc = json.load(open(os.path.join(RAIZ, 'content', 'lancamento.json'), encoding='utf-8'))
    if not lanc.get('iniciado'):
        print('Stories: modo de preparação (content/lancamento.json); nada é publicado.')
        return
    hoje = dt.datetime.now(ZoneInfo('America/Sao_Paulo')).date()
    feitos = json.load(open(FEITOS)) if os.path.exists(FEITOS) else []
    novos = 0
    for it in ET.parse(FEED).getroot().iter('item'):
        if (it.findtext('category') or '') != 'story':
            continue
        guid = it.findtext('guid')
        data = dt.datetime.strptime(it.findtext('pubDate'), '%a, %d %b %Y %H:%M:%S %z').date()
        if guid in feitos or data > hoje or (hoje - data).days > 2:
            continue
        url = it.find('enclosure').get('url')
        try:
            cid = chamar(f'{uid}/media', {'image_url': url, 'media_type': 'STORIES', 'access_token': token})['id']
            for _ in range(20):
                if status(cid, token) == 'FINISHED':
                    break
                time.sleep(6)
            chamar(f'{uid}/media_publish', {'creation_id': cid, 'access_token': token})
        except urllib.error.HTTPError as e:
            print(f'Stories: falha em {guid}: {e.code} {e.read()[:300]!r}')
            sys.exit(1)
        feitos.append(guid)
        novos += 1
        print(f'Story publicado: {guid}')
    # story do post do feed de hoje (depois que o Make publicou às 18h30)
    p = post_de_hoje(hoje)
    agora = dt.datetime.now(FUSO)
    if p and f'feed:{p[0]}' not in feitos and agora.time() >= dt.time(18, 35):
        arte_url = f'{RAW}content/capas/story-feed-{p[0]}.jpg'
        if not post_ja_no_instagram(uid, token, hoje):
            print('Stories: o post do feed de hoje ainda não está no Instagram; tento na próxima execução.')
        elif not url_no_ar(arte_url):
            print(f'Stories: arte do story ainda não está no GitHub ({arte_url}).')
        else:
            try:
                publicar_story(uid, token, arte_url)
            except urllib.error.HTTPError as e:
                print(f'Stories: falha no story do post {p[0]}: {e.code} {e.read()[:300]!r}')
                sys.exit(1)
            feitos.append(f'feed:{p[0]}')
            novos += 1
            print(f'Story do post do feed publicado: {p[0]}')
    json.dump(feitos[-200:], open(FEITOS, 'w'), indent=0)
    print(json.dumps({'stories_publicados': novos}))


def verificar():
    """Teste da chave, sem publicar nada: lê o nome do perfil e a data do último post."""
    uid, token = os.environ.get('IG_USER_ID'), os.environ.get('IG_TOKEN')
    if not (uid and token):
        print('Teste: segredos ausentes.'); sys.exit(1)
    try:
        q = urllib.parse.urlencode({'fields': 'username,media_count', 'access_token': token})
        with urllib.request.urlopen(f'{API}/{uid}?{q}', timeout=60) as r:
            perfil = json.load(r)
        q = urllib.parse.urlencode({'fields': 'content_publishing_limit', 'access_token': token})
        with urllib.request.urlopen(f'{API}/{uid}/content_publishing_limit?{q}', timeout=60) as r:
            limite = json.load(r)
    except urllib.error.HTTPError as e:
        print(f'Teste: falhou {e.code} {e.read()[:300]!r}'); sys.exit(1)
    print(json.dumps({'perfil': perfil.get('username'), 'posts': perfil.get('media_count'),
                      'publicacao_liberada': 'data' in limite}, ensure_ascii=False))


if __name__ == '__main__':
    {'preparar': preparar, 'verificar': verificar}.get(sys.argv[1] if len(sys.argv) > 1 else '', main)()
