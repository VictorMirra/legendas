"""Monta o site depois de qualquer mudança (rode SEMPRE antes de publicar):
- copia as frases de dicionario.py para o bloco `const TR=` do index.html (inglês e espanhol)
- preenche o bloco <!--SEO--> do index.html (português)
- cria en/index.html e es/index.html com o texto já traduzido no HTML (para o Google)
- cria sitemap.xml
Uso: python3 _ferramentas/build.py        (de qualquer pasta; o index.html fonte é o da raiz do repositório)
Frase nova no site? Coloque em dicionario.py como ("português", "inglês", "espanhol"), antes da linha "# dynamic".
"""
import re, sys, json, html, datetime, os
from html.parser import HTMLParser
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from dicionario import TR

OUT = os.path.dirname(AQUI)
SRC = os.path.join(OUT, 'index.html')
SITE = 'https://victormirra.github.io/legendas/'
URL = {'pt': SITE, 'en': SITE + 'en/', 'es': SITE + 'es/'}
HL = {'pt': 'pt-BR', 'en': 'en', 'es': 'es'}
OGL = {'pt': 'pt_BR', 'en': 'en_US', 'es': 'es_ES'}
TITLE = {
    'pt': 'Tradutor de Legendas Online Grátis – SRT, ASS e VTT',
    'en': 'Free Online Subtitle Translator – SRT, ASS & VTT',
    'es': 'Traductor de Subtítulos Online Gratis – SRT, ASS y VTT',
}
DESC = {
    'pt': 'Traduza legendas SRT, ASS, SSA, VTT e SUB para mais de 130 idiomas, grátis e sem cadastro. Edite, sincronize com o vídeo e leia legendas gravadas na imagem.',
    'en': 'Translate SRT, ASS, SSA, VTT and SUB subtitles into 130+ languages, free and with no sign-up. Edit, sync with your video and read burned-in subtitles.',
    'es': 'Traduce subtítulos SRT, ASS, SSA, VTT y SUB a más de 130 idiomas, gratis y sin registro. Edita, sincroniza con el video y lee subtítulos incrustados.',
}
for L in TITLE:
    assert len(DESC[L]) <= 160, (L, len(DESC[L]))


# texto curto do cartão que aparece quando o link é compartilhado (a imagem é feita em cartao.py)
CARD = {'pt': ('Tradutor de Legendas', 'Traduza, sincronize e assista com legenda. Grátis e sem cadastro.', 'Cena de pôr do sol com a legenda: Traduza suas legendas'),
        'en': ('Subtitle Translator', 'Translate, sync and watch with subtitles. Free, no sign-up.', 'Sunset scene with the subtitle: Translate your subtitles'),
        'es': ('Traductor de Subtítulos', 'Traduce, sincroniza y mira con subtítulos. Gratis y sin registro.', 'Escena de atardecer con el subtítulo: Traduce tus subtítulos')}


def seo(L):
    e = lambda x: html.escape(x, quote=True)
    alts = ''.join(f'<link rel="alternate" hreflang="{HL[k]}" href="{URL[k]}">\n' for k in ('pt', 'en', 'es'))
    ld = {
        '@context': 'https://schema.org', '@type': 'WebApplication',
        'name': TITLE[L].split(' – ')[0], 'url': URL[L], 'description': DESC[L],
        'inLanguage': HL[L], 'applicationCategory': 'MultimediaApplication',
        'operatingSystem': 'Any', 'browserRequirements': 'Requires JavaScript',
        'isAccessibleForFree': True,
        'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'BRL'},
    }
    return ('<!--SEO--><title>' + e(TITLE[L]) + '</title>\n'
            f'<meta name="description" content="{e(DESC[L])}">\n'
            '<meta name="google-site-verification" content="PrS8XFsDpV5-z1FCHYjRgDQt3UW2W8mordO0J8U9NqQ">\n'
            f'<link rel="canonical" href="{URL[L]}">\n' + alts +
            f'<link rel="alternate" hreflang="x-default" href="{URL["en"]}">\n'
            '<meta property="og:type" content="website">\n'
            '<meta property="og:site_name" content="Tradutor de Legendas">\n'
            f'<meta property="og:title" content="{e(CARD[L][0])}">\n'
            f'<meta property="og:description" content="{e(CARD[L][1])}">\n'
            f'<meta property="og:url" content="{URL[L]}">\n'
            f'<meta property="og:locale" content="{OGL[L]}">\n'
            f'<meta property="og:image" content="{SITE}img/cartao-{L}.jpg">\n'
            '<meta property="og:image:type" content="image/jpeg">\n<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n'
            f'<meta property="og:image:alt" content="{e(CARD[L][2])}">\n'
            '<meta name="twitter:card" content="summary_large_image">\n'
            '<meta name="theme-color" content="#09090b">\n'
            f'<link rel="icon" href="{SITE}img/icone.svg" type="image/svg+xml">\n<link rel="icon" href="{SITE}img/icone-48.png" sizes="48x48" type="image/png">\n<link rel="apple-touch-icon" href="{SITE}img/icone-180.png">\n'
            '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + '</script><!--/SEO-->')


def set_seo(s, L):
    i = s.index('<!--SEO-->'); j = s.index('<!--/SEO-->') + len('<!--/SEO-->')
    return s[:i] + seo(L) + s[j:]


VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'source', 'track', 'wbr'}
ATTRS = ('placeholder', 'aria-label', 'title', 'data-l')
norm = lambda x: re.sub(r'\s+', ' ', x).strip()


def prerender(s, L):
    idx = {'en': 1, 'es': 2}[L]
    D = {p: r[idx] for r in TR for p in [r[0]]}
    REV = {}
    for r in TR:
        REV.setdefault(r[idx], r[0])
    lines = s.split('\n'); starts = [0]
    for ln in lines[:-1]:
        starts.append(starts[-1] + len(ln) + 1)
    off = lambda pos: starts[pos[0] - 1] + pos[1]
    edits = []; stats = {'text': 0, 'attr': 0, 'skip_ambig': 0, 'collide': []}

    def tr_ok(k):
        t = D.get(k)
        if t is None:
            return None
        if REV.get(t) != k:      # o caminho de volta não seria único: deixa em português
            stats['skip_ambig'] += 1
            return None
        return t

    class Pp(HTMLParser):
        def __init__(x):
            super().__init__(convert_charrefs=True); x.st = []

        def blocked(x):
            return any(t in ('script', 'style', 'head', 'textarea') or dyn for t, dyn in x.st)

        def attrs(x, tag, a, own_dyn):
            if x.blocked() or own_dyn:
                return
            raw = x.get_starttag_text(); st = off(x.getpos())
            assert s[st:st + len(raw)] == raw
            new = raw
            for k in ATTRS:
                m = re.search(r'(\s' + re.escape(k) + r'=")([^"]*)(")', new)
                if not m:
                    continue
                v = html.unescape(m.group(2)); t = tr_ok(norm(v))
                if t is None:
                    if norm(v) in REV and REV[norm(v)] != norm(v):
                        stats['collide'].append(v)
                    continue
                new = new[:m.start(2)] + html.escape(t, quote=True) + new[m.end(2):]
                stats['attr'] += 1
            if new != raw:
                edits.append((st, st + len(raw), new))

        def handle_starttag(x, tag, a):
            d = dict(a); dyn = 'data-dyn' in d
            x.attrs(tag, a, dyn)
            if tag not in VOID:
                x.st.append((tag, dyn))

        def handle_startendtag(x, tag, a):
            x.attrs(tag, a, 'data-dyn' in dict(a))

        def handle_endtag(x, tag):
            for i in range(len(x.st) - 1, -1, -1):
                if x.st[i][0] == tag:
                    del x.st[i:]; break

        def handle_data(x, data):
            if x.blocked():
                return
            k = norm(data)
            if not k:
                return
            st = off(x.getpos()); en = s.find('<', st)
            raw = s[st:en]
            if html.unescape(raw) != data:
                return
            t = tr_ok(k)
            if t is None:
                if k in REV and REV[k] != k:
                    stats['collide'].append(k)
                return
            m = re.match(r'^(\s*)[\s\S]*?(\s*)$', raw)
            edits.append((st, en, m.group(1) + html.escape(t, quote=False) + m.group(2)))
            stats['text'] += 1

    p = Pp(); p.feed(s); p.close()
    for a, b, n in sorted(edits, reverse=True):
        s = s[:a] + n + s[b:]
    return s, stats


def put_tr(src):
    i = src.index('const TR=['); j = src.index(';\nconst DICT=', i)
    js = json.dumps([list(x) for x in TR], ensure_ascii=False).replace('\ufffd', '\\uFFFD').replace('</', '<\\/')
    return src[:i] + 'const TR=' + js + src[j:]


def build():
    src = open(SRC, encoding='utf-8').read()
    src = put_tr(src)
    src = set_seo(src, 'pt')
    open(SRC, 'w', encoding='utf-8').write(src)
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8').write(src)
    for L in ('en', 'es'):
        s = set_seo(src, L)
        assert s.count('<html lang="pt-BR">') == 1 and s.count("const PAGE_LANG='pt';") == 1
        s = s.replace('<html lang="pt-BR">', f'<html lang="{HL[L]}">').replace("const PAGE_LANG='pt';", f"const PAGE_LANG='{L}';")
        s, st = prerender(s, L)
        print(L, {k: (v if k != 'collide' else sorted(set(v))) for k, v in st.items()})
        os.makedirs(os.path.join(OUT, L), exist_ok=True)
        open(os.path.join(OUT, L, 'index.html'), 'w', encoding='utf-8').write(s)
    today = datetime.date.today().isoformat()
    alts = ''.join(f'    <xhtml:link rel="alternate" hreflang="{HL[k]}" href="{URL[k]}"/>\n' for k in ('pt', 'en', 'es'))
    alts += f'    <xhtml:link rel="alternate" hreflang="x-default" href="{URL["en"]}"/>\n'
    sm = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
          + ''.join(f'  <url>\n    <loc>{URL[L]}</loc>\n    <lastmod>{today}</lastmod>\n{alts}  </url>\n' for L in ('pt', 'en', 'es'))
          + f'  <url>\n    <loc>{SITE}termos/</loc>\n    <lastmod>{today}</lastmod>\n  </url>\n'
          + '</urlset>\n')
    open(os.path.join(OUT, 'sitemap.xml'), 'w', encoding='utf-8').write(sm)


if __name__ == '__main__':
    build()
