#!/usr/bin/env python3
"""Monta a versão do site para o GitHub Pages (pasta _pages/).

O GitHub Pages serve arquivos estáticos, sem as regras de redirecionamento do
netlify.toml. Este script copia site/ para _pages/ e recria cada redirecionamento:
- regra exata  -> página pequena em <caminho>/index.html que leva ao destino
                  (meta refresh + link canônico + location.replace)
- regra com *  -> tratada no 404.html por um script que confere o prefixo
Também grava CNAME (domínio próprio) e .nojekyll.

Uso: python3 tools/pages.py   (lê site/, escreve _pages/)
"""
import html
import json
import os
import shutil
import sys
import tomllib
import unicodedata
from urllib.parse import unquote

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIGEM = os.path.join(RAIZ, "site")
DESTINO = os.path.join(RAIZ, "_pages")
DOMINIO = "drhenriquefigueiredo.com.br"

# Atalhos que existem em materiais impressos ou mensagens, além do netlify.toml
EXTRAS = {
    "/avaliacao-hf": "https://search.google.com/local/writereview?placeid=ChIJM6rS0dTJyJQRLvmnUbMZBEU",
}

STUB = """<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8">
<title>Redirecionando…</title>
<meta name="robots" content="noindex">
<link rel="canonical" href="{abs}">
<meta http-equiv="refresh" content="0; url={url}">
<script>location.replace({js});</script>
</head><body><p>Esta página mudou de endereço: <a href="{url}">{url}</a></p></body></html>
"""


def destino_absoluto(to):
    return to if to.startswith("http") else f"https://{DOMINIO}{to}"


def grava_stub(caminho, to):
    rel = caminho.strip("/")
    if not rel:
        return False
    pasta = os.path.join(DESTINO, *rel.split("/"))
    alvo = os.path.join(pasta, "index.html")
    if os.path.exists(alvo):  # nunca sobrescreve página real
        return False
    os.makedirs(pasta, exist_ok=True)
    url = html.escape(to, quote=True)
    with open(alvo, "w", encoding="utf-8") as f:
        f.write(STUB.format(url=url, abs=html.escape(destino_absoluto(to), quote=True), js=json.dumps(to)))
    return True


def variantes(caminho):
    """O mesmo caminho como vem no netlify.toml, decodificado e normalizado (NFC/NFD)."""
    vistos = []
    for c in (caminho, unquote(caminho)):
        for forma in ("NFC", "NFD"):
            v = unicodedata.normalize(forma, c)
            if v not in vistos:
                vistos.append(v)
    return [v for v in vistos if "%" not in v]


def main():
    if os.path.exists(DESTINO):
        shutil.rmtree(DESTINO)
    shutil.copytree(ORIGEM, DESTINO, ignore=shutil.ignore_patterns("netlify.toml"))

    with open(os.path.join(ORIGEM, "netlify.toml"), "rb") as f:
        regras = tomllib.load(f).get("redirects", [])

    exatas, prefixos = 0, []
    for r in regras:
        de, para = r["from"], r["to"]
        if de.startswith("http"):
            continue  # domínio antigo da Netlify: não se aplica
        if de.endswith("/*"):
            prefixos.append([unquote(de[:-1]), para])
            continue
        for v in variantes(de):
            if grava_stub(v, para):
                exatas += 1
    for de, para in EXTRAS.items():
        if grava_stub(de, para):
            exatas += 1

    # 404.html: redirecionamentos com * (prefixo mais longo primeiro)
    prefixos.sort(key=lambda p: -len(p[0]))
    script = (
        "<script>(function(){var p;try{p=decodeURIComponent(location.pathname)}catch(e){p=location.pathname}"
        f"var r={json.dumps(prefixos, ensure_ascii=False)};"
        "for(var i=0;i<r.length;i++){if(p.indexOf(r[i][0])===0){location.replace(r[i][1]);return}}})();</script>"
    )
    p404 = os.path.join(DESTINO, "404.html")
    with open(p404, encoding="utf-8") as f:
        conteudo = f.read()
    conteudo = conteudo.replace("<head>", "<head>\n" + script, 1)
    with open(p404, "w", encoding="utf-8") as f:
        f.write(conteudo)

    with open(os.path.join(DESTINO, "CNAME"), "w") as f:
        f.write(DOMINIO + "\n")
    open(os.path.join(DESTINO, ".nojekyll"), "w").close()

    print(json.dumps({"paginas_de_redirecionamento": exatas, "prefixos_no_404": len(prefixos)}))


if __name__ == "__main__":
    sys.exit(main())
