#!/usr/bin/env python3
"""Amostra do estilo "moderno e futurista" (para aprovação; ainda não usado no feed)."""
import os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageChops
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import modelos as M

W, H, X = 1080, 1350, 84
INTER = '/usr/share/fonts/opentype/inter/'
MONO = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'
NAVY0, NAVY1 = (6, 12, 26), (16, 34, 66)
GOLD, GOLDL = (201, 168, 106), (232, 214, 172)
WHITE = (255, 255, 255)


def fi(nome, t):
    return ImageFont.truetype(INTER + nome, t)


def fundo_escuro():
    g = Image.new('RGB', (W, H), NAVY0)
    px = g.load()
    for y in range(H):
        for x in range(0, W, 1):
            pass
    grad = Image.linear_gradient('L').resize((W, H)).rotate(-25, expand=False)
    base = Image.composite(Image.new('RGB', (W, H), NAVY1), Image.new('RGB', (W, H), NAVY0), grad)
    # brilho dourado difuso
    glow = Image.new('L', (W, H), 0)
    ImageDraw.Draw(glow).ellipse([W - 620, -260, W + 260, 520], fill=120)
    glow = glow.filter(ImageFilter.GaussianBlur(160))
    base = Image.composite(Image.new('RGB', (W, H), (120, 96, 52)), base, glow)
    # grade fina
    d = ImageDraw.Draw(base, 'RGBA')
    for x in range(0, W, 54):
        d.line([x, 0, x, H], fill=(255, 255, 255, 10))
    for y in range(0, H, 54):
        d.line([0, y, W, y], fill=(255, 255, 255, 10))
    return base


def cantos(d, x0, y0, x1, y1, c=GOLD, n=34, w=3):
    for (a, b, sx, sy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        d.line([a, b, a + sx * n, b], fill=c, width=w)
        d.line([a, b, a, b + sy * n], fill=c, width=w)


def vidro(base, caixa, raio=36, tom=(255, 255, 255), alfa=34):
    x0, y0, x1, y1 = caixa
    recorte = base.crop(caixa).filter(ImageFilter.GaussianBlur(28))
    camada = Image.new('RGB', recorte.size, tom)
    recorte = Image.blend(recorte, camada, alfa / 255)
    m = Image.new('L', recorte.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, recorte.size[0] - 1, recorte.size[1] - 1], raio, fill=255)
    base.paste(recorte, (x0, y0), m)
    ImageDraw.Draw(base, 'RGBA').rounded_rectangle(caixa, raio, outline=(255, 255, 255, 70), width=2)


def etiqueta(d, x, y, txt, c=GOLD):
    f = ImageFont.truetype(MONO, 24)
    d.text((x, y), txt.upper(), font=f, fill=c)


def quebrar(d, t, f, larg):
    linhas, atual = [], ''
    for p in t.split():
        teste = (atual + ' ' + p).strip()
        if d.textlength(teste, font=f) <= larg:
            atual = teste
        else:
            linhas.append(atual); atual = p
    return linhas + [atual]


def rodape(base, d):
    M.rodape(base, d, X, H - 100, True)


def mito(frase, tema, n):
    base = fundo_escuro()
    d = ImageDraw.Draw(base, 'RGBA')
    etiqueta(d, X, 96, f'// {n:02d}  ·  {tema}')
    d.text((X - 6, 170), 'Mito', font=fi('InterDisplay-ExtraLight.otf', 220), fill=WHITE)
    d.text((X - 6, 390), 'ou verdade?', font=fi('InterDisplay-SemiBold.otf', 150), fill=GOLD)
    vidro(base, (X, 700, W - X, 1110))
    d = ImageDraw.Draw(base, 'RGBA')
    f = fi('InterDisplay-SemiBold.otf', 66)
    linhas = quebrar(d, '“' + frase + '”', f, W - 2 * X - 100)
    y = 760
    for l in linhas:
        d.text((X + 50, y), l, font=f, fill=WHITE); y += 82
    etiqueta(d, X + 50, 1050, '→ resposta na legenda', GOLDL)
    rodape(base, d)
    return base


def dica_foto(foto, titulo, sub, tema, n):
    im = M.cobrir(foto, W, H, (0.5, 0.45))
    g = ImageOps.grayscale(im)
    im = ImageOps.colorize(g, black=NAVY0, mid=(52, 70, 102), white=(236, 222, 196))  # duotone azul/creme
    base = im
    veu = Image.linear_gradient('L').resize((W, H))
    base = Image.composite(Image.new('RGB', (W, H), NAVY0), base, veu.point(lambda v: int(v * 0.85)))
    d = ImageDraw.Draw(base, 'RGBA')
    cantos(d, 48, 48, W - 48, H - 48, GOLD, 46, 3)
    etiqueta(d, X + 10, 110, f'// {n:02d}  ·  {tema}')
    vidro(base, (X - 20, 760, W - X + 20, 1150), alfa=26, tom=(10, 20, 40))
    d = ImageDraw.Draw(base, 'RGBA')
    f = fi('InterDisplay-SemiBold.otf', 82)
    y = 810
    for l in quebrar(d, titulo, f, W - 2 * X - 60):
        d.text((X + 20, y), l, font=f, fill=WHITE); y += 94
    d.line([X + 20, y + 20, X + 100, y + 20], fill=GOLD, width=4)
    d.text((X + 20, y + 44), sub, font=fi('InterDisplay-Light.otf', 40), fill=GOLDL)
    rodape(base, d)
    return base


def numero(num, titulo, sub, tema, n):
    base = fundo_escuro()
    d = ImageDraw.Draw(base, 'RGBA')
    etiqueta(d, X, 96, f'// {n:02d}  ·  {tema}')
    fn = fi('InterDisplay-Black.otf', 620)
    cam = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(cam).text((X - 30, 60), num, font=fn, fill=(0, 0, 0, 0), stroke_width=4, stroke_fill=GOLD + (255,))
    base = Image.alpha_composite(base.convert('RGBA'), cam).convert('RGB')
    d = ImageDraw.Draw(base, 'RGBA')
    f = fi('InterDisplay-SemiBold.otf', 96)
    y = 720
    for l in quebrar(d, titulo, f, W - 2 * X):
        d.text((X, y), l, font=f, fill=WHITE); y += 108
    d.text((X, y + 30), sub, font=fi('InterDisplay-Light.otf', 44), fill=GOLDL)
    for i in range(int(num)):  # marcadores tipo "progresso"
        d.rounded_rectangle([X + i * 70, y + 120, X + i * 70 + 54, y + 128], 4, fill=GOLD if i == 0 else (255, 255, 255, 60))
    rodape(base, d)
    return base


if __name__ == '__main__':
    C = os.path.join(os.path.dirname(__file__), '..', 'content', 'capas')
    a = mito('Se o dedo mexe, não quebrou?', 'Mão e punho', 1)
    b = dica_foto(Image.open(os.path.join(C, 'ia-contratura-de-dupuytren-os-nodulos-na-palma-que-fecham-os-dedos.jpg')).convert('RGB'),
                  'PRP no joelho: o que a ciência já mostra', 'Medicina regenerativa', 'Medicina regenerativa', 2)
    c = numero('3', 'Sinais de que a dor virou crônica', 'E quando procurar ajuda', 'Dor', 3)
    out = '/tmp/futuro'
    os.makedirs(out, exist_ok=True)
    for i, im in enumerate((a, b, c)):
        im.save(f'{out}/{i + 1}.jpg', quality=90)
    g = Image.new('RGB', (360 * 3 + 8, 450), 'white')
    for i, im in enumerate((a, b, c)):
        g.paste(im.resize((360, 450)), (i * 364, 0))
    g.save(f'{out}/grade.jpg', quality=88)
    print('ok')
