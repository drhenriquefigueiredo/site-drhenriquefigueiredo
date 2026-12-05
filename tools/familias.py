#!/usr/bin/env python3
"""Quatro famílias de capa do Instagram (1080x1350), uma para cada tipo de post, para o feed não repetir.

  educativo  carrosséis: fundo azul-marinho cheio, número grande em dourado quando houver ("5 sinais"),
             título em branco
  pergunta   "pergunta do consultório": foto em tela cheia escurecida, pergunta grande entre aspas
  mito       "mito ou verdade": capa dividida, faixa dourada com MITO OU VERDADE? em letra grossa e a frase
             do mito embaixo, no azul
  dica       artigos do blog e dicas: fundo creme, foto num círculo grande no alto, texto alinhado embaixo

Todas mantêm o monograma, o nome e o CRM/RQE no rodapé (CFM) e a paleta da marca.
Escolha automática (familia_de): carrossel -> educativo; "mito" no título -> mito; número no título ("3 ajustes")
-> educativo; post com pergunta e foto -> pergunta; o resto -> dica (sem foto: educativo). O campo "familia" no pedido manda.
"""
import os, re
from PIL import Image, ImageDraw
import modelos as M
from modelos import F, NAVY, GOLD, GOLD_SOFT, GOLD_DARK, WHITE, CREAM, INK, MUTED, nfc

FAMILIAS = ('educativo', 'pergunta', 'mito', 'dica')
W, H, X = 1080, 1350, 84
LARG = W - 2 * X


def familia_de(tipo, titulo, tem_foto, pedido=None):
    f = (pedido or '').strip().lower()
    if f in FAMILIAS:
        return f if (f not in ('pergunta', 'dica') or tem_foto) else 'educativo'
    t = nfc(titulo).lower()
    if tipo == 'carrossel':
        return 'educativo'
    if 'mito' in t:
        return 'mito'
    g, a = M.dividir(titulo)
    if _numero(g, a)[0]:
        return 'educativo'
    if tipo == 'post' and '?' in t and tem_foto:
        return 'pergunta'
    return 'dica' if tem_foto else 'educativo'


def _numero(gancho, apoio):
    """'5 sinais para procurar avaliação' -> ('5', 'sinais para procurar avaliação')."""
    for txt in (apoio, gancho):
        m = re.match(r'^\s*(\d{1,2})\s+(.+)$', nfc(txt))
        if m:
            return m.group(1), m.group(2), txt is apoio
    return None, None, False


def _rodape_e_setas(base, d, escuro, total):
    fundo = H - 92 - (70 if total else 0)
    M.rodape(base, d, X, fundo, escuro)
    if total:
        fa = F('Manrope-SemiBold.ttf', 24)
        seta = 'Arraste para o lado  »'
        d.text((W - X - d.textlength(seta, font=fa), fundo - 50), seta, font=fa, fill=GOLD_SOFT if escuro else GOLD_DARK)
        M.pontos(d, W, H - 62, total, 0, escuro)
    return fundo


def educativo(foto, tema, gancho, apoio, total=None, centro=(0.5, 0.4)):
    base = Image.new('RGB', (W, H), NAVY)
    d = ImageDraw.Draw(base)
    # arco dourado fino, decorativo, saindo pelo canto
    d.ellipse([W - 430, -330, W + 330, 430], outline=(60, 76, 104), width=3)
    d.ellipse([W - 360, -260, W + 260, 360], outline=(44, 60, 90), width=2)
    fundo = _rodape_e_setas(base, d, True, total)
    M.rotulo(d, X, 120, tema, GOLD)
    num, resto, no_apoio = _numero(gancho, apoio)
    y = 250
    if num:
        fn = F('EBGaramond-SemiBold.ttf', 400)
        d.text((X - 12, y - 120), num, font=fn, fill=GOLD)
        y += 300
        titulo = gancho if no_apoio else resto
        sub = resto if no_apoio else apoio
        sub = sub[:1].upper() + sub[1:] if sub else sub
    else:
        titulo, sub = gancho, apoio
    fg, lg = M.caber(d, titulo, 'EBGaramond-SemiBold.ttf', [118, 108, 98, 90, 82, 74], LARG, 4 if not num else 3)
    fa = F('Manrope-Medium.ttf', 40)
    la = M.apoio_linhas(d, sub, fa, LARG, 3)
    bloco = M.altura(lg, fg, 1.0) + (70 + M.altura(la, fa, 1.35) if la else 0)
    if not num:
        y = 250 + max(0, (fundo - 150 - 250 - bloco) // 2)
    y = M.escrever(d, X, y, lg, fg, WHITE, GOLD_SOFT, 1.0)
    if la:
        d.line([X, y + 34, X + 64, y + 34], fill=GOLD, width=3)
        M.escrever(d, X, y + 70, la, fa, GOLD_SOFT, None, 1.35)
    return base


def pergunta(foto, tema, gancho, apoio, total=None, centro=(0.5, 0.4)):
    if apoio and 'pergunta do consult' in nfc(apoio).lower():
        apoio = None  # já está no rótulo
    base = M.cobrir(foto, W, H, centro)
    veu = Image.new('L', (1, H))
    for yy in range(H):  # escurece a foto inteira, mais forte embaixo
        veu.putpixel((0, yy), int(150 + 95 * (yy / H) ** 1.5))
    base = Image.composite(Image.new('RGB', (W, H), NAVY), base, veu.resize((W, H)))
    d = ImageDraw.Draw(base)
    fundo = _rodape_e_setas(base, d, True, total)
    M.rotulo(d, X, 120, 'Pergunta do consultório', GOLD)
    q = nfc(gancho)
    fg, lg = M.caber(d, q, 'EBGaramond-SemiBold.ttf', [120, 110, 100, 92, 84, 76], LARG - 20, 4)
    fa = F('Manrope-Medium.ttf', 38)
    la = M.apoio_linhas(d, apoio, fa, LARG, 2)
    bloco = 190 + M.altura(lg, fg, 1.02) + (50 + M.altura(la, fa, 1.35) if la else 0)
    y = max(260, (fundo - 120 + 230 - bloco) // 2)
    d.text((X - 10, y - 40), '“', font=F('EBGaramond-SemiBold.ttf', 300), fill=GOLD)
    y = M.escrever(d, X, y + 190, lg, fg, WHITE, GOLD_SOFT, 1.02)
    if la:
        M.escrever(d, X, y + 50, la, fa, GOLD_SOFT, None, 1.35)
    return base


def mito(foto, tema, gancho, apoio, total=None, centro=(0.5, 0.4)):
    base = Image.new('RGB', (W, H), NAVY)
    d = ImageDraw.Draw(base)
    faixa = 560
    d.rectangle([0, 0, W, faixa], fill=GOLD)
    fm = F('Manrope-Bold.ttf', 168)
    d.text((X - 6, 150), 'MITO OU', font=fm, fill=NAVY)
    d.text((X - 6, 330), 'VERDADE?', font=fm, fill=NAVY)
    M.rotulo(d, X, 76, tema, NAVY)
    fundo = _rodape_e_setas(base, d, True, total)
    frase = re.sub(r'\s*[-–—:]?\s*mito ou verdade\??\s*$', '', nfc(gancho + (' ' + apoio if apoio and 'mito' in apoio.lower() else '')), flags=re.I)
    frase = frase.strip() or nfc(gancho)
    ff, lf = M.caber(d, '“' + frase + '”', 'Manrope-Bold.ttf', [96, 88, 80, 72, 64, 58], LARG, 4)
    fr = F('Manrope-SemiBold.ttf', 34)
    espaco = fundo - 140 - (faixa + 80)
    bloco = M.altura(lf, ff, 1.16) + 90
    y = faixa + 80 + max(0, (espaco - bloco) // 2)
    y = M.escrever(d, X, y, lf, ff, WHITE, GOLD_SOFT, 1.16)
    d.line([X, y + 34, X + 64, y + 34], fill=GOLD, width=3)
    d.text((X, y + 56), 'A resposta está na legenda', font=fr, fill=GOLD_SOFT)
    return base


def dica(foto, tema, gancho, apoio, total=None, centro=(0.5, 0.4)):
    base = Image.new('RGB', (W, H), CREAM)
    diam = 780
    circ = M.cobrir(foto, diam, diam, centro)
    masc = Image.new('L', (diam * 2, diam * 2), 0)
    ImageDraw.Draw(masc).ellipse([0, 0, diam * 2 - 1, diam * 2 - 1], fill=255)
    masc = masc.resize((diam, diam), Image.LANCZOS)
    cx, cy = W - diam + 150, -120
    base.paste(circ, (cx, cy), masc)
    d = ImageDraw.Draw(base)
    d.ellipse([cx - 24, cy - 24, cx + diam + 24, cy + diam + 24], outline=GOLD, width=3)
    fundo = _rodape_e_setas(base, d, False, total)
    M.rotulo(d, X, 120, tema, GOLD_DARK)
    topo, piso = cy + diam + 60, fundo - 130
    fa = F('Manrope-Medium.ttf', 40)
    la = M.apoio_linhas(d, apoio, fa, LARG, 2)
    for t in [132, 120, 110, 100, 92, 84, 76, 68, 62]:
        fg = F('EBGaramond-SemiBold.ttf', t)
        lg = M.quebrar(d, gancho, fg, LARG)
        if len(lg) > 3 or M.larga_demais(d, lg, fg, LARG):
            continue
        bloco = M.altura(lg, fg, 1.0) + (60 + M.altura(la, fa, 1.35) if la else 0)
        if bloco <= piso - topo:
            break
        if la and M.altura(lg, fg, 1.0) <= piso - topo and t <= 92:
            la, bloco = [], M.altura(lg, fg, 1.0)
            break
    y = max(topo, piso - bloco)
    y = M.escrever(d, X, y, lg, fg, NAVY, GOLD_DARK, 1.0)
    if la:
        d.line([X, y + 26, X + 64, y + 26], fill=GOLD, width=3)
        M.escrever(d, X, y + 60, la, fa, INK, None, 1.35)
    return base


DESENHO = {'educativo': educativo, 'pergunta': pergunta, 'mito': mito, 'dica': dica}


def capa(familia, foto, tema, titulo, gancho=None, apoio=None, total=None, centro=(0.5, 0.4)):
    g, a = M.dividir(titulo, gancho, apoio)
    return DESENHO[familia](foto, tema, g, a, total, centro)
