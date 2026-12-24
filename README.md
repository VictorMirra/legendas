# Tradutor de Legendas

Site gratuito para traduzir e editar arquivos de legenda direto no navegador.

- Formatos: SRT, VTT, ASS, SSA, SBV, SUB (SubViewer e MicroDVD) e STL (Spruce)
- Mais de 130 idiomas, vários arquivos e vários idiomas de uma vez
- Tradução de frases inteiras: falas que continuam a mesma frase são traduzidas juntas e divididas de volta, com conferência automática e marcação no editor do que vale revisar
- Lista de nomes que não devem ser traduzidos (ou com tradução fixa, como Old Man = Velho)
- Editor com ajuste de texto e tempos, sincronização de todas as falas, incluir e excluir falas
- Assistir com o vídeo do próprio computador para sincronizar vendo a cena
- Faixa para cobrir legenda gravada no vídeo (.ass) e cor da letra (SRT, VTT e ASS)
- Site em português, inglês e espanhol
- Tutoriais em vídeo (pasta `tutoriais/`): 4 recursos, em português, inglês e espanhol, nas versões vertical e horizontal
- Gerar legenda pelo áudio (em testes): Whisper rodando no navegador com Transformers.js
- Ler legenda gravada no vídeo: direto do arquivo de vídeo ou das imagens do VideoSubFinder (OCR com Tesseract.js, no navegador)
- Tudo roda no navegador: o arquivo não é enviado para nenhum servidor, só o texto das falas vai para o tradutor

## Uso permitido

Esta é uma ferramenta. O site não oferece, não hospeda e não indica filmes, séries, vídeos ou legendas de terceiros, e não retira proteção de arquivos. Use com material seu, de licença livre ou que você tem direito de usar. Regras completas em [Termos de uso e privacidade](https://victormirra.github.io/legendas/termos/).

É dono de direitos autorais e encontrou um problema no site? [Avise por aqui](https://github.com/VictorMirra/legendas/issues).

O site inteiro está em `index.html`. Para trocar a chave Pix da seção de doação, edite a linha `const PIX={...}` no fim do arquivo.

## Meta do mês

A barra da meta na faixa de doação lê o arquivo `meta.json`:

```json
{"mes":"2026-12","meta":40,"arrecadado":0}
```

- `mes`: o mês da meta, no formato AAAA-MM. Quando o mês vira, a barra volta a zero sozinha até o arquivo ser atualizado.
- `meta`: o valor da meta, em reais.
- `arrecadado`: quanto já entrou no mês, em reais (use ponto para centavos, como 12.5).
