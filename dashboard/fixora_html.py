"""FIXORA visual identity as HTML/CSS builders.

Pure Python (no Streamlit import) so the components can be rendered and checked on their own.
Design tokens were sampled from the supplied references: logo navy #0C2038, cream #FCF8EF, dark navy sidebar
#08182C-#132941, gold #DCB884, near-white cards #F8F8F8.
HTML is emitted without blank lines or indentation (Markdown would otherwise treat it as text or code).
"""
from __future__ import annotations

import base64
import html as _html
from functools import lru_cache
from pathlib import Path

ASSETS = Path(__file__).resolve().parent / "assets"

NAVY_0, NAVY_1, NAVY_2 = "#08182C", "#0C2038", "#132941"
GOLD, GOLD_DARK = "#DCB884", "#B8935A"
CREAM, CARD, PAGE = "#FCF8EF", "#F8F8F8", "#E7E6EB"
INK, MUTED = "#0C2038", "#5B6B80"
KPI_TONES = {      # tile background, accent colour, sparkline colour (sampled from the reference dashboard)
    "total": ("#091426", "#F2B84B", "#4F86C6"),
    "resolution": ("#0B242B", "#52C28A", "#52C28A"),
    "time": ("#0D203E", "#6AA7F0", "#6AA7F0"),
    "recurring": ("#1E1B3A", "#B08CF0", "#B08CF0"),
}
CATEGORY_COLORS = {   # one fixed colour per category, used in every chart
    "Waste & Sanitation Condition": "#0C2038",
    "Water, Sewer & Drainage": "#2F6FB0",
    "Street / Road Condition": "#E3A33B",
    "Traffic Signals & Street Signs": "#C9772B",
    "Sidewalk / Curb Condition": "#7F8FA6",
    "Street Light Condition": "#6EB1F0",
}
FONT_HEAD = "'Cormorant Garamond', Georgia, 'Times New Roman', serif"
FONT_BODY = "'Inter', 'Segoe UI', system-ui, -apple-system, Arial, sans-serif"


def _h(s: str) -> str:
    """Flatten HTML: no blank lines, no indentation."""
    return "".join(line.strip() for line in s.strip().splitlines())


def esc(s) -> str:
    return _html.escape(str(s), quote=True)


@lru_cache(maxsize=32)
def data_uri(path: str | Path) -> str:
    p = Path(path)
    mime = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp",
            ".svg": "image/svg+xml", ".ico": "image/x-icon"}[p.suffix.lower()]
    return f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode("ascii")


HERO_SLOTS = {   # slot -> (file names looked for in assets/hero/, illustration used until a photo is provided,
    #                  maximum size in px when a photo is used, crop focus "x% y%")
    "background": (("hero_background", "hero"), "hero_skyline.svg", 1600, "50% 62%"),
    "roads": (("tile_roads",), "hero_fallback/tile_roads.svg", 900, "50% 55%"),
    "sanitation": (("tile_sanitation",), "hero_fallback/tile_sanitation.svg", 900, "50% 24%"),
    "lighting": (("tile_lighting",), "hero_fallback/tile_lighting.svg", 900, "50% 22%"),
}
PHOTO_MAX_PX = 1600


@lru_cache(maxsize=16)
def _photo_uri(path: str, mtime: float, max_px: int = PHOTO_MAX_PX) -> str:
    """Photograph as a data URI, downscaled to at most `max_px` on the long side (keeps the page light)."""
    p = Path(path)
    try:
        from PIL import Image
        import io
        with Image.open(p) as im:
            im = im.convert("RGB")
            if max(im.size) > max_px:
                im.thumbnail((max_px, max_px))
            buf = io.BytesIO()
            im.save(buf, "JPEG", quality=84, optimize=True)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
    except Exception:  # noqa: BLE001 - fall back to the file as it is
        return data_uri(p)


def hero_slot(slot: str) -> tuple[str, bool]:
    """(image URI, is_photo). A photo named hero_background / tile_roads / tile_sanitation / tile_lighting
    (.jpg .jpeg .png .webp) in assets/hero/ replaces that slot's illustration; no code change is needed (decision D6)."""
    names, fallback, max_px, _focus = HERO_SLOTS[slot]
    for name in names:
        for ext in ("jpg", "jpeg", "png", "webp"):
            f = ASSETS / "hero" / f"{name}.{ext}"
            if f.exists():
                return _photo_uri(str(f), f.stat().st_mtime, max_px), True
    return data_uri(ASSETS / fallback), False


def hero_image_uri() -> str:
    return hero_slot("background")[0]


# ------------------------------------------------------------------------------------------------ CSS
def css() -> str:
    return "\n".join(l.strip() for l in _css_text().splitlines() if l.strip())


def _css_text() -> str:
    return f"""
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@500;600;700&family=Inter:wght@400;500;600;700&display=swap');
:root {{ --navy0:{NAVY_0}; --navy1:{NAVY_1}; --navy2:{NAVY_2}; --gold:{GOLD}; --gold-dark:{GOLD_DARK};
        --cream:{CREAM}; --card:{CARD}; --ink:{INK}; --muted:{MUTED}; }}
html, body, [class*="st-"]:not([data-testid="stIconMaterial"]):not([class*="material-symbols"]), .stApp {{ font-family:{FONT_BODY}; color:{INK}; }}
.stApp {{ background:linear-gradient(180deg,{PAGE} 0%,#EEEDF1 100%); }}
h1,h2,h3,.fx-serif {{ font-family:{FONT_HEAD} !important; color:{NAVY_1}; letter-spacing:.2px; }}
h1 {{ font-weight:700 !important; }} h2,h3 {{ font-weight:600 !important; }}
#MainMenu, footer {{ visibility:hidden; }}
header[data-testid="stHeader"] {{ background:transparent; }}
.block-container {{ padding-top:1.1rem; padding-bottom:2rem; max-width:1480px; }}

/* sidebar */
section[data-testid="stSidebar"] {{ background:linear-gradient(180deg,{NAVY_0} 0%,{NAVY_1} 62%,{NAVY_2} 100%); width:262px !important; min-width:262px !important; }}
section[data-testid="stSidebar"] > div {{ padding-top:.4rem; }}
section[data-testid="stSidebar"] * {{ color:#D5DDEA; }}
section[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"] {{ border-radius:999px; padding:.58rem 1rem; margin:.12rem .2rem; transition:all .15s; }}
section[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"]:hover {{ background:rgba(220,184,132,.14); }}
section[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"][aria-current="page"] {{ background:linear-gradient(90deg,#E7CBA0,{GOLD}); }}
section[data-testid="stSidebar"] a[data-testid="stPageLink-NavLink"][aria-current="page"] * {{ color:{NAVY_0} !important; font-weight:600; }}
.fx-side-logo {{ background:{CREAM}; border-radius:16px; margin:.6rem .4rem 1.1rem .4rem; padding:.8rem .9rem; text-align:center; box-shadow:0 4px 14px rgba(0,0,0,.35); border:1px solid rgba(220,184,132,.55); }}
.fx-side-logo img {{ width:100%; max-width:170px; height:auto; display:block; margin:0 auto; }}
.fx-side-foot {{ margin:1.2rem .6rem 0 .6rem; font-size:.72rem; line-height:1.35; color:#8FA0B8 !important; border-top:1px solid rgba(220,184,132,.25); padding-top:.7rem; }}

/* top bar */
.fx-topbar {{ display:flex; justify-content:flex-end; align-items:center; gap:.7rem; margin:-.2rem 0 .5rem 0; }}
.fx-badge {{ display:inline-flex; align-items:center; gap:.5rem; background:{NAVY_1}; color:#fff; border:1px solid rgba(220,184,132,.55); border-radius:999px; padding:.34rem .95rem; font-size:.86rem; font-weight:500; }}
.fx-badge svg {{ width:16px; height:16px; }}

/* hero */
.fx-hero {{ position:relative; min-height:300px; border-radius:26px; overflow:hidden; border:1.5px solid rgba(220,184,132,.7); box-shadow:0 10px 28px rgba(8,24,44,.28); background-color:{NAVY_0}; background-size:cover; background-position:center; }}
.fx-hero::before {{ content:""; position:absolute; inset:0; background:linear-gradient(90deg,rgba(8,24,44,.88) 0%,rgba(8,24,44,.45) 55%,rgba(8,24,44,.05) 100%); }}
.fx-hero-in {{ position:relative; padding:2.2rem 2.8rem; color:#fff; }}
.fx-hero .welcome {{ font-family:{FONT_HEAD}; font-size:1.9rem; font-weight:500; }}
.fx-hero .brand {{ font-family:{FONT_HEAD}; font-size:5rem; font-weight:700; line-height:1; letter-spacing:.06em; margin:.1rem 0 .5rem 0; }}
.fx-hero .brand span {{ color:{GOLD}; }}
.fx-hero .tag {{ font-family:{FONT_HEAD}; font-size:1.7rem; font-weight:600; }}
.fx-hero .rule {{ width:92px; height:3px; background:{GOLD}; margin:.7rem 0 .8rem 0; border-radius:2px; }}
.fx-hero .desc {{ font-size:1.02rem; color:#E7ECF4; max-width:34rem; }}

/* KPI tiles on Home */
.fx-tiles {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:1rem; margin:1.1rem 0 1rem 0; }}
.fx-tile {{ border-radius:16px; padding:.95rem 1.1rem; color:#fff; display:flex; flex-direction:column; gap:.35rem; box-shadow:0 6px 16px rgba(8,24,44,.25); border:1px solid rgba(255,255,255,.07); }}
.fx-tile-top {{ display:flex; align-items:center; gap:.8rem; }}
.fx-tile-icon {{ width:42px; height:42px; flex:0 0 42px; border-radius:50%; display:flex; align-items:center; justify-content:center; background:rgba(255,255,255,.08); }}
.fx-tile-icon svg {{ width:24px; height:24px; }}
.fx-tile-value {{ font-size:1.6rem; font-weight:700; line-height:1.1; }}
.fx-tile-label {{ font-size:.82rem; color:#C3CEDF; }}
.fx-tile-sub {{ font-size:.76rem; color:#F2E2C4; font-weight:500; }}
.fx-spark {{ margin-top:.15rem; }}
.fx-spark svg {{ width:100%; height:38px; display:block; }}
.fx-spark small {{ display:block; font-size:.66rem; color:#9FB0C8; margin-top:.1rem; }}

/* generic cards, notes, sources */
div[data-testid="stVerticalBlockBorderWrapper"] {{ background:#fff; border-radius:18px !important; border:1px solid rgba(8,24,44,.09) !important; box-shadow:0 4px 14px rgba(8,24,44,.07); }}
.fx-card-title {{ display:flex; align-items:center; gap:.5rem; font-weight:600; font-size:1.02rem; color:{NAVY_1}; margin-bottom:.3rem; }}
.fx-card-title svg {{ width:18px; height:18px; }}
.fx-legend {{ display:flex; flex-direction:column; gap:.55rem; margin-top:.4rem; }}
.fx-legend div {{ display:flex; align-items:center; justify-content:space-between; gap:.6rem; font-size:.9rem; }}
.fx-legend i {{ display:inline-block; width:10px; height:10px; border-radius:50%; margin-right:.55rem; }}
.fx-legend b {{ font-weight:600; }}
.fx-note {{ border-left:4px solid {GOLD}; background:rgba(220,184,132,.16); border-radius:10px; padding:.6rem .9rem; font-size:.86rem; color:{NAVY_1}; margin:.4rem 0 .7rem 0; }}
.fx-note.warn {{ border-left-color:#C9772B; background:rgba(201,119,43,.10); }}
.fx-source {{ font-size:.74rem; color:{MUTED}; margin:.25rem 0 .9rem 0; }}
.fx-source code {{ font-size:.72rem; background:rgba(12,32,56,.06); border-radius:4px; padding:0 .25rem; }}
.fx-section {{ font-family:{FONT_HEAD}; font-size:1.7rem; font-weight:700; color:{NAVY_1}; margin:1.1rem 0 .2rem 0; }}
.fx-sub {{ color:{MUTED}; font-size:.92rem; margin-bottom:.5rem; }}

/* stat cards (Overview) */
.fx-stats {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(210px,1fr)); gap:.9rem; margin:.4rem 0 .6rem 0; }}
.fx-stat {{ background:#fff; border-radius:16px; padding:.85rem 1rem; border:1px solid rgba(8,24,44,.09); box-shadow:0 4px 12px rgba(8,24,44,.06); border-top:4px solid {GOLD}; }}
.fx-stat .k {{ font-size:.72rem; font-weight:600; letter-spacing:.06em; color:{GOLD_DARK}; text-transform:uppercase; }}
.fx-stat .v {{ font-size:1.65rem; font-weight:700; color:{NAVY_1}; line-height:1.15; margin:.1rem 0; }}
.fx-stat .l {{ font-size:.84rem; color:{INK}; font-weight:500; }}
.fx-stat .d {{ font-size:.76rem; color:{MUTED}; margin-top:.2rem; }}

/* footer */
.fx-footer {{ position:relative; margin-top:1.2rem; border-radius:18px; overflow:hidden; background:linear-gradient(90deg,{NAVY_0},{NAVY_2}); min-height:96px; }}
.fx-footer img {{ position:absolute; right:0; bottom:0; height:100%; width:62%; object-fit:cover; opacity:.55; }}
.fx-footer p {{ position:relative; margin:0; padding:1.5rem 2rem; font-family:{FONT_HEAD}; font-size:1.35rem; font-weight:600; color:#fff; }}
.fx-footer p span {{ color:{GOLD}; }}

/* About */
.fx-about-logo {{ background:{CREAM}; border-radius:24px; padding:1.4rem; text-align:center; border:1px solid rgba(220,184,132,.7); box-shadow:0 8px 24px rgba(8,24,44,.12); }}
.fx-about-logo img {{ width:100%; max-width:560px; height:auto; }}
.fx-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(230px,1fr)); gap:.9rem; margin:.5rem 0 1rem 0; }}
.fx-box {{ background:#fff; border-radius:16px; padding:1rem 1.1rem; border:1px solid rgba(8,24,44,.09); box-shadow:0 4px 12px rgba(8,24,44,.06); }}
.fx-box h4 {{ font-family:{FONT_HEAD}; font-size:1.2rem; margin:0 0 .3rem 0; color:{NAVY_1}; }}
.fx-box p {{ margin:0; font-size:.9rem; color:{INK}; }}
.fx-flow {{ display:grid; grid-template-columns:repeat(7,minmax(0,1fr)); gap:.5rem; margin:.6rem 0 1rem 0; }}
.fx-step {{ position:relative; background:{NAVY_1}; color:#fff; border-radius:14px; padding:.8rem .6rem .8rem .6rem; text-align:center; border:1px solid rgba(220,184,132,.5); }}
.fx-step .n {{ display:inline-flex; width:30px; height:30px; border-radius:50%; background:{GOLD}; color:{NAVY_0}; font-weight:700; align-items:center; justify-content:center; margin-bottom:.4rem; }}
.fx-step .t {{ font-size:.8rem; line-height:1.25; }}
.fx-limit {{ display:flex; gap:.7rem; align-items:flex-start; background:#fff; border-radius:12px; padding:.7rem .9rem; border:1px solid rgba(8,24,44,.09); margin:.4rem 0; font-size:.92rem; }}
.fx-limit b {{ color:{GOLD_DARK}; }}
.fx-tag {{ display:inline-block; font-size:.7rem; font-weight:700; letter-spacing:.05em; border-radius:999px; padding:.15rem .6rem; margin-right:.4rem; }}
.fx-tag.v {{ background:rgba(82,194,138,.18); color:#17724B; }} .fx-tag.i {{ background:rgba(201,119,43,.16); color:#9A5517; }}
.fx-ins h4 {{ font-family:{FONT_HEAD}; font-size:1.35rem; margin:.2rem 0 .3rem 0; color:{NAVY_1}; }}
.fx-ins p {{ margin:.25rem 0; font-size:.93rem; }} .fx-ins .lab {{ font-weight:600; color:{GOLD_DARK}; }}
.fx-ins ul {{ margin:.2rem 0 .3rem 1.1rem; padding:0; font-size:.88rem; }}
/* Home hero v2 */
.fx-hero2 {{ position:relative; border-radius:26px; overflow:hidden; border:1.5px solid rgba(220,184,132,.7); box-shadow:0 10px 28px rgba(8,24,44,.28); background-color:{NAVY_0}; background-size:cover; background-position:center; }}
.fx-hero2::before {{ content:""; position:absolute; inset:0; background:linear-gradient(90deg,rgba(8,24,44,.93) 0%,rgba(8,24,44,.74) 42%,rgba(8,24,44,.35) 100%); }}
.fx-hero2.photo::before {{ background:linear-gradient(90deg,rgba(8,24,44,.92) 0%,rgba(8,24,44,.70) 42%,rgba(8,24,44,.26) 100%); }}
.fx-hero2.photo::after {{ content:""; position:absolute; inset:0; background:rgba(12,32,56,.22); mix-blend-mode:multiply; pointer-events:none; z-index:0; }}
.fx-hero2-in {{ position:relative; z-index:2; display:grid; grid-template-columns:minmax(0,1.05fr) minmax(0,.95fr); gap:1rem; min-height:350px; }}
.fx-hero2-text {{ padding:2.3rem 0 2.1rem 2.8rem; color:#fff; align-self:center; }}
.fx-hero2 .welcome {{ font-family:{FONT_HEAD}; font-size:1.9rem; font-weight:500; }}
.fx-hero2 .brand {{ font-family:{FONT_HEAD}; font-size:5rem; font-weight:700; line-height:1; letter-spacing:.06em; margin:.1rem 0 .5rem 0; }}
.fx-hero2 .brand span {{ color:{GOLD}; }}
.fx-hero2 .tag {{ font-family:{FONT_HEAD}; font-size:1.7rem; font-weight:600; }}
.fx-hero2 .rule {{ width:92px; height:3px; background:{GOLD}; margin:.7rem 0 .8rem 0; border-radius:2px; }}
.fx-hero2 .desc {{ font-size:1.02rem; color:#E7ECF4; max-width:32rem; }}
.fx-hero2-tiles {{ display:grid; grid-template-columns:1fr 1fr; grid-template-rows:1fr 1fr; gap:10px; padding:16px 16px 16px 0; }}
.fx-timg {{ position:relative; background-size:cover; background-position:center; border-radius:16px; overflow:hidden; border:1.5px solid rgba(220,184,132,.8); box-shadow:0 6px 16px rgba(0,0,0,.35); min-height:120px; }}
.fx-timg::after {{ content:""; position:absolute; inset:0; background:linear-gradient(180deg,rgba(8,24,44,0) 55%,rgba(8,24,44,.55) 100%); }}
.fx-timg.t1 {{ grid-row:1 / span 2; }}
.fx-timg span {{ position:absolute; left:12px; bottom:10px; z-index:1; font-size:.74rem; font-weight:500; color:#fff; background:rgba(8,24,44,.72); border:1px solid rgba(220,184,132,.5); border-radius:999px; padding:.14rem .65rem; }}
.fx-explore {{ text-align:left; }}
.fx-explore .ic {{ width:40px; height:40px; border-radius:12px; background:linear-gradient(135deg,{NAVY_1},{NAVY_2}); display:flex; align-items:center; justify-content:center; margin-bottom:.5rem; }}
.fx-explore .ic svg {{ width:22px; height:22px; }}
.fx-explore h4 {{ font-family:{FONT_HEAD}; font-size:1.25rem; margin:.1rem 0 .25rem 0; color:{NAVY_1}; }}
.fx-explore p {{ font-size:.84rem; margin:0 0 .4rem 0; color:{MUTED}; min-height:2.5em; }}
@media (max-width: 900px) {{ .fx-hero2-in {{ grid-template-columns:1fr; min-height:0; }} .fx-hero2-text {{ padding:1.8rem 1.4rem .6rem 1.4rem; }}
  .fx-hero2 .brand {{ font-size:3.4rem; }} .fx-hero2 .welcome {{ font-size:1.5rem; }} .fx-hero2 .tag {{ font-size:1.3rem; }}
  .fx-hero2-tiles {{ grid-template-columns:repeat(3,minmax(0,1fr)); grid-template-rows:130px; padding:.4rem 14px 14px 14px; }} .fx-timg.t1 {{ grid-row:auto; }} }}
@media (max-width: 560px) {{ .fx-hero2-tiles {{ grid-template-rows:100px; gap:6px; }} .fx-timg {{ min-height:0; }} .fx-timg span {{ font-size:.62rem; left:6px; bottom:6px; padding:.1rem .45rem; }} }}
@media (max-width: 1100px) {{ .fx-tiles {{ grid-template-columns:repeat(2,minmax(0,1fr)); }} .fx-flow {{ grid-template-columns:repeat(2,minmax(0,1fr)); }} .fx-hero .brand {{ font-size:3.6rem; }} }}
@media (max-width: 560px) {{ .fx-tiles {{ grid-template-columns:1fr; }} }}
"""


# ------------------------------------------------------------------------------------------------ icons
ICONS = {
    "warning": '<svg viewBox="0 0 24 24" fill="none"><path d="M12 3.2 2.4 20h19.2L12 3.2z" fill="{c}" fill-opacity=".18" stroke="{c}" stroke-width="1.8" stroke-linejoin="round"/><path d="M12 9.5v5M12 17.2v.1" stroke="{c}" stroke-width="2" stroke-linecap="round"/></svg>',
    "check": '<svg viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="9" fill="{c}" fill-opacity=".2" stroke="{c}" stroke-width="1.8"/><path d="M7.8 12.4l2.7 2.7 5.7-6" stroke="{c}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    "clock": '<svg viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="9" fill="{c}" fill-opacity=".2" stroke="{c}" stroke-width="1.8"/><path d="M12 7v5.2l3.4 2" stroke="{c}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    "cycle": '<svg viewBox="0 0 24 24" fill="none"><path d="M4.5 12a7.5 7.5 0 0 1 12.9-5.2L19.5 9M19.5 4.5V9H15M19.5 12a7.5 7.5 0 0 1-12.9 5.2L4.5 15M4.5 19.5V15H9" stroke="{c}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    "calendar": '<svg viewBox="0 0 24 24" fill="none"><rect x="3.5" y="5" width="17" height="15" rx="2.5" stroke="{c}" stroke-width="1.8"/><path d="M3.5 10h17M8 3v4M16 3v4" stroke="{c}" stroke-width="1.8" stroke-linecap="round"/></svg>',
    "pin": '<svg viewBox="0 0 24 24" fill="none"><path d="M12 21s-6.5-6.2-6.5-11a6.5 6.5 0 0 1 13 0c0 4.8-6.5 11-6.5 11z" fill="{c}" fill-opacity=".2" stroke="{c}" stroke-width="1.8"/><circle cx="12" cy="10" r="2.3" stroke="{c}" stroke-width="1.8"/></svg>',
    "bars": '<svg viewBox="0 0 24 24" fill="none"><path d="M5 20V11M12 20V4M19 20v-6" stroke="{c}" stroke-width="2.4" stroke-linecap="round"/></svg>',
}


def icon(name: str, color: str = GOLD_DARK) -> str:
    return ICONS[name].replace("{c}", color)


# ------------------------------------------------------------------------------------------------ components
def sidebar_logo() -> str:
    return _h(f'<div class="fx-side-logo"><img alt="FIXORA" src="{data_uri(ASSETS / "fixora_monogram.png")}"/></div>')


def sidebar_footer() -> str:
    return _h('<div class="fx-side-foot">FIXORA &middot; academic BIDM project<br>Business Intelligence &amp; Data Mining</div>')


def topbar(period_label: str) -> str:
    return _h(f'<div class="fx-topbar"><span class="fx-badge">{icon("calendar", GOLD)}{esc(period_label)}</span></div>')


def hero(title_small: str, tagline: str, description: str) -> str:
    """Home hero: text on the left, three separate image tiles on the right (each replaceable on its own)."""
    bg, bg_photo = hero_slot("background")
    bg_focus = HERO_SLOTS["background"][3] if bg_photo else "center"
    tiles_html = ""
    for cls, slot, label in (("t1", "roads", "Streets &amp; Roads"), ("t2", "sanitation", "Sanitation"), ("t3", "lighting", "Street Lighting")):
        uri, photo = hero_slot(slot)
        kind = "photograph" if photo else "illustration"
        focus = HERO_SLOTS[slot][3] if photo else "center"
        tiles_html += f'<div class="fx-timg {cls}" role="img" aria-label="{label} ({kind})" title="{label} ({kind})" style="background-image:url(\'{uri}\');background-position:{focus}"><span>{label}</span></div>'
    return _h(f"""
<div class="fx-hero2{" photo" if bg_photo else ""}" style="background-image:url('{bg}');background-position:{bg_focus}"><div class="fx-hero2-in">
<div class="fx-hero2-text"><div class="welcome">{esc(title_small)}</div>
<div class="brand">FIX<span>ORA</span></div>
<div class="tag">{esc(tagline)}</div><div class="rule"></div>
<div class="desc">{esc(description)}</div></div>
<div class="fx-hero2-tiles">{tiles_html}</div></div></div>""")


def explore_card(title: str, description: str, icon_name: str) -> str:
    return _h(f'<div class="fx-explore"><div class="ic">{icon(icon_name, GOLD)}</div><h4>{esc(title)}</h4><p>{esc(description)}</p></div>')


def sparkline(values: list[float], color: str, label: str) -> str:
    """Daily curve as inline SVG. A plain line: no arrows or markers that would suggest a trend (decision D7)."""
    if not values or len(values) < 2:
        return ""
    lo, hi = min(values), max(values)
    span = (hi - lo) or 1.0
    w, h, pad = 200.0, 38.0, 3.0
    pts = [(pad + i * (w - 2 * pad) / (len(values) - 1), h - pad - (v - lo) / span * (h - 2 * pad)) for i, v in enumerate(values)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = f"{pts[0][0]:.1f},{h} {line} {pts[-1][0]:.1f},{h}"
    gid = "g" + color.strip("#")
    return _h(f"""<div class="fx-spark"><svg viewBox="0 0 {w:.0f} {h:.0f}" preserveAspectRatio="none">
<defs><linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{color}" stop-opacity=".35"/><stop offset="1" stop-color="{color}" stop-opacity="0"/></linearGradient></defs>
<polygon points="{area}" fill="url(#{gid})"/><polyline points="{line}" fill="none" stroke="{color}" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"/></svg>
<small>{esc(label)}</small></div>""")


def kpi_tile(kind: str, icon_name: str, value: str, label: str, sub: str = "", curve: list[float] | None = None,
             curve_label: str = "") -> str:
    bg, accent, spark = KPI_TONES[kind]
    sub_html = f'<div class="fx-tile-sub">{esc(sub)}</div>' if sub else ""
    return _h(f"""
<div class="fx-tile" style="background:linear-gradient(135deg,{bg},#0b1930)">
<div class="fx-tile-top"><div class="fx-tile-icon">{icon(icon_name, accent)}</div>
<div><div class="fx-tile-value">{esc(value)}</div><div class="fx-tile-label">{esc(label)}</div>{sub_html}</div></div>
{sparkline(curve or [], spark, curve_label)}</div>""")


def tiles(*tile_html: str) -> str:
    return _h(f'<div class="fx-tiles">{"".join(tile_html)}</div>')


def card_title(text: str, icon_name: str = "bars") -> str:
    return _h(f'<div class="fx-card-title">{icon(icon_name, GOLD_DARK)}{esc(text)}</div>')


def legend(items: list[tuple[str, str, str]]) -> str:
    """items: (colour, name, value text)."""
    rows = "".join(f'<div><span><i style="background:{c}"></i>{esc(n)}</span><b>{esc(v)}</b></div>' for c, n, v in items)
    return _h(f'<div class="fx-legend">{rows}</div>')


def stat_cards(items: list[dict]) -> str:
    """items: dict(k=code, v=value, l=label, d=detail)."""
    out = "".join(
        f'<div class="fx-stat"><div class="k">{esc(i["k"])}</div><div class="v">{esc(i["v"])}</div>'
        f'<div class="l">{esc(i["l"])}</div>' + (f'<div class="d">{esc(i["d"])}</div>' if i.get("d") else "") + "</div>"
        for i in items)
    return _h(f'<div class="fx-stats">{out}</div>')


def note(text: str, kind: str = "info") -> str:
    return _h(f'<div class="fx-note {"warn" if kind == "warn" else ""}">{text}</div>')


def source_line(text: str) -> str:
    """text already formatted by sources.source_text (backticks become <code>)."""
    parts = esc(text).split("`")
    out = "".join(f"<code>{p}</code>" if i % 2 else p for i, p in enumerate(parts))
    return _h(f'<div class="fx-source">{out}</div>')


def section(title: str, subtitle: str = "") -> str:
    sub = f'<div class="fx-sub">{esc(subtitle)}</div>' if subtitle else ""
    return _h(f'<div class="fx-section">{esc(title)}</div>{sub}')


def footer(tagline_html: str) -> str:
    skyline = data_uri(ASSETS / "footer_skyline.svg")
    return _h(f'<div class="fx-footer"><img alt="" src="{skyline}"/><p>{tagline_html}</p></div>')


def about_logo() -> str:
    return _h(f'<div class="fx-about-logo"><img alt="FIXORA logo" src="{data_uri(ASSETS / "fixora_logo_full.png")}"/></div>')


def box_grid(items: list[tuple[str, str]]) -> str:
    return _h('<div class="fx-grid">' + "".join(f'<div class="fx-box"><h4>{esc(t)}</h4><p>{esc(d)}</p></div>' for t, d in items) + "</div>")


def workflow(stages: list[str]) -> str:
    return _h('<div class="fx-flow">' + "".join(f'<div class="fx-step"><div class="n">{i}</div><div class="t">{esc(s)}</div></div>' for i, s in enumerate(stages, 1)) + "</div>")


def limit_rows(items: list[str]) -> str:
    return _h("".join(f'<div class="fx-limit"><b>{i}</b><span>{esc(t)}</span></div>' for i, t in enumerate(items, 1)))


def image_inline(path: Path, caption: str = "") -> str:
    cap = f'<div class="fx-source">{esc(caption)}</div>' if caption else ""
    return _h(f'<img alt="{esc(caption)}" style="width:100%;border-radius:12px;border:1px solid rgba(8,24,44,.1)" src="{data_uri(path)}"/>{cap}')


def insight_card(i: dict) -> str:
    """One Stage 7 insight: finding, evidence with sources, recommendation, limitation."""
    tag = i.get("tag", "Interpretation")
    cls = "v" if tag.lower().startswith("verified") else "i"
    ev = "".join(f"<li>{esc(e['text'])}</li>" for e in i.get("evidence", []))
    rec = f'<p><span class="lab">Recommendation.</span> {esc(i["recommendation"])}</p>' if i.get("recommendation") else ""
    lim = f'<p><span class="lab">Limitation.</span> {esc(i["limitation"])}</p>' if i.get("limitation") else ""
    return _h(f'<div class="fx-ins"><span class="fx-tag {cls}">[{esc(tag)}]</span><span class="fx-source">{esc(i.get("id", ""))}</span>'
              f'<h4>{esc(i["title"])}</h4><p>{esc(i["finding"])}</p><ul>{ev}</ul>{rec}{lim}</div>')
