# Site do Dr. Henrique Figueiredo

## Publicação do site

- `site/` — arquivos do site institucional e do blog.
- `.github/workflows/pages.yml` — publica o site no GitHub Pages. O workflow executa `tools/pages.py`, que prepara os arquivos em `_pages/`, aplica os redirecionamentos e grava o domínio próprio.
- `tools/pages.py` — prepara a versão de publicação, incluindo `CNAME`, `.nojekyll` e páginas de redirecionamento. As regras relativas de redirecionamento são lidas de `site/netlify.toml`.
- `site/netlify.toml` — mantém regras de redirecionamento usadas pela preparação do GitHub Pages; a hospedagem atual é feita pelo GitHub Pages.

## Conteúdo e automações

- `content/posts/` — artigos do blog em JSON. São publicados os artigos com `"status": "aprovado"`, conforme a data prevista.
- `content/legacy.json` — artigos antigos usados na lista do blog e no sitemap.
- `content/calendario.json` — calendário editorial de seis meses.
- `tools/build.py` — gera páginas de artigos, a lista do blog, o sitemap, o `llms.txt` e o feed RSS.
- `tools/capa.py` — gera capas para o site, Google e Instagram com a identidade visual.
- `tools/modelos.py` — oferece três modelos de capa do Instagram (foto, claro e recorte), alternados pela data de publicação.
- `.github/workflows/threads.yml` e `tools/threads.py` — publicam diariamente no Threads o post aprovado do Instagram, com legenda adaptada ao limite da plataforma e assinatura profissional.
- `tools/semana_tiktok.py` — prepara a lista de artigos da semana para agendamento no TikTok pelo Metricool.
- `.github/workflows/publicar.yml` — executa em horários programados, após alterações nos conteúdos e quando acionado manualmente. Gera as páginas dos artigos aprovados previstas para a semana, atualiza o feed das redes e grava as alterações no repositório. A publicação do site é concluída pelo workflow do GitHub Pages.
