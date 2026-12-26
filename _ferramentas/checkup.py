"""Geralzão do Tradutor de Legendas: confere o site inteiro e mostra um relatório.

uso:
  python3 checkup.py                          # confere o site no ar
  python3 checkup.py --site ..                # confere a pasta do repositório (antes de publicar)
  python3 checkup.py --rapido                 # pula as partes demoradas (vídeo com legenda gravada e áudio)

Precisa de: playwright (Chrome), requests, Pillow, ffmpeg. O áudio usa o Piper se estiver instalado (senão é pulado).
O contador de visitas é SEMPRE simulado: o teste não pode somar visitas falsas no site.
Pasta "_ferramentas": o GitHub Pages não publica pastas que começam com "_".
"""
import argparse, asyncio, datetime, functools, http.server, io, json, os, re, shutil, subprocess, sys, tempfile, threading, time, unicodedata, zipfile
from urllib.parse import urljoin

AQUI = os.path.dirname(os.path.abspath(__file__))
SITE = 'https://tradutordelegendas.com.br/'
ap = argparse.ArgumentParser()
ap.add_argument('--site', default=SITE, help='endereço do site ou pasta do repositório')
ap.add_argument('--rapido', action='store_true')
ap.add_argument('--chrome', default=shutil.which('google-chrome') or shutil.which('chromium') or '')
ap.add_argument('--saida', default=os.path.join(tempfile.gettempdir(), 'checkup'))
A = ap.parse_args()
os.makedirs(A.saida, exist_ok=True)
R = []  # (ok|aviso|erro, área, detalhe)
def res(st, area, txt): R.append((st, area, txt)); print({'ok': '✅', 'aviso': '⚠️ ', 'erro': '❌'}[st], area + ':', txt, flush=True)

# ---------- onde está o site ----------
LOCAL = os.path.isdir(A.site)
if LOCAL:
    class Quieto(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    h = functools.partial(Quieto, directory=os.path.abspath(A.site))
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), h); threading.Thread(target=srv.serve_forever, daemon=True).start()
    BASE = f'http://127.0.0.1:{srv.server_address[1]}/'
else:
    BASE = A.site.rstrip('/') + '/'
PAGES = {'pt': '', 'en': 'en/', 'es': 'es/'}

import requests
S = requests.Session(); S.headers['User-Agent'] = 'Mozilla/5.0 (checkup do Tradutor de Legendas)'
def get(u, **k):
    try: return S.get(u, timeout=40, **k)
    except Exception as e: return e

# ---------- 1. arquivos, SEO, links ----------
html = {}
for L, p in PAGES.items():
    r = get(BASE + p + 'index.html?x=%d' % time.time())
    if isinstance(r, Exception) or r.status_code != 200: res('erro', 'Páginas', f'/{p} não abriu ({r})'); continue
    html[L] = r.text
if html: res('ok', 'Páginas', 'PT, EN e ES abrem' if len(html) == 3 else f'só abriram: {", ".join(html)}')
for L, s in html.items():
    falta = [n for n, rx in [('título', r'<title>[^<]{10,}</title>'), ('descrição', r'<meta name="description" content="[^"]{50,}"'),
                             ('canonical', r'<link rel="canonical" href="https://tradutordelegendas\.com\.br/'),
                             ('hreflang', r'hreflang="x-default"'), ('Search Console', r'name="google-site-verification"')] if not re.search(rx, s)]
    if falta: res('erro', 'Google (SEO)', f'{L.upper()} sem: {", ".join(falta)}')
if html and not any(a == 'Google (SEO)' for _, a, _ in R): res('ok', 'Google (SEO)', 'título, descrição, canonical, hreflang e verificação nas 3 páginas')
r = get(BASE + 'sitemap.xml')
if isinstance(r, Exception) or r.status_code != 200: res('erro', 'Sitemap', 'sitemap.xml não abriu')
else:
    n = r.text.count('<loc>'); res('ok' if n >= 3 else 'erro', 'Sitemap', f'{n} endereços')
r = get(BASE + 'meta.json?x=%d' % time.time())
try:
    M = r.json(); hoje = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))); mes = hoje.strftime('%Y-%m')
    if M.get('mes') != mes: res('aviso', 'Meta de doação', f'meta.json é de {M.get("mes")}, mas o mês agora é {mes}: a barra está zerada (R$ 0 de R$ {M.get("meta")}). Atualize mes/arrecadado.')
    else: res('ok', 'Meta de doação', f'R$ {M.get("arrecadado")} de R$ {M.get("meta")} em {mes}')
    prox = (hoje.replace(day=1) + datetime.timedelta(days=32)).replace(day=1)
    if (prox - hoje).days <= 5: res('aviso', 'Meta de doação', f'o mês vira em {(prox - hoje).days} dia(s): no dia 1º a barra volta a zero')
except Exception as e: res('erro', 'Meta de doação', f'meta.json com problema: {e}')
src = html.get('pt', '')
need = sorted(set(re.findall(r"(?:ROOT\+|['\"(])((?:ocr|vad|tutoriais)/[\w.\-]+\.(?:onnx|txt|mp4|vtt|jpg|png|webp))", src)))
need += [x for x in ['ocr/latin_rec.onnx', 'ocr/latin_dict.txt', 'vad/silero_vad.onnx'] if x not in need]
bad = []
for f in need:
    r = get(BASE + f, stream=True)
    if isinstance(r, Exception) or r.status_code != 200: bad.append(f)
    else: r.close()
res('erro' if bad else 'ok', 'Arquivos do site', f'faltando: {", ".join(bad)}' if bad else f'{len(need)} arquivos (IA de leitura, detector de fala, tutoriais) no lugar')
# bibliotecas e serviços de fora
ext = {
    'transformers.js (áudio)': re.search(r"TFV='([\d.]+)'", src) and 'https://cdn.jsdelivr.net/npm/@huggingface/transformers@%s/dist/transformers.min.js' % re.search(r"TFV='([\d.]+)'", src).group(1),
    'onnxruntime (leitura e voz)': re.search(r"ORTB='([^']+)'", src) and re.search(r"ORTB='([^']+)'", src).group(1) + 'ort.wasm.min.js',
    'IA Rápida': 'https://huggingface.co/onnx-community/whisper-base_timestamped/resolve/main/config.json',
    'IA Caprichada': 'https://huggingface.co/onnx-community/whisper-small_timestamped/resolve/main/config.json',
    'IA Máxima': 'https://huggingface.co/onnx-community/whisper-large-v3-turbo_timestamped/resolve/main/config.json',
}
for m in re.finditer(r"(https://cdn\.jsdelivr\.net/npm/@ffmpeg/core[^'\"`]*?/)(?:['\"`])", src): ext['ffmpeg.wasm (áudio de vídeo grande)'] = m.group(1) + 'ffmpeg-core.js'; break
for m in re.finditer(r"https://cdn\.jsdelivr\.net/npm/tesseract\.js@[\d.]+/dist/tesseract\.min\.js", src): ext['tesseract (leitura reserva)'] = m.group(0); break
for m in re.finditer(r"https://cdn\.jsdelivr\.net/gh/hermitdave/FrequencyWords@[^'\"`]+?/content/2018/", src): ext['dicionário de palavras'] = m.group(0) + 'pt_br/pt_br_50k.txt'; break
for nome, u in ext.items():
    if not u: res('aviso', 'Serviços de fora', f'{nome}: não achei o endereço no código'); continue
    r = get(u, stream=True)
    if isinstance(r, Exception) or r.status_code != 200: res('erro', 'Serviços de fora', f'{nome} fora do ar: {u} ({getattr(r, "status_code", r)})')
    else: r.close()
r = get('https://translate.googleapis.com/translate_a/t?client=gtx&format=html&sl=en&tl=pt', params={'q': 'Good morning'})
code = getattr(r, 'status_code', None)
if code == 429: res('aviso', 'Serviços de fora', 'o tradutor pediu uma pausa para ESTE computador (muitos testes seguidos). Não é problema do site: cada visitante usa a própria conexão.')
else:
    ok = code == 200 and 'Bom dia' in r.text
    res('ok' if ok else 'erro', 'Serviços de fora', 'tradutor responde ("Good morning" → "Bom dia")' if ok else f'o tradutor não respondeu como esperado ({code})')
if not any(a == 'Serviços de fora' and st == 'erro' for st, a, _ in R): res('ok', 'Serviços de fora', f'{len(ext)} bibliotecas e modelos respondem')
# textos sem tradução no dicionário (o site mostraria português no inglês/espanhol)
try:
    tr = json.loads(re.search(r'const TR=(\[.*?\]);\nconst DICT=', src, re.S).group(1).replace('\\uFFFD', '\ufffd'))
    keys = {r[0] for r in tr}
    used = set(re.findall(r"\bt\('((?:[^'\\]|\\.)+)'", src)) | set(re.findall(r'\bt\("((?:[^"\\]|\\.)+)"', src))
    used = {u.encode().decode('unicode_escape').encode('latin-1', 'ignore').decode('utf-8', 'ignore') if '\\u' in u else u for u in used}
    miss = sorted(u for u in used if u not in keys and re.search(r'[a-zà-ú]{3}', u))
    vaz = [r[0] for r in tr if not r[1].strip() or not r[2].strip()]
    if miss: res('aviso', 'Inglês/espanhol', f'{len(miss)} frases do código sem tradução: ' + ' | '.join(m[:60] for m in miss[:6]))
    if vaz: res('erro', 'Inglês/espanhol', f'{len(vaz)} frases com tradução vazia: ' + ' | '.join(v[:50] for v in vaz[:5]))
    if not miss and not vaz: res('ok', 'Inglês/espanhol', f'as {len(tr)} frases têm inglês e espanhol')
except Exception as e: res('aviso', 'Inglês/espanhol', f'não consegui ler o dicionário: {e}')
# links externos do rodapé e da doação
links = sorted(set(re.findall(r'<a\b[^>]*\bhref="(https?://[^"#]+)"', src)))
quebrados = []
for u in links:
    if 'victormirra.github.io' in u or 'tradutordelegendas.com.br' in u: continue
    r = get(u, allow_redirects=True)
    code = getattr(r, 'status_code', None)
    if code is None or code >= 400 and code not in (401, 403, 405, 429): quebrados.append(f'{u} ({code or r})')
res('erro' if quebrados else 'ok', 'Links', 'quebrados: ' + ', '.join(quebrados) if quebrados else f'{len(links)} links de fora respondem (PayPal, perfis etc.)')

# ---------- arquivos de teste ----------
D = A.saida
NOMES = """1
00:00:01,000 --> 00:00:03,000
Will, come here. I need your help.

2
00:00:03,500 --> 00:00:05,500
I told Will about the party.

3
00:00:06,000 --> 00:00:08,000
Hope is waiting outside with Grace.

4
00:00:08,500 --> 00:00:10,500
Where did Hope go?

5
00:00:11,000 --> 00:00:13,000
Grace, are you ready?

6
00:00:13,500 --> 00:00:15,000
Hello, ladies.

7
00:00:15,200 --> 00:00:17,000
Are you ready for tonight?

8
00:00:17,500 --> 00:00:19,000
Mary, come here.

9
00:00:19,200 --> 00:00:21,000
You look tired.

10
00:00:21,500 --> 00:00:23,000
Girls, listen to me.

11
00:00:23,200 --> 00:00:25,000
You can't stay here, it's too dangerous.

12
00:00:25,500 --> 00:00:26,500
I will call Will tomorrow, and you can tell Mark everything you know about the robbery last night.

13
00:00:27,000 --> 00:00:29,000
Mark my words, Mark is a liar.
"""
open(f'{D}/teste.srt', 'w').write(NOMES)
def srt_t(ms): return '%02d:%02d:%02d,%03d' % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000)
FRASES = ["Where were you last night?", "I waited for you until two in the morning.", "I'm sorry, I couldn't get away from work.",
          "That's what you always say.", "Listen to me, please.", "Then tell me the truth for once.", "I was with my brother at the hospital.",
          "Why didn't you call me?", "My phone died and I didn't think.", "Is he going to be okay?", "The doctors say he needs more days.",
          "I'll come with you tomorrow.", "You don't have to do that.", "I want to. He's my family too.", "Thank you. That means a lot."]
ref = []; t = 4000
for i in range(48):
    d = 1400 + (i * 737) % 2300; ref.append((t, t + d, FRASES[i % len(FRASES)])); t += d + 400 + (i * 911) % 2600
def wsrt(cues, p): open(p, 'w').write('\n'.join(f'{i + 1}\n{srt_t(int(s))} --> {srt_t(int(e))}\n{x}\n' for i, (s, e, x) in enumerate(cues)))
wsrt(ref, f'{D}/sinc_certa.srt')
k = 25 / 23.976; wsrt([(s / k - 3000 + 4000, e / k - 3000 + 4000, x) for s, e, x in ref], f'{D}/sinc_errada.srt')
PT = ["Onde você estava ontem à noite?", "Eu te esperei até as duas da manhã.", "Desculpa, não consegui sair do trabalho.", "É o que você sempre diz.",
      "Me escuta, por favor.\nNão quero brigar.", "Então me fala a verdade.", "Ele vai ficar bem?", "Amanhã eu vou com você."]
from PIL import Image, ImageDraw, ImageFont
def fonte(n):
    for f in ['/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf']:
        if os.path.exists(f): return ImageFont.truetype(f, n)
    return ImageFont.load_default()
def ts(ms): return f"{ms // 3600000}_{ms // 60000 % 60:02d}_{ms // 1000 % 60:02d}_{ms % 1000:03d}"
z = zipfile.ZipFile(f'{D}/vsf.zip', 'w'); F = fonte(40); t = 1000
for i, x in enumerate(PT):
    im = Image.new('L', (1280, 200), 255); dr = ImageDraw.Draw(im); ls = x.split('\n'); y = 200 - 20 - len(ls) * 52
    for l in ls: w = dr.textlength(l, font=F); dr.text(((1280 - w) / 2, y), l, font=F, fill=0); y += 52
    b = io.BytesIO(); im.convert('RGB').save(b, 'JPEG', quality=90); z.writestr(f'TXTImages/{ts(t)}__{ts(t + 2200)}_{i:019d}_000000_00004.jpeg', b.getvalue()); t += 2800
z.close()

# ---------- 2. navegador ----------
from playwright.async_api import async_playwright
PTW = re.compile(r'\b(você|não|legendas?|arquivos?|tradução|traduzir|falas?|então|também|isso|pelo|pela|baixar|gerar|escolher|vídeo|ções|ção)\b', re.I)
JS_NAMES = """()=>{const vis=e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0&&getComputedStyle(e).visibility!=='hidden'};
 const nm=e=>{const l=e.getAttribute('aria-labelledby');return (e.getAttribute('aria-label')||(l&&l.split(' ').map(i=>(document.getElementById(i)||{}).textContent||'').join(' '))||e.textContent||e.title||e.getAttribute('alt')||e.getAttribute('placeholder')||(e.labels&&[...e.labels].map(x=>x.textContent).join(' '))||(e.querySelector&&[...e.querySelectorAll('img,svg')].map(i=>i.getAttribute('alt')||i.getAttribute('aria-label')||'').join(''))||'').trim()};
 const sem=[...document.querySelectorAll('button,a[href],input:not([type=hidden]),select,textarea')].filter(e=>vis(e)&&!nm(e)).map(e=>e.outerHTML.slice(0,90));
 const anc=[...document.querySelectorAll('a[href^="#"]')].map(a=>a.getAttribute('href')).filter(h=>h.length>1&&!document.getElementById(decodeURIComponent(h.slice(1))));
 const img=[...document.querySelectorAll('img')].filter(i=>vis(i)&&!i.hasAttribute('alt')).map(i=>i.src.slice(-40));
 return {sem,anc,img}}"""
JS_TEXT = """()=>{const out=[];const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;
 while((n=w.nextNode())){const p=n.parentElement;if(!p||p.closest('script,style,select,option,[aria-hidden=true],[hidden],.crit,.bubble,noscript,#lbn'))continue; /* #lbn: aviso de idioma, de propósito na língua de quem visita */const r=p.getBoundingClientRect();if(!r.width||!r.height)continue;const x=n.textContent.trim();if(x)out.push(x)}return out}"""

async def new_page(b, w=1280, h=900, mob=False, locale='pt-BR'):
    c = await b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2 if mob else 1, is_mobile=mob, accept_downloads=True, locale=locale)
    await c.route('**/abacus.jasoncameron.dev/**', lambda r: r.fulfill(status=200, content_type='application/json', body='{"value":7}'))
    pg = await c.new_page(); pg._errs = []; pg._cons = []
    pg.on('pageerror', lambda e: pg._errs.append(str(e)[:200]))
    pg.on('console', lambda m: pg._cons.append(m.text[:200]) if m.type == 'error' else None)
    return c, pg

def secs(x):
    m = re.match(r'(?:(\d+):)?(\d+):(\d+)[.,](\d+)', x.strip()); h, mi, s, f = m.groups(); return ((int(h or 0) * 60 + int(mi)) * 60 + int(s)) * 1000 + int(f.ljust(3, '0')[:3])

async def editor_rows(pg):
    return await pg.evaluate("[...document.querySelectorAll('#edtb tr[data-row]')].map(r=>({t:[...r.querySelectorAll('input')].map(i=>i.value),x:r.querySelector('textarea').value}))")

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=A.chrome or None, headless=True, args=['--autoplay-policy=no-user-gesture-required'])
        # páginas, celular, acessibilidade
        for L, path in PAGES.items():
            for w, mob in ((1280, False), (390, True)):
                c, pg = await new_page(b, w, 844 if mob else 900, mob)
                try:
                    await pg.goto(BASE + path + 'index.html', wait_until='load'); await pg.wait_for_timeout(1500)
                    sw = await pg.evaluate('document.documentElement.scrollWidth')
                    if sw > w + 1: res('erro', 'Celular' if mob else 'Computador', f'{L.upper()}: a página rola para o lado ({sw}px em tela de {w}px)')
                    if not mob:
                        a = await pg.evaluate(JS_NAMES)
                        if a['sem']: res('aviso', 'Acessibilidade', f'{L.upper()}: {len(a["sem"])} botões/campos sem nome: ' + ' | '.join(a['sem'][:3]))
                        if a['anc']: res('erro', 'Links', f'{L.upper()}: âncoras sem destino: {a["anc"][:5]}')
                        if a['img']: res('aviso', 'Acessibilidade', f'{L.upper()}: imagens sem alt: {a["img"][:3]}')
                        if L != 'pt':
                            sobra = [x for x in await pg.evaluate(JS_TEXT) if PTW.search(x) and not re.search(r'Portugu|Pix|Solte sua legenda', x)]
                            if sobra: res('aviso', 'Inglês/espanhol', f'{L.upper()}: texto em português na tela: ' + ' | '.join(sorted(set(s[:60] for s in sobra))[:5]))
                        g = await pg.inner_text('#goal')
                        if 'R$' not in g: res('erro', 'Meta de doação', f'{L.upper()}: a barra não mostra valores')
                        pix = (await pg.inner_text('#pixkey')).strip() if await pg.query_selector('#pixkey') else ''
                        pp = await pg.evaluate("[...document.querySelectorAll('a[href*=\"paypal.com\"]')].length")
                        if not pix or not pp: res('erro', 'Doação', f'{L.upper()}: falta {"a chave Pix" if not pix else "o link do PayPal"}')
                    if pg._errs: res('erro', 'Páginas', f'{L.upper()} {"celular" if mob else "computador"}: erro de JavaScript: {pg._errs[:2]}')
                finally: await c.close()
        if not any(a in ('Celular', 'Computador') for _, a, _ in R): res('ok', 'Celular', 'nenhuma página rola para o lado (PT, EN, ES em 390px e 1280px)')
        if not any(a == 'Doação' for _, a, _ in R): res('ok', 'Doação', 'Pix, PayPal e barra da meta nas 3 páginas')

        # tradução, editor, formatos, gênero
        c, pg = await new_page(b)
        try:
            await pg.goto(BASE + 'index.html'); await pg.wait_for_timeout(1000)
            await pg.select_option('#add', 'es'); await pg.wait_for_timeout(200)
            await pg.set_input_files('#fi', [f'{D}/teste.srt']); await pg.wait_for_timeout(300)
            t0 = time.time(); await pg.click('#go'); await pg.wait_for_function("!document.querySelector('#go').disabled", timeout=300000)
            msg = await pg.inner_text('#msg'); n = await pg.locator('#rlist [data-ed]').count()
            ok = n >= 2 and 'Pronto' in msg
            res('ok' if ok else 'erro', 'Tradução', f'{n} idiomas em {time.time() - t0:.0f} s. {msg[:220]}')
            fm = {'srt': r'-->', 'vtt': r'^WEBVTT', 'ass': r'\[Events\]', 'sbv': r'\d:\d\d:\d\d\.\d{3},', 'sub': r'\d\d:\d\d:\d\d\.\d\d,', 'stl': r'\d\d:\d\d:\d\d:\d\d'}
            ruins = []
            for f, rx in fm.items():
                await pg.select_option('#fmt', f); await pg.wait_for_timeout(150)
                async with pg.expect_download() as dl: await pg.locator('#rlist [data-dl]').first.click()
                d = await dl.value; txt = open(await d.path(), encoding='utf-8-sig', errors='replace').read()
                if not re.search(rx, txt, re.M) or len(re.findall(r'Will|Hope|Grace|Mark', txt)) < 5: ruins.append(f)
            await pg.select_option('#fmt', 'same')
            res('erro' if ruins else 'ok', 'Formatos', f'problema em: {ruins}' if ruins else 'SRT, VTT, ASS, SBV, SUB e STL saem certos e com os nomes mantidos')
            await pg.locator('#rlist [data-ed]').first.click(); await pg.wait_for_timeout(400)
            rows = await editor_rows(pg)
            ta = pg.locator('#edtb textarea').first; old = await ta.input_value(); await ta.fill(old + ' TESTE'); await pg.wait_for_timeout(100)
            await pg.click('#edundo'); await pg.wait_for_timeout(150); back = await pg.locator('#edtb textarea').first.input_value()
            gn = not await pg.is_hidden('#edgn')
            alts = 0
            if gn: await pg.click('#edgn'); await pg.wait_for_timeout(300); alts = await pg.locator('#edtb .alts button').count()
            async with pg.expect_download() as dl: await pg.click('#eddl')
            okdl = 'Will' in open(await (await dl.value).path(), encoding='utf-8-sig').read()
            prob = [x for x, v in [('falas', len(rows) == 13), ('desfazer', back == old), ('gênero e plural', gn and alts >= 4), ('baixar', okdl)] if not v]
            res('erro' if prob else 'ok', 'Editor', f'falhou: {prob}' if prob else f'13 falas, desfazer, baixar e {alts} formas de gênero/plural para escolher')
            if pg._errs: res('erro', 'Tradução', f'erro de JavaScript: {pg._errs[:2]}')
        except Exception as e: res('erro', 'Tradução', f'o teste parou: {str(e)[:200]}')
        finally: await c.close()

        # sincronizar
        c, pg = await new_page(b)
        try:
            await pg.goto(BASE + 'index.html'); await pg.wait_for_timeout(800)
            await pg.set_input_files('#ssAi', [f'{D}/sinc_certa.srt']); await pg.set_input_files('#ssBi', [f'{D}/sinc_errada.srt']); await pg.wait_for_timeout(500)
            await pg.click('#ssgo'); await pg.wait_for_function("!document.querySelector('#ssres').hidden", timeout=120000); await pg.wait_for_timeout(500)
            async with pg.expect_download() as dl: await pg.click('#ssdl')
            txt = open(await (await dl.value).path(), encoding='utf-8-sig').read()
            st = [secs(m) for m in re.findall(r'(\d\d:\d\d:\d\d,\d{3}) -->', txt)]
            er = sorted(abs(a - r_[0]) for a, r_ in zip(st, ref))
            ok = len(st) == len(ref) and er[len(er) // 2] < 120
            res('ok' if ok else 'erro', 'Sincronizar', f'{len(st)} falas; erro típico {er[len(er) // 2]} ms (atraso de 3 s e 25→23,976 qps)' if er else 'nada saiu')
        except Exception as e: res('erro', 'Sincronizar', f'o teste parou: {str(e)[:200]}')
        finally: await c.close()

        # legenda gravada: imagens do VideoSubFinder
        c, pg = await new_page(b)
        try:
            await pg.goto(BASE + 'index.html'); await pg.wait_for_timeout(800)
            await pg.set_input_files('#fi', [f'{D}/vsf.zip']); await pg.wait_for_function("!document.querySelector('#ocr').hidden", timeout=20000)
            await pg.evaluate("()=>{const s=document.querySelector('#ocrl');s.value='por';s.dispatchEvent(new Event('change',{bubbles:true}))}")
            t0 = time.time(); await pg.click('#ocrgo')
            await pg.wait_for_function("document.querySelector('#ocr').hidden || document.querySelector('#ocrm').classList.contains('err')", timeout=600000)
            await pg.locator('#files [data-edit]').last.click(); await pg.wait_for_timeout(400)
            got = [r['x'].replace('\n', ' ') for r in await editor_rows(pg)]
            ig = sum(1 for a, g in zip(PT, got) if a.replace('\n', ' ') == g)
            res('ok' if ig >= len(PT) - 1 else 'erro', 'Legenda gravada (imagens)', f'{ig}/{len(PT)} falas idênticas em {time.time() - t0:.0f} s' + ('' if ig == len(PT) else f'; ex.: {[g for a, g in zip(PT, got) if a.replace(chr(10), " ") != g][:2]}'))
        except Exception as e: res('erro', 'Legenda gravada (imagens)', f'o teste parou: {str(e)[:200]}')
        finally: await c.close()

        await embutida(b)
        await assistir(b)
        await termos(b)
        if not A.rapido: await video_ocr(b); await audio(b)
        await b.close()

async def embutida(b):
    """MKV com uma faixa de legenda dentro: lista, tira e confere se saiu idêntica"""
    if not shutil.which('ffmpeg'): res('aviso', 'Legenda embutida', 'sem ffmpeg: pulei'); return
    mkv = f'{D}/embutida.mkv'
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc2=s=640x360:r=24:d=30', '-i', f'{D}/teste.srt', '-map', '0', '-map', '1', '-c:v', 'libx264',
                        '-preset', 'veryfast', '-c:s', 'srt', '-metadata:s:s:0', 'language=eng', mkv], capture_output=True)
    if r.returncode: res('aviso', 'Legenda embutida', 'não consegui montar o vídeo de teste'); return
    c, pg = await new_page(b)
    try:
        await pg.goto(BASE + 'index.html'); await pg.wait_for_timeout(800)
        await pg.set_input_files('#emi', [mkv]); await pg.wait_for_selector('[data-emd="0"]', timeout=90000)
        async with pg.expect_download() as dl: await pg.click('[data-emd="0"]')
        ok = open(await (await dl.value).path(), encoding='utf-8').read().strip() == NOMES.strip()
        res('ok' if ok else 'erro', 'Legenda embutida', 'sai do MKV idêntica à original' if ok else 'saiu diferente da original')
    except Exception as e: res('erro', 'Legenda embutida', f'o teste parou: {str(e)[:200]}')
    finally: await c.close()

async def termos(b):
    """a página de termos abre nos 3 idiomas e o site aponta para ela"""
    c, pg = await new_page(b, 390, 844, True)
    try:
        ok = []
        for pag, L, tx in (('', 'pt', 'Termos de uso'), ('en/', 'en', 'Terms of use'), ('es/', 'es', 'Términos de uso')):
            await pg.goto(BASE + pag + 'index.html'); await pg.wait_for_timeout(600)
            h = await pg.get_attribute('footer a.tml', 'href'); await pg.goto(BASE + 'termos/' + h[h.index('?'):])
            ok.append(h.endswith('l=' + L) and tx in await pg.inner_text('main.on h1') and await pg.evaluate('document.documentElement.scrollWidth<=innerWidth'))
        # cartão do link compartilhado: cada página tem imagem própria e ela abre
        ruins = []
        for pag in ('', 'en/', 'es/', 'tv/', 'termos/'):
            await pg.goto(BASE + pag + 'index.html'); im = await pg.get_attribute('meta[property="og:image"]', 'content')
            r = await pg.request.get(BASE + im.replace(SITE, ''))
            if not r.ok or 'image/jpeg' not in r.headers.get('content-type', '') or len(await r.body()) > 300000: ruins.append(pag or 'início')
        res('erro' if ruins else 'ok', 'Cartão do link', 'sem imagem em: ' + ', '.join(ruins) if ruins else 'todas as páginas têm imagem ao compartilhar')
        res('ok' if all(ok) and not pg._errs else 'erro', 'Termos de uso', 'página abre em PT, EN e ES e o rodapé leva até ela' if all(ok) else f'com problema: {ok}')
    except Exception as e: res('erro', 'Termos de uso', f'o teste parou: {str(e)[:200]}')
    finally: await c.close()

async def assistir(b):
    """player: toca o vídeo com a legenda por cima, atrasa a legenda e mostra a ajuda da TV"""
    mkv = f'{D}/embutida.mkv'
    if not os.path.exists(mkv): res('aviso', 'Assistir', 'sem vídeo de teste: pulei'); return
    mp4 = f'{D}/assistir.mp4'; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', mkv, '-map', '0:v', '-pix_fmt', 'yuv420p', mp4])
    c, pg = await new_page(b, 390, 844, True)
    # guarda as conexões para poder derrubar de propósito mais adiante
    await pg.add_init_script("(()=>{const O=RTCPeerConnection;window.__p=[];window.RTCPeerConnection=function(...a){const p=new O(...a);__p.push(p);return p};RTCPeerConnection.prototype=O.prototype;RTCPeerConnection.generateCertificate=O.generateCertificate})()")
    try:
        await pg.goto(BASE + 'index.html'); await pg.wait_for_timeout(800)
        await pg.set_input_files('#wsi', [f'{D}/teste.srt']); await pg.set_input_files('#wvi', [mp4])
        await pg.wait_for_function("(()=>{const v=document.querySelector('#wv'),k=v.textTracks[0];return v.currentTime>1.3&&k&&k.activeCues&&k.activeCues.length&&/Will, come here/.test(k.activeCues[0].text)})()", timeout=30000)
        await pg.click('#wdp'); await pg.wait_for_function("(()=>{const k=document.querySelector('#wv').textTracks,c=k[k.length-1].cues;return c&&c.length===13&&c[0].startTime===1.5})()", timeout=10000)
        await pg.click('#wtb'); n = await pg.locator('#wtv li').count()
        res('ok' if n >= 12 and not pg._errs else 'erro', 'Assistir', 'vídeo toca com a legenda, ajuste de tempo e ajuda da TV funcionam')
        try:
            await pg.wait_for_function("/\\d{6}$/.test(document.querySelector('#tvl').textContent)", timeout=25000); cod = (await pg.inner_text('#tvl'))[-6:]
            await pg.evaluate("(()=>{const w=document.querySelector('#wv');w.loop=true;w.pause();w.currentTime=0.5})()")
            tv = await c.new_page(); await tv.goto(BASE + 'tv/?' + cod); await pg.bring_to_front()
            await tv.wait_for_function("document.querySelector('#v').videoWidth>0&&/Will/.test(document.querySelector('#s').textContent)", timeout=30000)
            # a abertura (cena de cinema) tem que sair da frente quando o filme começa
            try: await tv.wait_for_function("document.body.className===''&&getComputedStyle(document.querySelector('#cn')).display==='none'", timeout=8000); res('ok', 'Abertura na TV', 'a cena aparece ao carregar e some quando o filme começa')
            except Exception: res('erro', 'Abertura na TV', 'a cena ficou na frente do filme')
            res('ok', 'Link para a TV', 'outra tela abre o link e recebe vídeo e legenda')
            # o link vale para uma tela só: um segundo aparelho tem que ser recusado
            c2, t2 = await new_page(b, 1280, 720)
            try:
                await t2.goto(BASE + 'tv/?' + cod)
                r = await (await t2.wait_for_function("/tela só|one screen/.test(document.querySelector('#i').textContent)?'recusada':document.querySelector('#v').currentTime>0?'tocou':''", timeout=70000)).json_value()
                res('ok' if r == 'recusada' else 'erro', 'Link de uma tela só', 'a segunda tela é recusada' if r == 'recusada' else 'a segunda tela conseguiu assistir')
            except Exception: res('aviso', 'Link de uma tela só', 'a segunda tela nem conectou (serviço PeerJS lento): rode de novo para conferir')
            finally: await c2.close()
            # filme longo (20 min): precisa ir na qualidade original até o fim, sem cair no modo ao vivo
            lg = f'{D}/longo.mp4'
            if not os.path.exists(lg): subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc2=s=320x180:r=24:d=1200', '-f', 'lavfi', '-i', 'sine=440:d=1200', '-c:v', 'libx264', '-preset', 'ultrafast', '-g', '48', '-b:v', '300k', '-c:a', 'aac', '-b:a', '64k', lg])
            await pg.set_input_files('#wvi', [lg]); await pg.wait_for_function("/original/.test(document.querySelector('#tvm').textContent)", timeout=60000)
            await pg.evaluate("(()=>{const r=document.querySelector('#wrs');r.value=1150;r.dispatchEvent(new Event('change'))})()")
            try:
                await tv.wait_for_function("(()=>{const v=document.querySelector('#v');return v.currentTime>1152&&!v.srcObject})()", timeout=60000)
                res('ok', 'Filme longo na TV', '20 min na qualidade original, pulando para o fim')
                aqui = await pg.evaluate("(()=>{const w=document.querySelector('#wv');return !w.hidden&&!w.paused?w.currentTime:-9})()"); la = await tv.evaluate("document.querySelector('#v').currentTime")
                res('ok' if abs(aqui - la) < 1.5 else 'erro', 'Duas telas juntas', f'o vídeo passa na TV e aqui, com {abs(aqui - la):.1f} s de diferença' if aqui >= 0 else 'o vídeo não está tocando aqui junto com a TV')
                # conexão derrubada: a TV continua com o que tem guardado e volta sozinha
                await pg.evaluate("__p.forEach(p=>p.close())"); await pg.wait_for_timeout(6000); t1 = await tv.evaluate("document.querySelector('#v').currentTime")
                try: await pg.wait_for_function("/original/.test(document.querySelector('#tvm').textContent)", timeout=45000); volta = True
                except Exception: volta = False
                res('ok' if t1 > la + 3 and volta else 'erro', 'Conexão que cai', 'a TV segue tocando e reconecta sozinha' if t1 > la + 3 and volta else f'a TV parou ou não voltou ({la:.0f} -> {t1:.0f} s, voltou: {volta})')
            except Exception: res('erro', 'Filme longo na TV', 'não foi na qualidade original: ' + (await pg.inner_text('#tvm') + ' ' + await pg.inner_text('#tvd'))[:200])
        except Exception as e: res('aviso', 'Link para a TV', f'não conectou (o serviço PeerJS, que apresenta os aparelhos, pode estar fora): {str(e)[:120]}')
    except Exception as e: res('erro', 'Assistir', f'o teste parou: {str(e)[:200]}')
    finally: await c.close()

async def video_ocr(b):
    """vídeo curto com legenda gravada (fundo que se mexe) feito com ffmpeg"""
    if not shutil.which('ffmpeg'): res('aviso', 'Legenda gravada (vídeo)', 'sem ffmpeg: pulei'); return
    cues = [(1500 + i * 3200, 1500 + i * 3200 + 2600, x) for i, x in enumerate(PT)]
    def at(ms): cs = ms // 10; return f'{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}'
    ass = f'{D}/v.ass'; open(ass, 'w').write("[Script Info]\nScriptType: v4.00+\nPlayResX: 1280\nPlayResY: 720\n\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\nStyle: Default,Liberation Sans,46,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,2.2,1,2,40,40,34,1\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n" + '\n'.join(f'Dialogue: 0,{at(s)},{at(e)},Default,,0,0,0,,{x.replace(chr(10), "\\N")}' for s, e, x in cues) + '\n')
    mp4 = f'{D}/v.mp4'; dur = cues[-1][1] / 1000 + 2
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-filter_complex', f"mandelbrot=s=640x360:r=24:end_scale=0.3,hue=s=0.4,scale=1280:720,noise=alls=8:allf=t,format=yuv420p,subtitles={ass}",
                        '-t', f'{dur:.2f}', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '26', '-an', mp4], capture_output=True)
    if r.returncode: res('aviso', 'Legenda gravada (vídeo)', 'não consegui montar o vídeo de teste: ' + r.stderr.decode()[-150:]); return
    c, pg = await new_page(b)
    try:
        await pg.goto(BASE + 'index.html'); await pg.wait_for_timeout(800)
        await pg.set_input_files('#vfi2', [mp4]); await pg.wait_for_function("document.querySelector('#ovid').readyState>=1", timeout=20000)
        await pg.evaluate("()=>{const s=document.querySelector('#ocrl');s.value='por';s.dispatchEvent(new Event('change',{bubbles:true}))}")
        t0 = time.time(); await pg.evaluate("document.querySelector('#ocrgo').click()")
        await pg.wait_for_function("document.querySelector('#ocr').hidden || document.querySelector('#ocrm').classList.contains('err')", timeout=900000)
        await pg.locator('#files [data-edit]').last.click(); await pg.wait_for_timeout(400)
        rows = await editor_rows(pg); got = [(secs(r['t'][0]), r['x'].replace('\n', ' ')) for r in rows if len(r['t']) >= 2]
        ig = sum(1 for s, e, x in cues if any(g == x.replace('\n', ' ') for _, g in got))
        dif = [f'{x!r} -> {[g for s2, g in got if abs(s2 - s) < 1500][:1]}' for s, e, x in cues if not any(g == x.replace(chr(10), ' ') for _, g in got)]
        def lev(a, b):
            d = list(range(len(b) + 1))
            for i in range(1, len(a) + 1):
                p_, d[0] = d[0], i
                for j in range(1, len(b) + 1): p_, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p_ + (a[i - 1] != b[j - 1]))
            return d[len(b)]
        ref_t = ' '.join(x.replace(chr(10), ' ') for _, _, x in cues); got_t = ' '.join(g for _, g in sorted(got))
        cer = 100 * lev(ref_t, got_t) / len(ref_t)
        # fundo colorido que se mexe: um erro de letra aqui e ali é normal; acima de 4% é sinal de problema
        # fundo muito agitado: às vezes uma fala sai repetida; é aviso, não quebra
        res('ok' if cer <= 4 and len(got) >= len(cues) - 1 else 'aviso' if ig >= len(cues) - 3 and len(got) > len(cues) else 'erro', 'Legenda gravada (vídeo)', f'{ig}/{len(cues)} falas idênticas, {cer:.1f}% de letras erradas, em {time.time() - t0:.0f} s' + (f'; diferentes: {dif[:3]}' if dif else ''))
    except Exception as e: res('erro', 'Legenda gravada (vídeo)', f'o teste parou: {str(e)[:200]}')
    finally: await c.close()

async def audio(b):
    """fala sintética (Piper) com música e silêncio no meio; testa a detecção do idioma"""
    import importlib.util
    if not importlib.util.find_spec('piper'):
        res('aviso', 'Áudio', 'Piper não está instalado (pip install piper-tts): pulei o teste do áudio'); return
    voz = os.path.join(A.saida, 'pt_BR-faber-medium.onnx')
    if not os.path.exists(voz):
        base = 'https://huggingface.co/rhasspy/piper-voices/resolve/main/pt/pt_BR/faber/medium/pt_BR-faber-medium.onnx'
        for suf in ('', '.json'):
            r = get(base + suf)
            if isinstance(r, Exception) or r.status_code != 200: res('aviso', 'Áudio', 'não baixei a voz de teste: pulei'); return
            open(voz + suf, 'wb').write(r.content)
    import numpy as np, wave
    partes = []; SR = 22050
    for i, x in enumerate(PT):
        raw = subprocess.run([sys.executable, '-m', 'piper', '-m', voz, '--output-raw'], input=x.replace('\n', ' ').encode(), capture_output=True).stdout
        partes.append(np.frombuffer(raw, np.int16)); partes.append(np.zeros(int(SR * (0.8 + i % 3 * .6)), np.int16))
        if i == 3:  # música no meio
            tt = np.arange(int(SR * 8)) / SR; partes.append((np.sin(2 * np.pi * 220 * tt) * np.sin(2 * np.pi * .5 * tt) * 6000).astype(np.int16))
    y = np.concatenate(partes); wav = f'{D}/fala.wav'
    with wave.open(wav, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(y.tobytes())
    c, pg = await new_page(b)
    try:
        await pg.goto(BASE + 'index.html'); await pg.wait_for_timeout(800)
        await pg.set_input_files('#afi', [wav]); await pg.wait_for_timeout(500)
        await pg.select_option('#asrl', 'auto'); await pg.check('[name=asrq][value=base]')
        t0 = time.time(); await pg.click('#asrgo')
        await pg.wait_for_function("document.querySelector('#asr').hidden || document.querySelector('#asrm').textContent", timeout=900000)
        m = await pg.inner_text('#asrm')
        if m: res('erro', 'Áudio', m); return
        msg = await pg.inner_text('#msg'); await pg.locator('#files [data-edit]').last.click(); await pg.wait_for_timeout(400)
        txt = ' '.join(r['x'] for r in await editor_rows(pg)).lower()
        acertos = sum(1 for x in PT if all(w in txt for w in re.findall(r'\w{5,}', x.lower())[:2]))
        ok = 'Português' in msg and acertos >= len(PT) - 2
        res('ok' if ok else 'erro', 'Áudio', f'{acertos}/{len(PT)} falas reconhecidas em {time.time() - t0:.0f} s; {msg[-60:]}')
    except Exception as e: res('erro', 'Áudio', f'o teste parou: {str(e)[:200]}')
    finally: await c.close()

asyncio.run(main())

# ---------- relatório ----------
er = [r for r in R if r[0] == 'erro']; av = [r for r in R if r[0] == 'aviso']
print('\n==== RESUMO ====')
print(f'{len([r for r in R if r[0] == "ok"])} ok, {len(av)} avisos, {len(er)} problemas')
json.dump(R, open(os.path.join(A.saida, 'relatorio.json'), 'w'), ensure_ascii=False, indent=1)
sys.exit(1 if er else 0)
