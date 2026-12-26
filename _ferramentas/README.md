# Ferramentas do site (não são publicadas)

O GitHub Pages ignora pastas que começam com `_`, então nada daqui aparece no site.

| Arquivo | Para que serve |
|---|---|
| `build.py` | Rode depois de qualquer mudança e antes de publicar. Copia o `dicionario.py` para o site, preenche o SEO, gera `en/`, `es/` e o `sitemap.xml`. |
| `dicionario.py` | Todas as frases do site em português, inglês e espanhol. Frase nova vai antes da linha `# dynamic`. |
| `termos.py` | Gera a página de termos de uso e privacidade (`termos/`) nos três idiomas. |
| `cartao.py` | Gera as imagens que aparecem ao compartilhar o link (`img/cartao-*.jpg`) e os ícones do site. |
| `checkup.py` | O geralzão: confere páginas, links, doação, celular, idiomas e testa cada ferramenta. `--site ..` testa a pasta antes de publicar; `--rapido` pula vídeo e áudio. |

Fonte única do site: o `index.html` da raiz. O contador de visitas é sempre simulado nos testes.
