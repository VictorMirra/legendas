"""Gera as imagens que aparecem quando o link é compartilhado (img/cartao-*.jpg, 1200x630) e os ícones do site.
Uso: python3 _ferramentas/cartao.py   (precisa de playwright e do Google Chrome)"""
import asyncio, os, random
from playwright.async_api import async_playwright
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = {  # idioma: (nome, legenda original, legenda traduzida, rodapé)
    'pt': ('Tradutor de Legendas', 'Translate your subtitles', 'Traduza suas legendas', 'Grátis, sem cadastro, em mais de 130 idiomas'),
    'en': ('Subtitle Translator', 'Traduza suas legendas', 'Translate your subtitles', 'Free, no sign-up, in 130+ languages'),
    'es': ('Traductor de Subtítulos', 'Translate your subtitles', 'Traduce tus subtítulos', 'Gratis, sin registro, en más de 130 idiomas'),
    'tv': ('Tradutor de Legendas', 'Abra este link na outra tela', 'Assista na TV', 'O link vale para uma tela só'),
}
LOGO = '<svg width="{w}" viewBox="0 0 32 26"><rect x="1" y="1" width="30" height="24" rx="5" fill="#1d1d22" stroke="#4a4a54"/><rect x="6" y="15" width="20" height="3.2" rx="1.6" fill="#ffe04a"/><rect x="10" y="19.6" width="12" height="2.6" rx="1.3" fill="#e0213f"/></svg>'
ICON = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="{r}" fill="#17171b"/><rect x="10" y="29" width="44" height="9" rx="4.5" fill="#ffe04a"/><rect x="18" y="43" width="28" height="7" rx="3.5" fill="#e0213f"/></svg>'

def cena():
    """fim de tarde na estrada: sol, morros e uma fila de postes sumindo no horizonte"""
    rnd = random.Random(7)
    def morro(base, amp, passo, cor):
        x, p = -40, [f'M-40 470 L-40 {base}']
        while x < 1240:
            nx = x + passo * rnd.uniform(.7, 1.3); y = base - amp * rnd.uniform(.1, 1); p.append(f'Q{x + (nx - x) / 2:.0f} {y:.0f} {nx:.0f} {base - amp * rnd.uniform(0, .35):.0f}'); x = nx
        return f'<path d="{" ".join(p)} L1260 470Z" fill="{cor}"/>'
    # postes em perspectiva, da direita (perto) para o sol (longe)
    P = []; x, k = 1118, 1.0
    for _ in range(7): P.append((x, k)); x -= 175 * k; k *= .66
    chao = lambda k: 318 + 92 * k
    s = ''
    for i, (x, k) in enumerate(P):
        y0, y1 = chao(k), chao(k) - 330 * k
        s += f'<g stroke="#0b0508" stroke-linecap="round"><path d="M{x:.0f} {y0 + 30 * k:.0f}V{y1:.0f}" stroke-width="{9 * k:.1f}"/><path d="M{x - 46 * k:.0f} {y1 + 26 * k:.0f}h{92 * k:.0f}M{x - 34 * k:.0f} {y1 + 62 * k:.0f}h{68 * k:.0f}" stroke-width="{6 * k:.1f}"/></g>'
        if i + 1 < len(P):
            X, K = P[i + 1]; Y1 = chao(K) - 330 * K
            for o, h in ((-46, 26), (46, 26), (-34, 62), (34, 62)):
                a, b, c, d = x + o * k, y1 + h * k, X + o * K, Y1 + h * K
                s += f'<path d="M{a:.1f} {b:.1f}Q{(a + c) / 2:.1f} {(b + d) / 2 + 34 * k:.1f} {c:.1f} {d:.1f}" fill="none" stroke="#0b0508" stroke-width="{max(.8, 2 * k):.1f}"/>'
    x, k = P[0]  # fios que saem do quadro
    for o, h in ((-46, 26), (46, 26), (-34, 62), (34, 62)): s += f'<path d="M{x + o} {chao(1) - 330 + h}Q{x + 90 + o} {chao(1) - 296 + h} {x + 190 + o} {chao(1) - 372 + h}" fill="none" stroke="#0b0508" stroke-width="2"/>'
    return f'''<svg viewBox="0 0 1200 470" width="1200" height="470" preserveAspectRatio="none"><defs>
<linearGradient id="c" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2a0a1c"/><stop offset=".3" stop-color="#7d0f2b"/><stop offset=".55" stop-color="#d8302f"/><stop offset=".72" stop-color="#f58a3c"/><stop offset=".8" stop-color="#ffc766"/></linearGradient>
<radialGradient id="g" cx="430" cy="262" r="430" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#ffe9a0" stop-opacity=".85"/><stop offset=".3" stop-color="#ffb04d" stop-opacity=".45"/><stop offset="1" stop-color="#ff6a3c" stop-opacity="0"/></radialGradient>
<linearGradient id="b" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0b0508" stop-opacity="0"/><stop offset="1" stop-color="#050305"/></linearGradient></defs>
<rect width="1200" height="470" fill="url(#c)"/><rect width="1200" height="470" fill="url(#g)"/><circle cx="430" cy="236" r="84" fill="#fff0b8"/>
<g fill="#7d0f2b" opacity=".35"><rect x="120" y="150" width="330" height="7" rx="3.5"/><rect x="250" y="172" width="190" height="5" rx="2.5"/><rect x="610" y="112" width="260" height="6" rx="3"/><rect x="520" y="206" width="150" height="5" rx="2.5"/></g>
{morro(318, 60, 210, '#8c1c2e')}{morro(346, 46, 170, '#4b0f20')}{s}{morro(392, 34, 260, '#120609')}<rect y="300" width="1200" height="170" fill="url(#b)"/></svg>'''

def pagina(L):
    nome, orig, trad, rod = T[L]
    tela = f'<div class="cena">{cena()}</div>'
    return f'''<!doctype html><meta charset="utf-8"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,400..800&display=block"><style>
*{{box-sizing:border-box;margin:0}}body{{width:1200px;height:630px;background:#09090b;color:#f2f2f4;font-family:Archivo,sans-serif;overflow:hidden;position:relative}}
.top,.rod{{position:absolute;left:0;right:0;height:80px;display:flex;align-items:center;justify-content:center;gap:16px}}.top{{top:0;font-weight:750;font-stretch:88%;font-size:36px}}.rod{{bottom:0;font-size:29px;font-weight:500;color:#d6d6dc}}
.cena{{position:absolute;top:80px;left:0;height:470px;overflow:hidden}}.leg{{position:absolute;left:0;right:0;bottom:104px;display:flex;flex-direction:column;align-items:center;gap:8px;text-align:center}}
.leg span{{background:rgba(5,3,5,.72);border-radius:8px;white-space:nowrap}}.o{{font-size:33px;font-weight:500;padding:3px 16px 5px;color:#fff}}.t{{font-size:84px;font-weight:800;font-stretch:78%;line-height:1;color:#ffe04a;padding:8px 24px 14px}}
</style><div class="top">{LOGO.format(w=50)}{nome}</div>{tela}<div class="leg"><span class="o">{orig}</span><span class="t">{trad}</span></div><div class="rod">{rod}</div>'''

async def main():
    os.makedirs(f'{R}/img', exist_ok=True)
    open(f'{R}/img/icone.svg', 'w').write(ICON.format(r=14))
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True)
        g = await b.new_page(viewport={'width': 1200, 'height': 630})
        for L in T:
            await g.set_content(pagina(L)); await g.evaluate('document.fonts.ready'); await g.wait_for_timeout(500)
            # a legenda cabe no quadrado do meio: alguns aplicativos cortam a imagem assim
            await g.evaluate("(()=>{const t=document.querySelector('.t');let n=84;while(t.offsetWidth>612)t.style.fontSize=--n+'px'})()")
            await g.screenshot(path=f'{R}/img/cartao-{L}.jpg', type='jpeg', quality=88)
        for n, r in ((180, 0), (48, 14)):  # celular (o sistema arredonda) e abas antigas
            await g.set_viewport_size({'width': n, 'height': n}); await g.set_content(f'<style>*{{margin:0}}svg{{display:block;width:{n}px}}</style>' + ICON.format(r=r)); await g.screenshot(path=f'{R}/img/icone-{n}.png', omit_background=True)
        await b.close()
if __name__ == '__main__': asyncio.run(main())
