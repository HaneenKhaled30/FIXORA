"""Builds the original SVG illustrations used until photographs are placed in assets/hero/.
They are illustrations drawn for FIXORA (not photographs). Run:  python build_illustrations.py
Palette: FIXORA navy and gold."""
import random
from pathlib import Path

OUT = Path(__file__).resolve().parent
NAVY0, NAVY1, NAVY2, GOLD, GOLDD = "#08182C", "#0C2038", "#132941", "#DCB884", "#B8935A"


def write(name, body, w, h):
    (OUT / name).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" preserveAspectRatio="xMidYMid slice" role="img" aria-label="{name[:-4].replace("_", " ")} illustration">{body}</svg>', encoding="utf-8")


def skyline(w, base, color, seed, hmin, hmax, opacity=1.0, windows=False):
    r = random.Random(seed); x = -10; out = []
    while x < w + 10:
        bw, bh = r.randint(24, 60), r.randint(hmin, hmax)
        out.append(f'<rect x="{x}" y="{base - bh}" width="{bw}" height="{bh + 2}" fill="{color}"/>')
        if windows:
            for cx in range(max(1, (bw - 8) // 10)):
                for ry in range((bh - 12) // 15):
                    if r.random() < 0.12:
                        out.append(f'<rect x="{x + 5 + cx * 10}" y="{base - bh + 8 + ry * 15}" width="3.5" height="5.5" fill="{GOLD}" opacity="{r.choice([.5, .75, .95])}"/>')
        x += bw + r.randint(0, 3)
    return f'<g opacity="{opacity}">' + "".join(out) + "</g>"


# ----------------------------------------------------------------------------------- roads: cracked road, cone
W, H = 600, 480
write("tile_roads.svg", f'''
<defs><linearGradient id="s" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{NAVY0}"/><stop offset="1" stop-color="#3b5775"/></linearGradient>
<linearGradient id="r" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2a3b50"/><stop offset="1" stop-color="#16212f"/></linearGradient></defs>
<rect width="{W}" height="{H}" fill="url(#s)"/>
{skyline(W, 250, "#1f3a58", 5, 40, 150, .85)}{skyline(W, 262, NAVY1, 6, 30, 100, 1, True)}
<polygon points="0,{H} {W},{H} {W},300 380,255 220,255 0,300" fill="url(#r)"/>
<polygon points="0,300 220,255 205,255 0,285" fill="#33465c"/><polygon points="{W},300 380,255 395,255 {W},285" fill="#33465c"/>
<polygon points="298,258 302,258 330,{H} 270,{H}" fill="{GOLD}" opacity=".85"/>
<polyline points="90,430 150,395 140,360 205,330 190,300" fill="none" stroke="#0a121c" stroke-width="5" stroke-linejoin="round"/>
<polyline points="150,395 215,405 250,378" fill="none" stroke="#0a121c" stroke-width="4" stroke-linejoin="round"/>
<polyline points="450,440 410,395 440,365 400,335" fill="none" stroke="#0a121c" stroke-width="5" stroke-linejoin="round"/>
<ellipse cx="365" cy="418" rx="60" ry="14" fill="#0a121c" opacity=".55"/>
<polygon points="338,418 392,418 380,340 350,340" fill="#E3A33B"/><polygon points="345,382 385,382 382,360 348,360" fill="#F4EFE4"/>
<rect x="326" y="418" width="78" height="12" rx="3" fill="#C9772B"/>
<ellipse cx="365" cy="340" rx="15" ry="4" fill="#E3A33B"/>
<rect width="{W}" height="{H}" fill="{NAVY0}" opacity=".12"/>''', W, H)

# ----------------------------------------------------------------------------------- sanitation: bin and bags
write("tile_sanitation.svg", f'''
<defs><linearGradient id="s" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{NAVY0}"/><stop offset="1" stop-color="#46607d"/></linearGradient>
<linearGradient id="b" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#1f5a96"/><stop offset=".5" stop-color="#2F6FB0"/><stop offset="1" stop-color="#1f5a96"/></linearGradient></defs>
<rect width="{W}" height="{H}" fill="url(#s)"/>
{skyline(W, 330, "#20405f", 8, 60, 190, .8)}{skyline(W, 345, NAVY1, 9, 40, 120, 1, True)}
<rect y="345" width="{W}" height="{H - 345}" fill="#1a2634"/><rect y="345" width="{W}" height="14" fill="#3a4c62"/>
<rect x="150" y="190" width="300" height="190" rx="10" fill="url(#b)"/>
<rect x="136" y="170" width="328" height="34" rx="9" fill="#173f6a"/><rect x="226" y="205" width="148" height="10" rx="5" fill="#173f6a" opacity=".6"/>
<rect x="190" y="215" width="14" height="150" fill="#173f6a" opacity=".55"/><rect x="396" y="215" width="14" height="150" fill="#173f6a" opacity=".55"/>
<circle cx="190" cy="392" r="20" fill="{NAVY0}"/><circle cx="410" cy="392" r="20" fill="{NAVY0}"/><circle cx="190" cy="392" r="8" fill="#5b6b80"/><circle cx="410" cy="392" r="8" fill="#5b6b80"/>
<ellipse cx="86" cy="378" rx="52" ry="42" fill="{NAVY1}"/><ellipse cx="68" cy="362" rx="14" ry="9" fill="#2b4562"/><rect x="74" y="326" width="20" height="14" rx="5" fill="{NAVY1}"/>
<ellipse cx="520" cy="384" rx="58" ry="36" fill="#14283f"/><ellipse cx="545" cy="362" rx="34" ry="26" fill="#0f2034"/><ellipse cx="500" cy="372" rx="14" ry="8" fill="#2b4562"/>
<ellipse cx="300" cy="418" rx="260" ry="14" fill="#0a121c" opacity=".45"/>
<rect width="{W}" height="{H}" fill="{NAVY0}" opacity=".12"/>''', W, H)

# ----------------------------------------------------------------------------------- lighting: street lamp, sidewalk
write("tile_lighting.svg", f'''
<defs><linearGradient id="s" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{NAVY0}"/><stop offset="1" stop-color="#34506f"/></linearGradient>
<radialGradient id="g" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="{GOLD}" stop-opacity=".95"/><stop offset=".35" stop-color="{GOLD}" stop-opacity=".35"/><stop offset="1" stop-color="{GOLD}" stop-opacity="0"/></radialGradient></defs>
<rect width="{W}" height="{H}" fill="url(#s)"/>
{skyline(W, 300, "#1c3652", 3, 80, 220, .85)}{skyline(W, 318, NAVY1, 4, 60, 160, 1, True)}
<polygon points="0,{H} {W},{H} {W},330 0,345" fill="#243447"/>
<polygon points="0,{H} 120,{H} 250,338 0,345" fill="#2d4056"/>
<g stroke="#16212f" stroke-width="3"><line x1="40" y1="{H}" x2="190" y2="340"/><line x1="90" y1="{H}" x2="215" y2="338"/><line x1="0" y1="430" x2="300" y2="385"/><line x1="0" y1="400" x2="260" y2="368"/></g>
<circle cx="360" cy="130" r="170" fill="url(#g)"/>
<rect x="352" y="130" width="14" height="300" rx="5" fill="#0a121c"/><rect x="336" y="404" width="46" height="26" rx="5" fill="#0a121c"/>
<path d="M359 140 Q359 96 410 90 L470 90" fill="none" stroke="#0a121c" stroke-width="12" stroke-linecap="round"/>
<rect x="450" y="84" width="64" height="20" rx="9" fill="#0a121c"/><rect x="458" y="100" width="48" height="8" rx="4" fill="{GOLD}"/>
<polygon points="458,108 506,108 560,{H - 90} 404,{H - 90}" fill="{GOLD}" opacity=".16"/>
<rect width="{W}" height="{H}" fill="{NAVY0}" opacity=".1"/>''', W, H)

# ----------------------------------------------------------------------------------- About footer: wide city, bridge, lamps
W2, H2 = 1600, 380
rng = random.Random(21)
lamps = []
for i, x in enumerate(range(80, 1600, 190)):
    lamps.append(f'<circle cx="{x}" cy="{H2 - 62}" r="46" fill="url(#lg)"/><rect x="{x - 2}" y="{H2 - 100}" width="4" height="74" fill="{NAVY0}"/>'
                 f'<path d="M{x} {H2 - 98} q0 -10 14 -10" fill="none" stroke="{NAVY0}" stroke-width="3"/><circle cx="{x + 15}" cy="{H2 - 107}" r="4" fill="{GOLD}"/>')
cables, hangers = [], []
for tx1, tx2 in ((420, 1180),):
    cables.append(f'<path d="M0 262 Q{tx1 / 2:.0f} 232 {tx1} 128" fill="none" stroke="{GOLD}" stroke-opacity=".65" stroke-width="2.2"/>')
    cables.append(f'<path d="M{tx1} 128 Q{(tx1 + tx2) / 2:.0f} 330 {tx2} 128" fill="none" stroke="{GOLD}" stroke-opacity=".75" stroke-width="2.4"/>')
    cables.append(f'<path d="M{tx2} 128 Q{(tx2 + 1600) / 2:.0f} 232 1600 262" fill="none" stroke="{GOLD}" stroke-opacity=".65" stroke-width="2.2"/>')
    for x in range(tx1 + 30, tx2, 34):
        t = (x - tx1) / (tx2 - tx1); y = 128 + (1 - (2 * t - 1) ** 2) * 100 * 1.0
        hangers.append(f'<line x1="{x}" y1="{y:.0f}" x2="{x}" y2="276" stroke="{GOLD}" stroke-opacity=".35" stroke-width="1"/>')
bridge = (f'<rect x="0" y="274" width="{W2}" height="8" fill="{NAVY0}"/>' + "".join(cables) + "".join(hangers)
          + f'<rect x="{420 - 9}" y="120" width="18" height="170" fill="{NAVY0}"/><rect x="{1180 - 9}" y="120" width="18" height="170" fill="{NAVY0}"/>'
          + f'<rect x="{420 - 14}" y="156" width="28" height="7" fill="{NAVY0}"/><rect x="{1180 - 14}" y="156" width="28" height="7" fill="{NAVY0}"/>')
pin = (f'<g transform="translate(1010 74)"><circle cx="0" cy="22" r="40" fill="url(#lg)" opacity=".8"/>'
       f'<path d="M0 54 C-18 30 -22 20 -22 10 a22 22 0 0 1 44 0 C22 20 18 30 0 54z" fill="{GOLD}"/><circle cx="0" cy="10" r="8" fill="{NAVY1}"/></g>')
stars = "".join(f'<circle cx="{rng.randint(0, W2)}" cy="{rng.randint(6, 150)}" r="{rng.choice([.8, 1.1, 1.5])}" fill="#fff" opacity="{rng.choice([.25, .4, .6])}"/>' for _ in range(70))
def sk(base, color, seed, hmin, hmax, op, win=False):
    r = random.Random(seed); x = -10; o = []
    while x < W2 + 10:
        bw, bh = r.randint(30, 80), r.randint(hmin, hmax)
        o.append(f'<rect x="{x}" y="{base - bh}" width="{bw}" height="{bh + 2}" fill="{color}"/>')
        if r.random() < .22: o.append(f'<rect x="{x + bw / 2 - 1.5:.0f}" y="{base - bh - r.randint(14, 40)}" width="3" height="40" fill="{color}"/>')
        if win:
            for cx in range(max(1, (bw - 10) // 12)):
                for ry in range((bh - 14) // 17):
                    if r.random() < .13: o.append(f'<rect x="{x + 6 + cx * 12}" y="{base - bh + 9 + ry * 17}" width="4" height="6" fill="{GOLD}" opacity="{r.choice([.5, .75, .95])}"/>')
        x += bw + r.randint(0, 3)
    return f'<g opacity="{op}">' + "".join(o) + "</g>"
write("../about_footer_city.svg", f'''
<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{NAVY0}"/><stop offset=".6" stop-color="{NAVY2}"/><stop offset="1" stop-color="#3a5472"/></linearGradient>
<radialGradient id="glow" cx=".38" cy="1" r=".6"><stop offset="0" stop-color="{GOLD}" stop-opacity=".5"/><stop offset=".5" stop-color="{GOLD}" stop-opacity=".1"/><stop offset="1" stop-color="{GOLD}" stop-opacity="0"/></radialGradient>
<radialGradient id="lg" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="{GOLD}" stop-opacity=".85"/><stop offset=".4" stop-color="{GOLD}" stop-opacity=".25"/><stop offset="1" stop-color="{GOLD}" stop-opacity="0"/></radialGradient></defs>
<rect width="{W2}" height="{H2}" fill="url(#sky)"/><rect width="{W2}" height="{H2}" fill="url(#glow)"/>{stars}
{sk(300, "#27415e", 31, 60, 200, .7)}{sk(310, "#17304c", 32, 50, 170, .95, True)}{bridge}{sk(330, NAVY1, 33, 30, 110, 1, True)}
<rect y="{H2 - 52}" width="{W2}" height="52" fill="{NAVY0}"/><rect y="{H2 - 52}" width="{W2}" height="3" fill="{GOLD}" opacity=".5"/>
<g stroke="{GOLD}" stroke-opacity=".55" stroke-width="3" stroke-dasharray="46 40"><line x1="0" y1="{H2 - 22}" x2="{W2}" y2="{H2 - 22}"/></g>
{"".join(lamps)}{pin}''', W2, H2)
print("written:", sorted(p.name for p in OUT.glob("*.svg")), "+ ../about_footer_city.svg")
