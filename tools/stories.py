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
só se o post do dia já estiver no Instagram (conferido pela legenda). Fica registrado como "feed:<guid>".
Plano B (05/12/2026): se às 19h25 o post do dia ainda não estiver no Instagram (o Make falhou), este script publica o
post pela API oficial, registra "post:<guid>" e grava o aviso em content/redes/alertas.json; se nem assim sair, a
execução falha e o GitHub manda e-mail.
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


def item_de_hoje(hoje):
    """O item do feed (foto ou carrossel) com data de hoje, ou None."""
    for it in ET.parse(FEED).getroot().iter('item'):
        if (it.findtext('category') or '') not in ('foto', 'carrossel'):
            continue
        data = dt.datetime.strptime(it.findtext('pubDate'), '%a, %d %b %Y %H:%M:%S %z').date()
        if data == hoje:
            return it
    return None


def post_de_hoje(hoje):
    """O item do feed (foto ou carrossel) com data de hoje: (guid, caminho local da 1ª imagem) ou None."""
    it = item_de_hoje(hoje)
    if it is None:
        return None
    url = it.find('enclosure').get('url')
    return it.findtext('guid'), url.replace(RAW, '') if url.startswith(RAW) else None


def _assinatura(txt):
    """Primeiras palavras da legenda, sem pontuação, para reconhecer o post no Instagram."""
    import re
    return ' '.join(re.sub(r'[^\w ]', ' ', (txt or '').lower()).split()[:8])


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


def post_ja_no_instagram(uid, token, hoje, legenda=None, qualquer=False):
    """True se o post do feed de hoje está no Instagram. Com a legenda, confere que é ESTE post (as primeiras
    palavras batem), e não um Reels ou outro post do dia. Com qualquer=True, basta haver um post de feed hoje."""
    q = urllib.parse.urlencode({'fields': 'timestamp,media_product_type,caption', 'limit': 8, 'access_token': token})
    with urllib.request.urlopen(f'{API}/{uid}/media?{q}', timeout=60) as r:
        for m in json.load(r).get('data', []):
            t = dt.datetime.strptime(m['timestamp'], '%Y-%m-%dT%H:%M:%S%z').astimezone(FUSO)
            if t.date() != hoje or m.get('media_product_type', 'FEED') != 'FEED':
                continue
            if qualquer or not legenda or _assinatura(m.get('caption')) == _assinatura(legenda):
                return True
    return False


def publicar_post(uid, token, it):
    """Plano B: publica no Instagram o post do feed que o Make não publicou (foto ou carrossel)."""
    legenda = it.findtext('description') or ''
    imgs = [e.get('url') for e in it.findall('enclosure')]
    if (it.findtext('category') or '') == 'carrossel' and len(imgs) > 1:
        filhos = []
        for u in imgs[:10]:
            filhos.append(chamar(f'{uid}/media', {'image_url': u, 'is_carousel_item': 'true', 'access_token': token})['id'])
        for c in filhos:
            for _ in range(20):
                if status(c, token) == 'FINISHED':
                    break
                time.sleep(5)
        cid = chamar(f'{uid}/media', {'media_type': 'CAROUSEL', 'children': ','.join(filhos), 'caption': legenda,
                                      'access_token': token})['id']
    else:
        cid = chamar(f'{uid}/media', {'image_url': imgs[0], 'caption': legenda, 'access_token': token})['id']
    for _ in range(30):
        if status(cid, token) == 'FINISHED':
            break
        time.sleep(6)
    chamar(f'{uid}/media_publish', {'creation_id': cid, 'access_token': token})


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
    it = item_de_hoje(hoje)
    agora = dt.datetime.now(FUSO)
    alerta = None
    if p and it is not None and f'feed:{p[0]}' not in feitos and agora.time() >= dt.time(18, 35):
        arte_url = f'{RAW}content/capas/story-feed-{p[0]}.jpg'
        legenda = it.findtext('description')
        no_ar = post_ja_no_instagram(uid, token, hoje, legenda)
        # plano B só se não houver NENHUM post de feed hoje (nunca arrisca post duplicado)
        if not no_ar and agora.time() >= dt.time(19, 25) and f'post:{p[0]}' not in feitos \
                and not post_ja_no_instagram(uid, token, hoje, qualquer=True):
            # o Make não publicou até 19h25: plano B pela API oficial (só Instagram; a Página do Facebook fica sem)
            try:
                publicar_post(uid, token, it)
                feitos.append(f'post:{p[0]}')
                alerta = f'O Make não publicou o post de hoje ({p[0]}); publiquei no Instagram pelo plano B às {agora:%H:%M}. O Facebook ficou sem.'
                print('ALERTA: ' + alerta)
                time.sleep(20)
                no_ar = post_ja_no_instagram(uid, token, hoje, legenda)
            except urllib.error.HTTPError as e:
                alerta = f'O post de hoje ({p[0]}) não saiu: o Make falhou e o plano B também ({e.code}).'
                print('ALERTA: ' + alerta + f' {e.read()[:300]!r}')
        cfg_arq = os.path.join(RAIZ, 'content', 'redes', 'config.json')
        cfg = json.load(open(cfg_arq, encoding='utf-8')) if os.path.exists(cfg_arq) else {}
        if not no_ar:
            print('Stories: o post do feed de hoje ainda não está no Instagram; tento na próxima execução.')
        elif not cfg.get('story_do_post', True):
            # decisão do Dr. Henrique em 06/12/2026: sem story do post; esta execução só confere o post e o plano B
            feitos.append(f'feed:{p[0]}')
            print('Stories: story do post desligado (content/redes/config.json); o post está no ar.')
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
    if alerta:
        arq = os.path.join(RAIZ, 'content', 'redes', 'alertas.json')
        lista = json.load(open(arq, encoding='utf-8')) if os.path.exists(arq) else []
        lista.insert(0, {'quando': agora.isoformat(timespec='minutes'), 'alerta': alerta})
        json.dump(lista[:30], open(arq, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps({'stories_publicados': novos, 'alerta': alerta}, ensure_ascii=False))
    if alerta and 'não saiu' in alerta:
        sys.exit(1)  # execução com falha = e-mail do GitHub para o dono do repositório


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
