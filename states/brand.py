"""Logo 800x800 and banner 2560x1440 (safe area 1546x423 in the middle), drawn from scratch."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import look, render
from look import CREAM, RED, INK, MUST, FONT, NAME
D = os.path.join(look.HERE, "brand")
RAYS = "".join(f'<path d="M0 0L{x} -1700L{x + 150} -1700Z" fill="#FFD98A" opacity=".28"/>' for x in range(-2300, 2300, 330))


def porch(x, y, k):
    rails = "".join(f'<rect x="{i}" y="-62" width="7" height="62"/>' for i in range(-128, 130, 21) if not -30 < i < 26)
    return f'''<g transform="translate({x} {y}) scale({k})">
<path d="M-205 -215L0 -345L205 -215Z" fill="{RED}" stroke="{CREAM}" stroke-width="13" stroke-linejoin="round"/>
<circle cx="0" cy="-262" r="22" fill="{MUST}" stroke="{CREAM}" stroke-width="7"/>
<rect x="-165" y="-215" width="330" height="215" fill="#7E1A15"/>
<rect x="-34" y="-150" width="68" height="150" fill="{INK}"/><circle cx="20" cy="-72" r="5" fill="{MUST}"/>
<rect x="-128" y="-150" width="66" height="72" fill="#FFE39B" stroke="{CREAM}" stroke-width="7"/><path d="M-95 -150V-78M-128 -114H-62" stroke="{CREAM}" stroke-width="6"/>
<rect x="62" y="-150" width="66" height="72" fill="#FFE39B" stroke="{CREAM}" stroke-width="7"/><path d="M95 -150V-78M62 -114H128" stroke="{CREAM}" stroke-width="6"/>
<g fill="{CREAM}"><rect x="-185" y="-215" width="20" height="215"/><rect x="165" y="-215" width="20" height="215"/><rect x="-185" y="-72" width="140" height="11"/><rect x="45" y="-72" width="140" height="11"/>{rails}
<rect x="-215" y="0" width="430" height="20"/></g><path d="M-56 20H56L72 40H-72ZM-72 40H72L90 62H-90Z" fill="{CREAM}" stroke="{INK}" stroke-width="3"/></g>'''


def page(w, h, body):
    return f'<!doctype html><html><head><meta charset="utf-8"><style>{FONT}html,body{{margin:0}}</style></head><body><svg width="{w}" height="{h}" viewBox="0 0 {w} {h}">{body}</svg></body></html>'


def sky(w, h, hy, cx):
    return (f'<defs><linearGradient id="s" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#D9583A"/><stop offset=".6" stop-color="#F6B04A"/><stop offset="1" stop-color="#FFE0A0"/></linearGradient></defs>'
            f'<rect width="{w}" height="{h}" fill="url(#s)"/><g transform="translate({cx} {hy})">{RAYS}</g><circle cx="{cx}" cy="{hy}" r="{h * .26:.0f}" fill="#FFF0C2"/>')


os.makedirs(D, exist_ok=True)
logo = sky(800, 800, 560, 400) + f'<path d="M0 560Q400 500 800 560V800H0Z" fill="#5C6B2E"/><path d="M0 660Q400 600 800 660V800H0Z" fill="#46531F"/>' + porch(400, 625, 1.42)
render.shot(page(800, 800, logo), os.path.join(D, "logo.png"), 800, 800, D)
rows = "".join(f'<path d="M{1280 + i * 26} 940L{1280 + i * 190} 1440" stroke="#3A4619" stroke-width="16" opacity=".55"/>' for i in range(-14, 15))
ban = (sky(2560, 1440, 930, 1280) + f'<path d="M0 940Q1280 850 2560 940V1440H0Z" fill="#5C6B2E"/>{rows}' + porch(700, 905, .82)
       + f'<g fill="#3B2A1C"><rect x="1985" y="720" width="70" height="200"/><path d="M1985 720a35 35 0 0 1 70 0Z"/></g><path d="M2062 920V800L2130 750L2198 800V920Z" fill="{RED}" stroke="{CREAM}" stroke-width="7"/><path d="M2104 920V850H2156V920M2104 850L2156 920M2156 850L2104 920" fill="none" stroke="{CREAM}" stroke-width="6"/>'
       + f'<g text-anchor="middle" font-family="Slab"><text x="1330" y="690" font-size="104" fill="{CREAM}" stroke="{INK}" stroke-width="16" paint-order="stroke" stroke-linejoin="round">{NAME}</text>'
       f'<text x="1330" y="775" font-size="43" fill="{INK}" font-family="Sans" font-weight="800">Foods, sayings and places you only know if you grew up here</text></g>')
render.shot(page(2560, 1440, ban), os.path.join(D, "banner.png"), 2560, 1440, D)
