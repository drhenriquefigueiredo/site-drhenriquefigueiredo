#!/usr/bin/env python3
"""Quatro famílias de capa do Instagram (1080x1350), uma para cada tipo de post, para o feed não repetir.

  educativo  carrosséis: fundo azul-marinho cheio, número grande em dourado quando houver ("5 sinais"),
             título em branco
  pergunta   "pergunta do consultório": foto em tela cheia escurecida, pergunta grande entre aspas
  mito       "mito ou verdade": capa dividida, faixa dourada com MITO OU VERDADE? em letra grossa e a frase
             do mito embaixo, no azul
  dica       artigos do blog e dicas: fundo creme, foto num círculo grande no alto, texto alinhado embaixo

  destaque  padrão dos destaques do Instagram (05/12/2026): foto (de preferência gerada no ChatGPT pelo Dr. Henrique)
             em cima, escurecida em azul-marinho e dourado, que se funde no azul; título grande dourado em Cinzel,
             subtítulo branco e divisor dourado. Só com foto; usada quando o pedido traz "familia": "destaque".

Todas mantêm o monograma, o nome e o CRM/RQE no rodapé (CFM) e a paleta da marca.
Escolha automática (familia_de): carrossel -> educativo; "mito" no título -> mito; número no título ("3 ajustes")
-> educativo; post com pergunta e foto -> pergunta; o resto -> dica (sem foto: educativo). O campo "familia" no pedido manda.
"""
import os, re
from PIL import Image, ImageDraw
import modelos as M
from modelos import F, NAVY, GOLD, GOLD_SOFT, GOLD_DARK, WHITE, CREAM, INK, MUTED, nfc

FAMILIAS = ('educativo', 'pergunta', 'mito', 'dica', 'destaque')
W, H, X = 1080, 1350, 84
LARG = W - 2 * X


def familia_de(tipo, titulo, tem_foto, pedido=None):
    f = (pedido or '').strip().lower()
    if f in FAMILIAS:
        return f if (f not in ('pergunta', 'dica', 'destaque') or tem_foto) else 'educativo'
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


def _ouro(base, txt, font, y):
    """Texto centralizado em dourado metálico (degradê vertical) com leve sombra."""
    from PIL import ImageFilter
    d = ImageDraw.Draw(base)
    bb = d.textbbox((0, 0), txt, font=font)
    w, h = bb[2] - bb[0], bb[3] - bb[1]
    px, py = int((W - w) / 2 - bb[0]), y - bb[1]
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).text((px, py), txt, font=font, fill=255)
    gr = Image.new('RGB', (W, H))
    gd = ImageDraw.Draw(gr)
    for yy in range(y, y + h + 2):
        t = (yy - y) / max(h, 1)
        c = tuple(int((244, 206, 140)[i] * (1 - t) + (170, 118, 52)[i] * t) for i in range(3))
        gd.line((0, yy, W, yy), fill=c)
    sombra = m.filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.6))
    base.paste((0, 0, 0), (0, 0), sombra)
    base.paste(gr, (0, 0), m)
    return y + h


def _grade_azul(im):
    from PIL import ImageEnhance
    im = ImageEnhance.Brightness(ImageEnhance.Color(im).enhance(0.8)).enhance(0.7)
    g = im.convert('L')
    tinta = Image.merge('RGB', [g.point(lambda v: int(v * 0.55 + v * v / 255 * 0.55)),
                                g.point(lambda v: int(v * 0.6 + v * v / 255 * 0.42)),
                                g.point(lambda v: int(v * 0.85 + 18))])
    return Image.blend(im, tinta, 0.45)


def destaque(foto, tema, gancho, apoio, total=None, centro=(0.5, 0.4)):
    base = Image.new('RGB', (W, H), NAVY)
    alt = 860
    base.paste(_grade_azul(M.cobrir(foto, W, alt, centro)), (0, 0))
    fade = Image.new('L', (W, H), 0)
    fd = ImageDraw.Draw(fade)
    for y in range(470, H):
        fd.line((0, y, W, y), fill=255 if y >= 820 else int(255 * ((y - 470) / 350) ** 1.3))
    base.paste(NAVY, (0, 0), fade)
    d = ImageDraw.Draw(base)
    M.rotulo(d, X, 70, tema, GOLD)
    fundo = _rodape_e_setas(base, d, True, total)
    titulo = nfc(gancho).upper()
    for t in (190, 160, 136, 118, 104, 92, 82, 74, 66):
        fg = F('Cinzel.ttf', t)
        linhas = [' '.join(w for w, _ in l) for l in M.quebrar(d, titulo, fg, W - 2 * 70)]
        if len(linhas) <= 2 and all(d.textlength(l, font=fg) <= W - 140 for l in linhas):
            break
    fs = F('EBGaramond-SemiBold.ttf', 50)
    la = [' '.join(w for w, _ in l) for l in M.apoio_linhas(d, (apoio or '').upper(), fs, W - 2 * X, 2)] if apoio else []
    alto = len(linhas) * int(fg.size * 1.02) + (40 + len(la) * 60 if la else 0) + 90
    y = max(560, fundo - 150 - alto)
    for l in linhas:
        _ouro(base, l, fg, y)
        y += int(fg.size * 1.02)
    d = ImageDraw.Draw(base)
    y += 30
    for l in la:
        d.text(((W - d.textlength(l, font=fs)) / 2, y), l, font=fs, fill=WHITE)
        y += 60
    y += 26
    for x in range(W // 2 - 200, W // 2 + 200):
        a = 1 - abs(x - W // 2) / 200
        c = tuple(int(NAVY[i] * (1 - a) + GOLD[i] * a) for i in range(3))
        d.point((x, y), fill=c)
    d.ellipse([W // 2 - 5, y - 5, W // 2 + 5, y + 5], fill=GOLD_SOFT)
    fr = F('Manrope-SemiBold.ttf', 30)
    txt = 'A resposta está na legenda' if 'mito' in (titulo + ' ' + (apoio or '')).lower() else 'Entenda na legenda'
    d.text(((W - d.textlength(txt, font=fr)) / 2, y + 26), txt, font=fr, fill=GOLD_SOFT)
    return base


DESENHO = {'educativo': educativo, 'pergunta': pergunta, 'mito': mito, 'dica': dica, 'destaque': destaque}


def capa(familia, foto, tema, titulo, gancho=None, apoio=None, total=None, centro=(0.5, 0.4)):
    g, a = M.dividir(titulo, gancho, apoio)
    return DESENHO[familia](foto, tema, g, a, total, centro)
