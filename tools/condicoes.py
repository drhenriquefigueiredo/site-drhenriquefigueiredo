#!/usr/bin/env python3
"""Gera as páginas de condição (/condicoes/<slug>/), a lista /condicoes/ e a página /primeira-consulta/.

Fonte: content/condicoes.json. Molde: a página de Cirurgia da Mão (cabeçalho, rodapé e estilos do site).
Também liga as condições na página de Cirurgia da Mão, inclui as URLs no sitemap e uma seção no llms.txt.
Pode rodar quantas vezes quiser: o resultado é sempre o mesmo.

Uso:  python3 tools/condicoes.py [--hoje AAAA-MM-DD]   (o workflow publicar.yml roda logo depois do build.py)
"""
import html, json, os, re
from urllib.parse import quote

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
SITE = os.path.join(RAIZ, 'site')
DOM = 'https://drhenriquefigueiredo.com.br'
REVISADO = '2026-12-01'
e = lambda s: html.escape(s or '', quote=True)
# grupo da página-guia: (título na lista /condicoes/, título do bloco "outras" no fim de cada página)
GRUPOS = {'mao': ('Mão, punho e cotovelo', 'Outras condições da mão, punho e cotovelo'),
          'dor': ('Dor nas articulações, na coluna e dor crônica', 'Outras dores que o Dr. Henrique trata')}

import sys
sys.path.insert(0, AQUI)
from build import card, carregar, gravar, ler, SETA  # noqa: E402


def wa(texto):
    return 'https://wa.me/5519998959280?text=' + quote(texto, safe='')


def ld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False) + '</script>'


def molde():
    return ler(os.path.join(SITE, 'areas-de-atuacao', 'cirurgia-da-mao', 'index.html'))


def montar(t, url, titulo, desc, jsonld, main):
    """Troca título, descrição, canonical, OG/Twitter, JSON-LD da página e o <main> do molde."""
    t = re.sub(r'<title>.*?</title>', f'<title>{e(titulo)}</title>', t, count=1, flags=re.S)
    for padrao, novo in [
        (r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{e(desc)}">'),
        (r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{url}">'),
        (r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{e(titulo)}">'),
        (r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{e(desc)}">'),
        (r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{url}">'),
        (r'<meta name="twitter:title" content="[^"]*">', f'<meta name="twitter:title" content="{e(titulo)}">'),
        (r'<meta name="twitter:description" content="[^"]*">', f'<meta name="twitter:description" content="{e(desc)}">'),
    ]:
        t = re.sub(padrao, lambda m: novo, t, count=1)
    # JSON-LD da página (Breadcrumb, MedicalWebPage, FAQPage) ficam no <head>; o Physician e o WebSite, no corpo, ficam.
    cab, corpo = t.split('</head>', 1)
    cab = re.sub(r'<script type="application/ld\+json">\{"@context": "https://schema.org", "@type": "(BreadcrumbList|MedicalWebPage|FAQPage)".*?</script>\n?', '', cab, flags=re.S)
    cab = cab + ''.join(ld(x) + '\n' for x in jsonld)
    t = cab + '</head>' + corpo
    t = re.sub(r'<main id="conteudo">.*?</main>', lambda m: '<main id="conteudo">\n' + main + '\n</main>', t, count=1, flags=re.S)
    # menu: nenhuma área marcada como atual
    t = t.replace('class="sub-toggle is-current"', 'class="sub-toggle"').replace(' aria-current="page">Cirurgia da Mão</a>', '>Cirurgia da Mão</a>')
    return t


def crumbs(itens):
    lis = ''.join(f'<li><a href="{h}">{e(n)}</a></li>' if h else f'<li aria-current="page">{e(n)}</li>' for n, h in itens)
    return f'<nav aria-label="Você está em"><ol class="crumbs">{lis}</ol></nav>'


def ld_crumbs(itens, url):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": (DOM + h) if h else url} for i, (n, h) in enumerate(itens)]}


def botao(href, rotulo, classe='btn-navy'):
    return f'<a class="btn {classe}" href="{href}" target="_blank" rel="noopener">{rotulo}</a>'


def faq_html(faq):
    return '<div class="faq">' + ''.join(f'<details><summary>{e(q)}</summary><div class="answer"><p>{e(a)}</p></div></details>' for q, a in faq) + '</div>'


def ld_faq(faq):
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}


AUTOR = ('<div class="block"><h2>Quem atende</h2><div class="measure"><p><strong>Dr. Henrique Figueiredo</strong>, médico ortopedista '
         'e cirurgião da mão (CRM-SP 199.832 · RQE 102783 Ortopedia e Traumatologia · RQE 124871 Cirurgia da Mão). Residências em Ortopedia e '
         'Traumatologia e em Cirurgia da Mão e Microcirurgia na PUC-Campinas. <a href="/sobre/">Conheça a formação</a>.</p>'
         '<p>Atendimento particular na Clínica Kairós, no Med Plex Campinas (Av. Barão de Itapura, 610, sala 514, Botafogo). Por convênio, '
         'cirurgia da mão na Clínica Ortobone e no Hospital São Luiz Campinas, com agendamento direto nesses locais. '
         '<a href="/primeira-consulta/">Como é a primeira consulta</a>.</p>'
         '<p class="small">Conteúdo informativo; não substitui a avaliação médica.</p></div></div>')


def pagina_condicao(c, posts, t):
    url = f'{DOM}/condicoes/{c["slug"]}/'
    titulo = c['seo_title'] + ' | Dr. Henrique Figueiredo'
    if len(titulo) > 65:
        titulo = c['seo_title']
    trilha = [('Início', '/'), ('Condições tratadas', '/condicoes/'), (c['nome'], None)]
    link_wa = wa(f'Olá! Vim pelo site, li a página sobre {c["nome"].lower()} e gostaria de agendar uma consulta com o Dr. Henrique Figueiredo.')
    ids = [(re.sub(r'[^a-z]+', '-', html.unescape(s[0]).lower().encode('ascii', 'ignore').decode()).strip('-') or f's{i}', s) for i, s in enumerate(c['secoes'])]
    toc = ''.join(f'<li><a href="#{i}">{e(s[0])}</a></li>' for i, s in ids) + '<li><a href="#duvidas">Dúvidas frequentes</a></li><li><a href="#leituras">Para ler mais</a></li>'
    blocos = ''.join(f'<div class="block" id="{i}"><h2>{e(s[0])}</h2><div class="measure">{s[1]}</div></div>' for i, s in ids)
    cards = ''.join(card(posts[s]) for s in c['artigos'] if s in posts)
    leituras = f'<div class="block" id="leituras"><h2>Para ler mais</h2><div class="posts posts-2">{cards}</div></div>' if cards else ''
    if not cards:
        toc = toc.replace('<li><a href="#leituras">Para ler mais</a></li>', '')
    main = f'''<section class="page-hero">
  <div class="wrap">
    {crumbs(trilha)}
    <h1>{e(c["h1"])}</h1>
    <p class="lead">{e(c["lead"])}</p>
    <div class="actions">{botao(link_wa, "Agendar avaliação pelo WhatsApp")}</div>
  </div>
</section>
<section class="section">
  <div class="wrap content-grid">
    <aside class="toc" aria-label="Nesta página"><p>Nesta página</p><ul>{toc}</ul>{botao(link_wa, "Agendar", "btn-gold")}</aside>
    <div>
      {blocos}
      <div class="block" id="duvidas"><h2>Dúvidas frequentes</h2>{faq_html(c["faq"])}</div>
      {AUTOR}
      {leituras}
      <div class="block"><h2>{e(GRUPOS[c.get("grupo", "mao")][1])}</h2><ul class="cond-list simple">{{OUTRAS}}</ul></div>
    </div>
  </div>
</section>'''
    jsonld = [ld_crumbs(trilha, url),
              {"@context": "https://schema.org", "@type": "MedicalWebPage", "name": titulo, "description": c['description'], "url": url,
               "inLanguage": "pt-BR", "lastReviewed": REVISADO,
               "about": {"@type": "MedicalCondition", "name": c['nome'], "alternateName": c.get('termos', [])},
               "audience": {"@type": "Patient"},
               "reviewedBy": {"@id": f"{DOM}/#medico"}, "author": {"@id": f"{DOM}/#medico"}},
              ld_faq(c['faq'])]
    return montar(t, url, titulo, c['description'], jsonld, main)


def pagina_lista(conds, t):
    url = f'{DOM}/condicoes/'
    grupos = [g for g in GRUPOS if any(c.get('grupo', 'mao') == g for c in conds)]
    lista = lambda g: '<ul class="cond-list simple">' + ''.join(f'<li><a href="/condicoes/{c["slug"]}/"><strong>{e(c["nome"])}</strong></a><br>{e(c["lead"])}</li>' for c in conds if c.get('grupo', 'mao') == g) + '</ul>'
    if len(grupos) > 1:
        titulo = 'Condições tratadas em Campinas | Dr. Henrique Figueiredo'
        desc = 'Mão, punho, cotovelo, ombro, coluna, joelho e dor crônica: sintomas, quando procurar avaliação e tratamento com ortopedista em Campinas.'
        h1, lead = 'Condições tratadas', 'Um guia direto para as queixas mais comuns no consultório: o que são, quais sinais pedem avaliação e como costumam ser tratadas.'
        itens_html = ''.join(f'<h2>{e(GRUPOS[g][0])}</h2>' + lista(g) for g in grupos)
    else:
        titulo = 'Mão, punho e cotovelo em Campinas | Dr. Henrique Figueiredo'
        desc = 'Túnel do carpo, dedo em gatilho, rizartrose, De Quervain, cisto, Dupuytren e cotovelo: sintomas, quando procurar avaliação e tratamento em Campinas.'
        h1, lead = 'Condições da mão, punho e cotovelo', 'Um guia direto para as queixas mais comuns no consultório: o que são, quais sinais pedem avaliação e como costumam ser tratadas.'
        itens_html = lista('mao')
    trilha = [('Início', '/'), ('Condições tratadas', None)]
    main = f'''<section class="page-hero">
  <div class="wrap">
    {crumbs(trilha)}
    <h1>{e(h1)}</h1>
    <p class="lead">{e(lead)}</p>
  </div>
</section>
<section class="section">
  <div class="wrap">
    {itens_html}
    <p>Não encontrou o que procura? Veja todas as <a href="/areas-de-atuacao/">áreas de atuação</a> ou os <a href="/blog/">artigos do blog</a>.</p>
    {AUTOR}
  </div>
</section>'''
    jsonld = [ld_crumbs(trilha, url),
              {"@context": "https://schema.org", "@type": "CollectionPage", "name": titulo, "description": desc, "url": url, "inLanguage": "pt-BR",
               "hasPart": [{"@type": "MedicalWebPage", "url": f'{DOM}/condicoes/{c["slug"]}/', "name": c['nome']} for c in conds]}]
    return montar(t, url, titulo, desc, jsonld, main)


PRIMEIRA_FAQ = [
    ("Preciso de pedido médico para marcar a consulta?", "Não. Você pode agendar diretamente pelo WhatsApp ou pelo telefone."),
    ("O atendimento no consultório é por convênio?", "Na Clínica Kairós o atendimento é particular. Por convênio, o Dr. Henrique atende apenas cirurgia da mão, na Clínica Ortobone e no Hospital São Luiz Campinas, com agendamento direto nesses locais."),
    ("Consigo reembolso pelo meu plano de saúde?", "Depende do seu contrato. Muitos planos reembolsam consultas particulares, no todo ou em parte. A clínica emite a nota fiscal da consulta para você fazer o pedido; confirme com o seu plano quais documentos ele exige e qual é o prazo."),
    ("Devo levar os exames antigos?", "Sim. Radiografias, ultrassons, ressonâncias e eletroneuromiografias anteriores, com os laudos, ajudam a entender a evolução do problema."),
]


def pagina_primeira(t):
    url = f'{DOM}/primeira-consulta/'
    titulo = 'Primeira consulta | Dr. Henrique Figueiredo, ortopedista em Campinas'
    desc = 'Como agendar, o que levar, como funciona o reembolso pelo plano e como é a primeira consulta com o Dr. Henrique Figueiredo, ortopedista e cirurgião da mão no Med Plex Campinas.'
    trilha = [('Início', '/'), ('Primeira consulta', None)]
    link_wa = wa('Olá! Vim pelo site, li a página da primeira consulta e gostaria de agendar uma avaliação com o Dr. Henrique Figueiredo.')
    main = f'''<section class="page-hero">
  <div class="wrap">
    {crumbs(trilha)}
    <h1>Primeira consulta</h1>
    <p class="lead">Como agendar, o que levar e o que acontece na consulta, para você chegar tranquilo.</p>
    <div class="actions">{botao(link_wa, "Agendar pelo WhatsApp")}</div>
  </div>
</section>
<section class="section">
  <div class="wrap content-grid">
    <aside class="toc" aria-label="Nesta página"><p>Nesta página</p><ul><li><a href="#agendar">Como agendar</a></li><li><a href="#levar">O que levar</a></li><li><a href="#consulta">Como é a consulta</a></li><li><a href="#reembolso">Particular e reembolso</a></li><li><a href="#local">Onde fica</a></li><li><a href="#duvidas">Dúvidas frequentes</a></li></ul>{botao(link_wa, "Agendar", "btn-gold")}</aside>
    <div>
      <div class="block" id="agendar"><h2>Como agendar</h2><div class="measure"><p>Pelo WhatsApp <a href="{link_wa}" target="_blank" rel="noopener">(19) 99895-9280</a> ou pelo telefone (19) 3237-0514, de segunda a sexta, das 9h às 17h. Conte em poucas palavras o que está sentindo, que a equipe ajuda a encontrar o melhor horário.</p></div></div>
      <div class="block" id="levar"><h2>O que levar</h2><div class="measure"><ul><li>Documento com foto.</li><li>Exames anteriores (radiografia, ultrassom, ressonância, eletroneuromiografia) com os laudos, se tiver.</li><li>A lista dos remédios que você usa.</li><li>Relatórios de outros médicos ou da fisioterapia, se houver.</li><li>Roupa que deixe fácil examinar a região que dói.</li></ul></div></div>
      <div class="block" id="consulta"><h2>Como é a consulta</h2><div class="measure"><p>A primeira consulta dura, em média, 40 minutos. Ela começa por uma conversa sobre quando a dor ou o problema começou, o que piora, o que melhora e como isso afeta a sua rotina. Depois vem o exame físico da região, com testes específicos. Se for preciso, os exames são solicitados ou revistos ali mesmo.</p><p>No fim, você sai sabendo o que provavelmente está acontecendo, quais são as opções de tratamento, do conservador ao cirúrgico quando couber, e quais são os próximos passos.</p></div></div>
      <div class="block" id="reembolso"><h2>Consulta particular e reembolso</h2><div class="measure"><p>Na Clínica Kairós o atendimento é particular. Se o seu plano de saúde oferece reembolso de consultas, você pode pedir o ressarcimento de acordo com as regras do seu contrato: a clínica emite a nota fiscal da consulta, documento que os planos costumam pedir.</p><p>Antes de agendar, vale confirmar com o seu plano quais documentos ele exige e como funciona o reembolso no seu caso.</p></div></div>
      <div class="block" id="local"><h2>Onde fica</h2><div class="measure"><p><strong>Clínica Kairós · Med Plex Campinas</strong><br>Av. Barão de Itapura, 610, sala 514 · Botafogo, Campinas/SP · CEP 13020-430<br><a href="https://www.google.com/maps/search/?api=1&amp;query=Med+Plex+Campinas+Av.+Bar%C3%A3o+de+Itapura+610" target="_blank" rel="noopener">Abrir no Google Maps</a></p><p>O Med Plex tem serviço de valet.</p></div></div>
      <div class="block" id="duvidas"><h2>Dúvidas frequentes</h2>{faq_html(PRIMEIRA_FAQ)}</div>
      {AUTOR}
    </div>
  </div>
</section>'''
    jsonld = [ld_crumbs(trilha, url),
              {"@context": "https://schema.org", "@type": "MedicalWebPage", "name": titulo, "description": desc, "url": url, "inLanguage": "pt-BR",
               "lastReviewed": REVISADO, "audience": {"@type": "Patient"}, "author": {"@id": f"{DOM}/#medico"}},
              ld_faq(PRIMEIRA_FAQ)]
    return montar(t, url, titulo, desc, jsonld, main)


def ligar_area(conds):
    """Na página de Cirurgia da Mão, as condições com página própria viram link."""
    p = os.path.join(SITE, 'areas-de-atuacao', 'cirurgia-da-mao', 'index.html')
    t = ler(p)
    mapa = {'Síndrome do túnel do carpo': 'tunel-do-carpo', 'Dedo em gatilho': 'dedo-em-gatilho', 'Tenossinovite de De Quervain': 'tenossinovite-de-de-quervain',
            'Rizartrose e outras formas de artrose das mãos': 'rizartrose', 'Cistos sinoviais': 'cisto-sinovial', 'Doença de Dupuytren': 'contratura-de-dupuytren'}
    for nome, slug in mapa.items():
        t = t.replace(f'<li><strong>{nome}</strong></li>', f'<li><a href="/condicoes/{slug}/"><strong>{nome}</strong></a></li>')
    return gravar(p, t)


def ligar_artigos(conds):
    """Em cada artigo citado por uma página-guia, uma caixa leva ao guia da condição e à Primeira consulta.
    Fica entre marcadores, então pode rodar de novo (e o build.py, que refaz só os artigos novos, não a duplica)."""
    guia = {c['artigos'][0]: c for c in conds if c['artigos']}  # o 1º artigo de cada guia é o principal dela
    for c in conds:
        for s in c['artigos']:
            guia.setdefault(s, c)
    mudou = False
    for slug, c in guia.items():
        p = os.path.join(SITE, 'blog', slug, 'index.html')
        if not os.path.exists(p):
            continue
        t = ler(p)
        t = re.sub(r'\n?<!-- GUIA -->.*?<!-- /GUIA -->', '', t, flags=re.S)
        caixa = (f'\n<!-- GUIA --><div class="note"><p><strong>Guia completo:</strong> '
                 f'<a href="/condicoes/{c["slug"]}/">{e(c["nome"])}: sintomas, quando procurar avaliação e tratamento</a>.</p>'
                 f'<p>Vai agendar? Veja <a href="/primeira-consulta/">como é a primeira consulta</a>.</p></div><!-- /GUIA -->')
        novo, n = re.subn(r'(\s*</div>\s*<div class="post-sign">)', lambda m: caixa + m.group(1), t, count=1)
        if n and gravar(p, novo):
            mudou = True
    return mudou


def ligar_home():
    """Na página inicial, os sintomas da mão levam à página da condição (que por sua vez aponta para os artigos)."""
    p = os.path.join(SITE, 'index.html')
    t = ler(p)
    for velho, novo in [('/blog/tunel-do-carpo-causas-sintomas-e-quando-a-cirurgia-e-indicada/"><span>Formigamento', '/condicoes/tunel-do-carpo/"><span>Formigamento'),
                        ('/blog/dedo-em-gatilho-por-que-o-dedo-trava-e-quais-sao-os-tratamentos-possiveis/"><span>Dedo que trava', '/condicoes/dedo-em-gatilho/"><span>Dedo que trava'),
                        ('/blog/tenossinovite-de-de-quervain-tem-solucao/"><span>Dor na base', '/condicoes/rizartrose/"><span>Dor na base'),
                        ('/blog/cisto-sinovial-no-punho-causas-sintomas-e-tratamentos/"><span>Caroço', '/condicoes/cisto-sinovial/"><span>Caroço')]:
        t = t.replace(velho, novo)
    return gravar(p, t)


def ligar_sitemap(conds):
    p = os.path.join(SITE, 'sitemap.xml')
    t = ler(p)
    t = re.sub(r'\s*<url><loc>https://drhenriquefigueiredo\.com\.br/(condicoes|primeira-consulta)/[^<]*</loc>.*?</url>', '', t)
    urls = [f'{DOM}/condicoes/', f'{DOM}/primeira-consulta/'] + [f'{DOM}/condicoes/{c["slug"]}/' for c in conds]
    bloco = ''.join(f'\n  <url><loc>{u}</loc><lastmod>{REVISADO}</lastmod><changefreq>monthly</changefreq><priority>0.8</priority></url>' for u in urls)
    k = t.find(f'<loc>{DOM}/blog/</loc>')
    k = t.rfind('<url>', 0, k)
    return gravar(p, t[:k] + bloco.lstrip('\n').lstrip() + '\n  ' + t[k:])


def ligar_llms(conds):
    p = os.path.join(SITE, 'llms.txt')
    t = ler(p)
    bloco = ('## Condições tratadas (páginas-guia)\n\n'
             + f'- [Primeira consulta]({DOM}/primeira-consulta/): como agendar, o que levar e como é a consulta.\n'
             + '\n'.join(f'- [{c["nome"]} em Campinas]({DOM}/condicoes/{c["slug"]}/): {c["description"]}' for c in conds) + '\n')
    if '## Condições tratadas' in t:
        t = re.sub(r'## Condições tratadas.*?(?=\n## )', bloco, t, flags=re.S)
    else:
        t = t.replace('## Artigos do blog', bloco + '\n## Artigos do blog', 1)
    return gravar(p, t)


def main():
    import argparse, datetime as dt
    from zoneinfo import ZoneInfo
    ap = argparse.ArgumentParser()
    ap.add_argument('--hoje', help='mesma data do build.py: só liga artigos já publicados até ela')
    hoje = ap.parse_args().hoje or dt.datetime.now(ZoneInfo('America/Sao_Paulo')).date().isoformat()
    conds = json.load(open(os.path.join(RAIZ, 'content', 'condicoes.json'), encoding='utf-8'))
    todos, _ = carregar(hoje)
    posts = {p['slug']: p for p in todos if p.get('status', 'aprovado') == 'aprovado' or p.get('legacy')}
    t = molde()
    mudou = []
    for c in conds:
        outras = ''.join(f'<li><a href="/condicoes/{o["slug"]}/"><strong>{e(o["nome"])}</strong></a></li>' for o in conds if o is not c and o.get('grupo', 'mao') == c.get('grupo', 'mao'))
        pag = pagina_condicao(c, posts, t).replace('{OUTRAS}', outras)
        if gravar(os.path.join(SITE, 'condicoes', c['slug'], 'index.html'), pag):
            mudou.append(c['slug'])
    for nome, f in [('condicoes', lambda: gravar(os.path.join(SITE, 'condicoes', 'index.html'), pagina_lista(conds, t))),
                    ('primeira-consulta', lambda: gravar(os.path.join(SITE, 'primeira-consulta', 'index.html'), pagina_primeira(t))),
                    ('cirurgia-da-mao', lambda: ligar_area(conds)), ('home', ligar_home), ('artigos', lambda: ligar_artigos(conds)), ('sitemap', lambda: ligar_sitemap(conds)), ('llms', lambda: ligar_llms(conds))]:
        if f():
            mudou.append(nome)
    print(json.dumps({'alterados': mudou}, ensure_ascii=False))


if __name__ == '__main__':
    main()
