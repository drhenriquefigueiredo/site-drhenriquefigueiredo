#!/usr/bin/env python3
"""Publica no Instagram, pela API oficial e gratuita da Meta, os conteúdos da semana aprovados pelo Dr. Henrique.

Fluxo (decisão dele em 06/12/2026): o ChatGPT entrega no domingo às 17h 2 posts estáticos e 1 Reel; o Claude confere
às 17h01, apresenta tudo e, com o OK dele, grava cada item em content/redes/agendados/<AAAA-MM-DD>-<id>.json:
  {"id", "quando": "AAAA-MM-DDTHH:MM" (horário de Brasília), "tipo": "foto" | "reel" | "carrossel" | "story",
   "midia": "content/redes/midia/<arquivo>.jpg|.mp4" (no carrossel, a 1ª imagem),
   "midias": ["content/redes/midia/<data>-car-01.jpg", ...] (só carrossel, 2 a 10 imagens JPEG, na ordem),
   "capa": "content/redes/midia/<capa>.jpg" (só reel),
   "legenda", "facebook": "<id do agendamento no Metricool>" (opcional, só registro)}
Horários desde 21/12/2026 (seguidores online no Metricool): post 1 segunda 19h, story terça 18h, Reel quarta 18h,
story sexta 19h, post 2 (carrossel) domingo 20h. O horário de cada item vem do campo "quando"; este script não fixa dias.

Este script roda pelo workflow "Publicar agendados" perto desses horários. Publica cada item cujo horário já chegou
(até 12 minutos antes) e que ainda não está no Instagram, e registra em content/redes/agendados_publicados.json.
O Facebook recebe o mesmo conteúdo pelo Metricool (plano gratuito; cada rede conta 1 dos 20 posts do mês).
Antes de publicar confere no perfil se já existe um post com a mesma legenda (nunca duplica).
Item com mais de 4 horas de atraso não é publicado sozinho: vira alerta (content/redes/alertas.json).
Falha na publicação = execução com erro = e-mail do GitHub.

Reel: envio direto do arquivo (upload resumível da API do Instagram); se falhar, tenta pelo link do GitHub.
Uso: python3 tools/agendados.py [--teste]   (--teste mostra o que sairia agora, sem publicar)
"""
import datetime as dt, glob, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from zoneinfo import ZoneInfo

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
PASTA = os.path.join(RAIZ, 'content', 'redes', 'agendados')
FEITOS = os.path.join(RAIZ, 'content', 'redes', 'agendados_publicados.json')
ALERTAS = os.path.join(RAIZ, 'content', 'redes', 'alertas.json')
API_VER = 'v21.0'
API = f'https://graph.facebook.com/{API_VER}'
RAW = 'https://raw.githubusercontent.com/drhenriquefigueiredo/site-drhenriquefigueiredo/main/'
FUSO = ZoneInfo('America/Sao_Paulo')
ANTES = dt.timedelta(minutes=12)
ATRASO_MAX = dt.timedelta(hours=4)


def assinatura(txt):
    return ' '.join(re.sub(r'[^\w ]', ' ', (txt or '').lower()).split()[:8])


def chamar(caminho, dados):
    corpo = urllib.parse.urlencode(dados).encode()
    with urllib.request.urlopen(urllib.request.Request(f'{API}/{caminho}', data=corpo), timeout=180) as r:
        return json.load(r)


def ler(caminho, campos, token):
    q = urllib.parse.urlencode({'fields': campos, 'access_token': token})
    with urllib.request.urlopen(f'{API}/{caminho}?{q}', timeout=60) as r:
        return json.load(r)


def esperar(cid, token, vezes=60, pausa=10):
    for _ in range(vezes):
        st = ler(cid, 'status_code,status', token)
        if st.get('status_code') == 'FINISHED':
            return
        if st.get('status_code') == 'ERROR':
            raise RuntimeError(f'o Instagram recusou a mídia: {st.get("status")}')
        time.sleep(pausa)
    raise RuntimeError('o Instagram não terminou de processar a mídia a tempo')


def ja_no_instagram(uid, token, legenda):
    """True se algum post recente do perfil (feed ou Reel) começa com as mesmas palavras desta legenda."""
    q = urllib.parse.urlencode({'fields': 'caption,timestamp', 'limit': 15, 'access_token': token})
    with urllib.request.urlopen(f'{API}/{uid}/media?{q}', timeout=60) as r:
        return any(assinatura(m.get('caption')) == assinatura(legenda) for m in json.load(r).get('data', []))


def publicar_foto(uid, token, item):
    cid = chamar(f'{uid}/media', {'image_url': RAW + item['midia'], 'caption': item['legenda'],
                                  'access_token': token})['id']
    esperar(cid, token, 30, 6)
    return chamar(f'{uid}/media_publish', {'creation_id': cid, 'access_token': token})['id']


def publicar_carrossel(uid, token, item):
    """Carrossel de 2 a 10 imagens (decisão de 09/12/2026: 1 dos 2 posts da semana vira carrossel)."""
    midias = item.get('midias') or []
    if not 2 <= len(midias) <= 10:
        raise RuntimeError(f'carrossel precisa de 2 a 10 imagens (recebeu {len(midias)})')
    filhos = []
    for m in midias:
        cid = chamar(f'{uid}/media', {'image_url': RAW + m, 'is_carousel_item': 'true', 'access_token': token})['id']
        esperar(cid, token, 30, 6)
        filhos.append(cid)
    cid = chamar(f'{uid}/media', {'media_type': 'CAROUSEL', 'children': ','.join(filhos),
                                  'caption': item['legenda'], 'access_token': token})['id']
    esperar(cid, token, 30, 6)
    return chamar(f'{uid}/media_publish', {'creation_id': cid, 'access_token': token})['id']


def publicar_story(uid, token, item):
    """Story de imagem 1080x1920 (decisão de 09/12/2026: 2 por semana; desde 21/12/2026 terça 18h e sexta 19h).
    A API não coloca figurinha de enquete: a arte já traz a pergunta e o convite para responder por mensagem."""
    cid = chamar(f'{uid}/media', {'image_url': RAW + item['midia'], 'media_type': 'STORIES', 'access_token': token})['id']
    esperar(cid, token, 30, 6)
    return chamar(f'{uid}/media_publish', {'creation_id': cid, 'access_token': token})['id']


def publicar_reel(uid, token, item):
    base = {'media_type': 'REELS', 'caption': item['legenda'], 'share_to_feed': 'true', 'access_token': token}
    if item.get('capa'):
        base['cover_url'] = RAW + item['capa']
    arq = os.path.join(RAIZ, item['midia'])
    try:  # envio direto do arquivo, sem depender de link público
        cid = chamar(f'{uid}/media', dict(base, upload_type='resumable'))['id']
        tam = os.path.getsize(arq)
        req = urllib.request.Request(f'https://rupload.facebook.com/ig-api-upload/{API_VER}/{cid}',
                                     data=open(arq, 'rb').read(), method='POST',
                                     headers={'Authorization': f'OAuth {token}', 'offset': '0', 'file_size': str(tam)})
        with urllib.request.urlopen(req, timeout=600) as r:
            json.load(r)
    except (urllib.error.HTTPError, urllib.error.URLError) as e:
        print(f'Reel: envio direto falhou ({getattr(e, "code", e)}); tento pelo link do GitHub.')
        cid = chamar(f'{uid}/media', dict(base, video_url=RAW + item['midia']))['id']
    esperar(cid, token)
    return chamar(f'{uid}/media_publish', {'creation_id': cid, 'access_token': token})['id']


def itens():
    out = []
    for f in sorted(glob.glob(os.path.join(PASTA, '*.json'))):
        it = json.load(open(f, encoding='utf-8'))
        if it.get('id') and it.get('quando') and it.get('midia') and (it.get('legenda') or it.get('tipo') == 'story') and it.get('tipo') in ('foto', 'reel', 'carrossel', 'story'):
            it['_quando'] = dt.datetime.fromisoformat(it['quando']).replace(tzinfo=FUSO)
            out.append(it)
        else:
            print(f'Agendados: {os.path.basename(f)} incompleto (precisa de id, quando, tipo, midia, legenda); ignorado.')
    return out


def alertar(texto, agora):
    lista = json.load(open(ALERTAS, encoding='utf-8')) if os.path.exists(ALERTAS) else []
    lista.insert(0, {'quando': agora.isoformat(timespec='minutes'), 'alerta': texto})
    json.dump(lista[:30], open(ALERTAS, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('ALERTA: ' + texto)


def main():
    teste = '--teste' in sys.argv
    agora = dt.datetime.now(FUSO)
    if '--agora' in sys.argv:
        agora = dt.datetime.fromisoformat(sys.argv[sys.argv.index('--agora') + 1]).replace(tzinfo=FUSO)
    feitos = json.load(open(FEITOS, encoding='utf-8')) if os.path.exists(FEITOS) else {}
    vez = [it for it in itens() if it['id'] not in feitos and it['_quando'] - ANTES <= agora]
    if teste:
        for it in itens():
            situ = 'feito' if it['id'] in feitos else ('AGORA' if it in vez else 'aguardando')
            print(f"{it['quando']}  {it['tipo']:5}  {it['id']}  -> {situ}")
        return
    uid, token = os.environ.get('IG_USER_ID'), os.environ.get('IG_TOKEN')
    if not (uid and token):
        print('Agendados: segredos IG_USER_ID/IG_TOKEN ausentes; nada a fazer.')
        return
    lanc = json.load(open(os.path.join(RAIZ, 'content', 'lancamento.json'), encoding='utf-8'))
    if not lanc.get('iniciado'):
        print('Agendados: modo de preparação (content/lancamento.json); nada é publicado.')
        return
    falhou = False
    for it in vez:
        nome = f"{it['tipo']} {it['id']} ({it['_quando']:%d/%m %H:%M})"
        try:
            if it['tipo'] != 'story' and ja_no_instagram(uid, token, it['legenda']):
                feitos[it['id']] = {'publicado': None, 'obs': 'já estava no Instagram'}
                print(f'Agendados: {nome} já está no Instagram.')
                continue
            if agora - it['_quando'] > ATRASO_MAX:
                feitos[it['id']] = {'publicado': None, 'obs': 'não publicado: passou do horário'}
                alertar(f'O {nome} não saiu no horário e não publiquei com mais de 4 h de atraso. Me peça para remarcar.', agora)
                continue
            mid = {'reel': publicar_reel, 'carrossel': publicar_carrossel, 'story': publicar_story}.get(it['tipo'], publicar_foto)(uid, token, it)
            feitos[it['id']] = {'publicado': dt.datetime.now(FUSO).isoformat(timespec='minutes'), 'ig_media_id': mid}
            print(f'Agendados: publicado {nome} (mídia {mid}).')
        except Exception as e:  # registra e segue para o próximo item
            corpo = e.read()[:300] if isinstance(e, urllib.error.HTTPError) else ''
            print(f'Agendados: falha em {nome}: {e} {corpo!r}')
            if agora - it['_quando'] > dt.timedelta(hours=2):
                alertar(f'O {nome} não foi publicado no Instagram (erro: {e}).', agora)
            falhou = True
    json.dump(feitos, open(FEITOS, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if falhou:
        sys.exit(1)


if __name__ == '__main__':
    main()
