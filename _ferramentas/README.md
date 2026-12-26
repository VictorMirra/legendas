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

## Endereço

O site atende em https://tradutordelegendas.com.br/ (Registro.br, renovar todo dia 26/12). O arquivo `CNAME` liga o domínio ao GitHub Pages: não apague. No Registro.br, a zona DNS tem 4 registros A (185.199.108.153 a 185.199.111.153), 4 AAAA (2606:50c0:8000::153 a 8003::153) e o CNAME `www` para `victormirra.github.io`. O endereço antigo (victormirra.github.io/legendas) redireciona para o novo.

O arquivo `google546f424ea41d18e2.html` prova ao Google Search Console que o site é seu: não apague.
