#!/usr/bin/env python3
"""Feed das redes sociais (Instagram; o Facebook recebe por compartilhamento do Instagram).

Gera content/redes/feed.xml, lido pelo Make todo dia (18h30; Instagram e Facebook). Fica FORA de site/ e é servido pelo
GitHub (raw.githubusercontent.com), então publicar nas redes não gasta créditos da Netlify.

Feed: 2 posts estáticos por semana (segunda e sábado), só posts de arte única feitos para as redes (mito ou verdade,
pergunta do consultório); artigos e carrosséis não entram mais (os que já saíram ficam no histórico). Stories: 1 por dia.
  - artigos aprovados de content/posts/ com data <= hoje -> legenda "instagram", arte content/capas/ig-<slug>.jpg
  - itens aprovados de content/redes/fila/*.json com data <= hoje:
      {"date", "id", "tipo": "post" | "carrossel" | "story", "title", "topic", "caption", "artigo"?}
      "artigo": slug -> carrossel do artigo, publicado no lugar da arte única no dia do artigo
      post -> content/capas/ig-<id>.jpg · carrossel -> content/capas/car-<id>-NN.jpg · story -> content/capas/story-<id>.jpg
Cada item leva <category> (foto | carrossel | story) e o carrossel tem sempre 7 imagens (capa + 5 + final), e um <enclosure> por imagem (o carrossel tem várias).
Um item só entra quando as artes existem (geradas pelo workflow "Gerar capas com IA").
"""
import datetime as dt, glob, json, os, sys
from xml.sax.saxutils import escape as e
from zoneinfo import ZoneInfo

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
CONTENT = os.path.join(RAIZ, 'content')
RAW = 'https://raw.githubusercontent.com/drhenriquefigueiredo/site-drhenriquefigueiredo/main/'
DOM = 'https://drhenriquefigueiredo.com.br'
# rótulo lido pelo filtro do Make: rota 1 = foto (post simples ou arte de artigo), rota 2 = carrossel (exatamente 7 imagens)
CATEGORIA = {'post': 'foto', 'carrossel': 'carrossel', 'story': 'story'}


def imagens(q):
    """Arquivos (relativos à raiz) de um item da fila, em ordem."""
    t, i = q.get('tipo', 'post'), q['id']
    if t == 'carrossel':
        return sorted(os.path.relpath(f, RAIZ) for f in glob.glob(os.path.join(CONTENT, 'capas', f'car-{i}-*.jpg')))
    if t == 'story':
        return [f'content/capas/story-{i}.jpg']
    return [f'content/capas/ig-{i}.jpg']


DIAS_FEED = (0, 5)  # segunda e sábado: os 2 dias de maior alcance no Instagram (Metricool, dez/2026)
FORMATOS_NOVOS = ('post',)  # desde 04/12/2026: só posts estáticos de arte única, feitos para as redes (artigos ficam no blog e no Google)
CORTE = dt.time(18, 15)  # o Make publica o feed às 18h30: item que entra depois disso só vale para o próximo dia de post
VALIDADE = 21  # item nunca publicado com data de mais de 21 dias atrás não entra mais (evita republicar coisa velha)


def _dia(d, n=0):
    return (dt.date.fromisoformat(d) + dt.timedelta(days=n)).isoformat()


def proximo_dia(base, ocupados):
    """Próximo dia de post (segunda, quarta, sábado ou domingo) a partir de base que ainda esteja livre."""
    d = dt.date.fromisoformat(base)
    while d.weekday() not in DIAS_FEED or d.isoformat() in ocupados:
        d += dt.timedelta(days=1)
    return d.isoformat()


def ja_no_feed():
    """{guid: data} do feed.xml anterior: o que já foi publicado mantém a data."""
    destino = os.path.join(CONTENT, 'redes', 'feed.xml')
    if not os.path.exists(destino):
        return {}
    import re
    out = {}
    for it in re.findall(r'<item>(.*?)</item>', open(destino, encoding='utf-8').read(), re.S):
        g = re.search(r'<guid[^>]*>(.*?)</guid>', it)
        d = re.search(r'<pubDate>(.*?)</pubDate>', it)
        if g and d:
            out[g.group(1)] = dt.datetime.strptime(d.group(1)[:16], '%a, %d %b %Y').date().isoformat()
    return out


def familia(slug, tipo, titulo):
    """Família da capa (tools/familias.py): educativo, pergunta, mito ou dica. Serve para mesclar o feed."""
    sys.path.insert(0, AQUI)
    import familias
    foto = os.path.exists(os.path.join(CONTENT, 'capas', f'ia-{slug}.jpg'))
    return familias.familia_de('post' if tipo == 'post' else ('carrossel' if tipo == 'carrossel' else 'artigo'), titulo, foto)


def escalar(novos, ocupados, anteriores, minimo, ate):
    """Distribui os itens novos nos dias de post livres a partir de minimo, MESCLANDO: em cada dia, entre os itens já
    liberados (data <= dia), prefere o que tem capa de outra família e outro tema que o post anterior; empate = o mais
    antigo. Item esperando há mais de 7 dias passa na frente. Devolve {dia: item} até a data ate."""
    fila = sorted(novos, key=lambda x: (x['date'], x['ordem'], x['guid']))
    plano, ocup = {}, set(ocupados)
    ultimo = anteriores[max(anteriores)] if anteriores else None
    dia = minimo
    while fila:
        dia = proximo_dia(max(dia, min(x['date'] for x in fila)), ocup)
        if dia > ate:
            break
        livres = [x for x in fila if x['date'] <= dia]

        def nota(x):
            velho = (dt.date.fromisoformat(dia) - dt.date.fromisoformat(x['date'])).days > 7
            if not ultimo:
                return (not velho, 0, x['date'], x['ordem'], x['guid'])
            repete = (x['familia'] == ultimo.get('familia')) * 2 + (x['topic'] and x['topic'] == ultimo.get('topic'))
            return (not velho, repete, x['date'], x['ordem'], x['guid'])
        x = min(livres, key=nota)
        fila.remove(x)
        ocup.add(dia)
        plano[dia] = dict(x, date=dia)
        ultimo = x
    return plano


def candidatos():
    """Tudo o que está aprovado para o feed (com artes prontas), com a data pedida. Stories à parte."""
    feed, stories = {}, {}
    for f in sorted(glob.glob(os.path.join(CONTENT, 'posts', '*.json'))):
        p = json.load(open(f, encoding='utf-8'))
        if p.get('status') == 'aprovado' and p.get('instagram'):
            img = f"content/capas/ig-{p['slug']}.jpg"
            if os.path.exists(os.path.join(RAIZ, img)):
                g = f"redes-{p['slug']}"
                feed[g] = {'guid': g, 'date': p['date'], 'ordem': 0, 'tipo': 'post', 'title': p['title'],
                           'topic': p.get('topic', ''), 'familia': familia(p['slug'], 'artigo', p['title']),
                           'link': f"{DOM}/blog/{p['slug']}/", 'caption': p['instagram'], 'imgs': [img]}
    for f in sorted(glob.glob(os.path.join(CONTENT, 'redes', 'fila', '*.json'))):
        q = json.load(open(f, encoding='utf-8'))
        tipo = q.get('tipo', 'post')
        if not q.get('date') or (tipo != 'story' and not q.get('caption')):
            continue
        imgs = imagens(q)
        if not imgs or not all(os.path.exists(os.path.join(RAIZ, x)) for x in imgs) or (tipo == 'carrossel' and len(imgs) != 7):
            continue
        item = {'guid': f"{tipo}-{q['id']}", 'date': q['date'], 'ordem': 1, 'tipo': tipo, 'title': q.get('title', ''),
                'topic': q.get('topic', ''), 'familia': familia(q['id'], tipo, q.get('title', '')),
                'link': f"{DOM}/", 'caption': q.get('caption', ''), 'imgs': imgs}
        if tipo == 'story':
            stories[q['date']] = item
            continue
        art = feed.get(f"redes-{q['artigo']}") if tipo == 'carrossel' and q.get('artigo') else None
        if art and art['date'] == q['date']:
            # carrossel do artigo entra NO LUGAR da arte única do artigo (tem cerca de 2x o alcance)
            del feed[art['guid']]
            item.update(guid=f"carrossel-{q['id']}", ordem=0, link=art['link'])
        feed[item['guid']] = item
    return feed, stories


def itens(hoje, agora=None):
    """Feed nos dias de DIAS_FEED (segunda e sábado), no máximo 1 post por dia e nunca 2 de uma vez:
    o que já saiu mantém a data; o resto é mesclado nos próximos dias de post livres (tools/redes.escalar)."""
    cand, stories = candidatos()
    antes = ja_no_feed()
    agora = agora or dt.datetime.now(ZoneInfo('America/Sao_Paulo'))
    tarde = agora.date().isoformat() == hoje and agora.time() >= CORTE
    feed = {}
    for g, x in cand.items():
        if g in antes and antes[g] <= hoje:
            feed[antes[g]] = dict(x, date=antes[g])
    minimo = _dia(hoje, 1 if tarde else 0)
    novos = [x for g, x in cand.items() if not (g in antes and antes[g] <= hoje) and x['date'] >= _dia(hoje, -VALIDADE)
             and x['tipo'] in FORMATOS_NOVOS and not g.startswith('redes-')]
    feed.update(escalar(novos, set(feed), feed, minimo, hoje))
    st = {d: x for d, x in stories.items() if d <= hoje}
    todos = list(feed.values()) + list(st.values())
    todos.sort(key=lambda x: (x['date'], x['tipo'] != 'story'), reverse=True)
    return todos[:30]


def agenda(hoje, dias=21):
    """Prévia: o que sai em cada dia de post das próximas semanas (para conferência)."""
    cand, _ = candidatos()
    antes = ja_no_feed()
    fixos = {d: dict(cand[g], date=d) for g, d in antes.items() if d <= hoje and g in cand}
    novos = [x for g, x in cand.items() if g not in antes and x['date'] >= _dia(hoje, -VALIDADE)
             and x['tipo'] in FORMATOS_NOVOS and not g.startswith('redes-')]
    plano = {d: f"{x['guid']} ({x['familia']}, {x['topic']})" for d, x in
             escalar(novos, {d for g, d in antes.items() if d <= hoje}, fixos, _dia(hoje, 1), _dia(hoje, dias)).items()}
    return dict(sorted(plano.items()))


def item_xml(x):
    anexos = ''.join(f'\n    <enclosure url="{RAW}{img}" type="image/jpeg" length="{os.path.getsize(os.path.join(RAIZ, img))}"/>'
                     for img in x['imgs'])
    data = dt.datetime.fromisoformat(x['date'] + 'T06:00:00-03:00').strftime('%a, %d %b %Y %H:%M:%S -0300')
    return f'''
  <item>
    <title>{e(x["title"])}</title>
    <link>{x["link"]}</link>
    <guid isPermaLink="false">{x["guid"]}</guid>
    <pubDate>{data}</pubDate>
    <category>{CATEGORIA[x["tipo"]]}</category>
    <description>{e(x["caption"])}</description>{anexos}
  </item>'''


def main():
    hoje = sys.argv[1] if len(sys.argv) > 1 else dt.datetime.now(ZoneInfo('America/Sao_Paulo')).date().isoformat()
    lista = itens(hoje)
    corpo = ''.join(item_xml(x) for x in lista)
    feed = f'''<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
<channel>
  <title>Redes: Dr. Henrique Figueiredo</title>
  <link>{DOM}/</link>
  <description>Publicações aprovadas para o Instagram: 2 posts estáticos por semana (segunda e sábado), e stories.</description>
  <language>pt-BR</language>{corpo}
</channel>
</rss>
'''
    destino = os.path.join(CONTENT, 'redes', 'feed.xml')
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    antes = open(destino, encoding='utf-8').read() if os.path.exists(destino) else None
    if antes != feed:
        open(destino, 'w', encoding='utf-8').write(feed)
    print(json.dumps({'feed_mudou': antes != feed, 'itens': len(lista)}))


if __name__ == '__main__':
    main()
