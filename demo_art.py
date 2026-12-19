"""Procedurally drawn cover art for the fictional demo games."""
from xml.sax.saxutils import escape


def _rng(seed):
    s = seed
    while True:
        s = (s * 1103515245 + 12345) & 0x7FFFFFFF
        yield s / 0x7FFFFFFF


def space():
    r = _rng(7)
    stars = "".join(
        f'<circle cx="{next(r)*640:.0f}" cy="{next(r)*300:.0f}" r="{0.6+next(r)*1.8:.1f}" fill="#fff" opacity="{0.4+next(r)*0.6:.2f}"/>'
        for _ in range(90))
    return f"""<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#05061a"/><stop offset="1" stop-color="#2a1458"/></linearGradient>
<radialGradient id="pl" cx=".35" cy=".35"><stop offset="0" stop-color="#ffb36b"/><stop offset=".6" stop-color="#d1507a"/><stop offset="1" stop-color="#4a1d6e"/></radialGradient>
<linearGradient id="fl" x1="0" x2="1"><stop offset="0" stop-color="#6cf" stop-opacity="0"/><stop offset="1" stop-color="#9ef"/></linearGradient></defs>
<rect width="640" height="400" fill="url(#bg)"/>{stars}
<circle cx="470" cy="125" r="78" fill="url(#pl)"/>
<ellipse cx="470" cy="125" rx="125" ry="22" fill="none" stroke="#ffd9a8" stroke-opacity=".7" stroke-width="5" transform="rotate(-18 470 125)"/>
<circle cx="360" cy="70" r="14" fill="#cfd6ff"/><circle cx="355" cy="66" r="4" fill="#9aa4e8"/>
<rect x="60" y="188" width="140" height="8" fill="url(#fl)"/>
<path d="M200 192 L275 170 L310 192 L275 214 Z" fill="#dfe6ff"/><path d="M230 192 L275 180 L290 192 L275 204 Z" fill="#5b8cff"/>
<path d="M205 192 L168 176 L180 192 L168 208 Z" fill="#9aa4e8"/>"""


def cave():
    drips = "".join(
        f'<polygon points="{x},0 {x+34},0 {x+17},{h}" fill="#031018"/>'
        for x, h in [(0, 90), (60, 60), (130, 110), (210, 50), (420, 100), (490, 65), (560, 120), (610, 70)])
    return f"""<defs>
<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#04121a"/><stop offset="1" stop-color="#0d4a5c"/></linearGradient>
<radialGradient id="gl" cx=".5" cy=".5"><stop offset="0" stop-color="#ffe9a0" stop-opacity=".95"/><stop offset=".35" stop-color="#ffb347" stop-opacity=".45"/><stop offset="1" stop-color="#ff8c00" stop-opacity="0"/></radialGradient></defs>
<rect width="640" height="400" fill="url(#bg)"/>{drips}
<circle cx="320" cy="170" r="190" fill="url(#gl)"/>
<path d="M300 118 Q320 90 340 118" fill="none" stroke="#2b2b2b" stroke-width="5"/>
<rect x="298" y="118" width="44" height="12" rx="3" fill="#2b2b2b"/>
<rect x="302" y="130" width="36" height="52" rx="6" fill="#ffe08a"/><rect x="298" y="182" width="44" height="10" rx="3" fill="#2b2b2b"/>
<path d="M0 270 Q160 250 320 270 T640 270 V400 H0 Z" fill="#0a3b4a" opacity=".85"/>
<path d="M0 300 Q160 285 320 300 T640 300 V400 H0 Z" fill="#072a36"/>
<ellipse cx="320" cy="285" rx="70" ry="8" fill="#ffd27a" opacity=".35"/>"""


def racer():
    dashes = "".join(
        f'<polygon points="{320-3-k*4},{210+k*30} {320+3+k*4},{210+k*30} {320+5+k*5},{225+k*32} {320-5-k*5},{225+k*32}" fill="#ffe6a8"/>'
        for k in range(0, 6))
    speed = "".join(
        f'<line x1="{x}" y1="{y}" x2="{x-60}" y2="{y}" stroke="#fff" stroke-opacity=".35" stroke-width="2"/>'
        for x, y in [(120, 120), (200, 150), (90, 170), (560, 110), (610, 150), (520, 180)])
    ticks = "".join(
        f'<line x1="320" y1="188" x2="320" y2="198" stroke="#7ff" stroke-width="3" transform="rotate({a} 320 270)"/>'
        for a in range(0, 360, 30))
    return f"""<defs>
<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3a1c71"/><stop offset=".55" stop-color="#d76d77"/><stop offset="1" stop-color="#ffaf7b"/></linearGradient></defs>
<rect width="640" height="400" fill="url(#bg)"/>
<circle cx="320" cy="190" r="70" fill="#ffe29a" opacity=".9"/>
<rect y="200" width="640" height="200" fill="#1a1230"/>
<polygon points="300,200 340,200 700,400 -60,400" fill="#2b2547"/>{dashes}{speed}
<circle cx="320" cy="270" r="88" fill="none" stroke="#7ff" stroke-width="4" opacity=".85"/>{ticks}
<line x1="320" y1="270" x2="320" y2="212" stroke="#7ff" stroke-width="5" stroke-linecap="round"/>
<line x1="320" y1="270" x2="360" y2="290" stroke="#7ff" stroke-width="4" stroke-linecap="round"/>
<path d="M255 300 L275 270 H365 L385 300 Z" fill="#e8344e"/><rect x="245" y="298" width="150" height="26" rx="10" fill="#c21f3a"/>
<rect x="288" y="276" width="64" height="18" rx="4" fill="#cfe9ff"/>
<circle cx="278" cy="326" r="13" fill="#111"/><circle cx="362" cy="326" r="13" fill="#111"/>"""


def castle():
    r = _rng(21)
    embers = "".join(
        f'<circle cx="{next(r)*640:.0f}" cy="{next(r)*330:.0f}" r="{1+next(r)*2.5:.1f}" fill="#ffb347" opacity="{0.4+next(r)*0.6:.2f}"/>'
        for _ in range(55))
    return f"""<defs>
<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1a0505"/><stop offset=".6" stop-color="#8f2d12"/><stop offset="1" stop-color="#ff8c42"/></linearGradient></defs>
<rect width="640" height="400" fill="url(#bg)"/>
<circle cx="320" cy="255" r="95" fill="#ffd27a" opacity=".35"/>
<path d="M0 300 Q120 240 260 290 T640 270 V400 H0 Z" fill="#2a0d06"/>
<g fill="#120504">
<rect x="250" y="190" width="140" height="120"/>
<rect x="236" y="150" width="40" height="160"/><polygon points="230,150 256,108 282,150"/>
<rect x="364" y="150" width="40" height="160"/><polygon points="358,150 384,108 410,150"/>
<rect x="298" y="120" width="44" height="190"/><polygon points="292,120 320,70 348,120"/>
<rect x="250" y="180" width="14" height="12"/><rect x="274" y="180" width="14" height="12"/><rect x="352" y="180" width="14" height="12"/><rect x="376" y="180" width="14" height="12"/>
</g>
<rect x="308" y="250" width="24" height="60" rx="12" fill="#ffb347"/>
<rect x="312" y="150" width="6" height="14" fill="#ffb347"/><rect x="323" y="150" width="6" height="14" fill="#ffb347"/>
<path d="M0 330 Q160 300 320 335 T640 320 V400 H0 Z" fill="#0b0303"/>{embers}"""


def harbor():
    r = _rng(5)
    blds, x = [], 0
    colors = ["#ff2e93", "#2ee6ff", "#b36bff"]
    for k in range(9):
        w = 55 + int(next(r) * 35)
        h = 110 + int(next(r) * 120)
        c = colors[k % 3]
        blds.append(f'<rect x="{x}" y="{290-h}" width="{w}" height="{h}" fill="#0a0820"/>')
        for wy in range(290 - h + 12, 280, 22):
            for wx in range(x + 8, x + w - 10, 16):
                if next(r) > 0.45:
                    blds.append(f'<rect x="{wx}" y="{wy}" width="7" height="9" fill="{c}" opacity=".8"/>')
        x += w + 4
    rain = "".join(
        (lambda a, b: f'<line x1="{a:.0f}" y1="{b:.0f}" x2="{a-6:.0f}" y2="{b+16:.0f}" stroke="#9cf" stroke-opacity=".3"/>')(next(r) * 640, next(r) * 330)
        for _ in range(40))
    return f"""<defs>
<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0b0b2a"/><stop offset="1" stop-color="#4a0f5c"/></linearGradient>
<filter id="glow"><feGaussianBlur stdDeviation="5"/></filter></defs>
<rect width="640" height="400" fill="url(#bg)"/>{''.join(blds)}
<rect x="430" y="70" width="150" height="46" rx="8" fill="none" stroke="#ff2e93" stroke-width="5" filter="url(#glow)"/>
<rect x="430" y="70" width="150" height="46" rx="8" fill="none" stroke="#ff8fc7" stroke-width="3"/>
<rect x="60" y="60" width="90" height="34" rx="6" fill="none" stroke="#2ee6ff" stroke-width="4" filter="url(#glow)"/>
<rect x="60" y="60" width="90" height="34" rx="6" fill="none" stroke="#b6f6ff" stroke-width="2"/>
<rect y="290" width="640" height="110" fill="#070618"/>
<g stroke-width="3" opacity=".5"><line x1="40" y1="315" x2="200" y2="315" stroke="#ff2e93"/><line x1="260" y1="335" x2="460" y2="335" stroke="#2ee6ff"/><line x1="120" y1="360" x2="300" y2="360" stroke="#b36bff"/></g>
<path d="M470 290 L520 290 L535 270 L455 270 Z" fill="#1c1840"/><rect x="490" y="250" width="6" height="20" fill="#1c1840"/>{rain}"""


SCENES = [space, cave, racer, castle, harbor]


def render(i, title):
    t = escape(title[:40])
    fs = 36 if len(title) <= 16 else 28 if len(title) <= 24 else 22
    body = SCENES[i % len(SCENES)]()
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="640" height="400" viewBox="0 0 640 400">{body}'
            '<defs><linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#000" stop-opacity="0"/>'
            '<stop offset="1" stop-color="#000" stop-opacity=".85"/></linearGradient></defs>'
            '<rect y="280" width="640" height="120" fill="url(#fade)"/>'
            f'<text x="320" y="352" font-family="sans-serif" font-size="{fs}" font-weight="bold" fill="#fff" text-anchor="middle">{t}</text>'
            '<text x="320" y="378" font-family="sans-serif" font-size="13" fill="#ffffffaa" text-anchor="middle" letter-spacing="2">FICTIONAL DEMO GAME</text></svg>')
