"""Visual components for the About page (objectives, limitations, city footer). Pure HTML/CSS builders, no Streamlit.

Classes are prefixed `fxa-` and the CSS is loaded by the About page only, so no other page is affected.
"""
from __future__ import annotations

from fixora_html import ASSETS, CREAM, GOLD, GOLD_DARK, INK, MUTED, NAVY_0, NAVY_1, NAVY_2, FONT_HEAD, _h, data_uri, esc

# 24x24 line icons; {c} is replaced by the colour
ICON = {
    "analyze": '<svg viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 20V10M10 20V4M16 20v-7"/><circle cx="18.2" cy="7.2" r="2.6"/><path d="M20.2 9.2 22 11"/></svg>',
    "recurring": '<svg viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4.5 12a7.5 7.5 0 0 1 12.9-5.2L19.5 9M19.5 4.5V9H15M19.5 12a7.5 7.5 0 0 1-12.9 5.2L4.5 15M4.5 19.5V15H9"/></svg>',
    "hotspot": '<svg viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 21s-6-5.6-6-10.2a6 6 0 0 1 12 0C18 15.4 12 21 12 21z"/><circle cx="12" cy="10.6" r="2.2"/><path d="M4 21h3M17 21h3" opacity=".7"/></svg>',
    "performance": '<svg viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 17a8 8 0 1 1 16 0"/><path d="M12 17l4-5"/><circle cx="12" cy="17" r="1.2"/><path d="M6.4 11.4l1 .7M12 7.6v1.2M17.6 11.4l-1 .7" opacity=".7"/></svg>',
    "decision": '<svg viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M9.2 17.5h5.6M10 20.5h4"/><path d="M12 3.5a6 6 0 0 0-3.4 10.9c.6.5.9 1.1.9 1.8v.3h5v-.3c0-.7.3-1.3.9-1.8A6 6 0 0 0 12 3.5z"/></svg>',
    "scope": '<svg viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3.5" y="5" width="17" height="15" rx="2.5"/><path d="M3.5 10h17M8 3v4M16 3v4"/><path d="M9 15h6" opacity=".7"/></svg>',
    "status": '<svg viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="8.5" stroke-dasharray="3.2 2.6"/><path d="M8.2 12.4l2.5 2.5 5-5.4"/></svg>',
    "export": '<svg viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6 3.5h8l4 4V20.5H6z"/><path d="M14 3.5v4h4"/><path d="M10.2 12.2a2 2 0 1 1 2.6 1.9c-.6.3-.8.6-.8 1.2M12 17.6v.1"/></svg>',
    "coords": '<svg viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 21s-6-5.6-6-10.2a6 6 0 0 1 12 0C18 15.4 12 21 12 21z" stroke-dasharray="3 2.4"/><path d="M10 9.4l4 4M14 9.4l-4 4"/></svg>',
    "threshold": '<svg viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 8h16M4 16h16"/><circle cx="9" cy="8" r="2.2" fill="{c}" fill-opacity=".2"/><circle cx="15.5" cy="16" r="2.2" fill="{c}" fill-opacity=".2"/></svg>',
}


def icon(name: str, color: str) -> str:
    return ICON[name].replace("{c}", color)


CSS = f"""
.fxa-intro {{ text-align:center; margin:1.4rem 0 .2rem 0; }}
.fxa-eyebrow {{ display:inline-block; font-size:.72rem; font-weight:700; letter-spacing:.16em; text-transform:uppercase; color:{GOLD_DARK}; }}
.fxa-title {{ font-family:{FONT_HEAD}; font-size:2.5rem; font-weight:700; color:{NAVY_1}; line-height:1.1; margin:.25rem 0 .35rem 0; }}
.fxa-rule {{ width:84px; height:3px; background:linear-gradient(90deg,{GOLD},{GOLD_DARK}); border-radius:2px; margin:.4rem auto 1.3rem auto; }}
.fxa-objs {{ display:flex; flex-wrap:wrap; justify-content:center; gap:1.1rem; margin:0 0 1rem 0; }}
.fxa-obj {{ position:relative; flex:1 1 290px; max-width:392px; background:#fff; border-radius:22px; padding:1.35rem 1.35rem 1.2rem 1.35rem; border:1px solid rgba(8,24,44,.09); box-shadow:0 8px 22px rgba(8,24,44,.08); overflow:hidden; transition:transform .18s, box-shadow .18s; }}
.fxa-obj:hover {{ transform:translateY(-3px); box-shadow:0 14px 30px rgba(8,24,44,.14); }}
.fxa-obj::before {{ content:""; position:absolute; left:0; top:0; right:0; height:4px; background:linear-gradient(90deg,{GOLD},{GOLD_DARK}); }}
.fxa-obj .num {{ position:absolute; top:.7rem; right:1.1rem; font-family:{FONT_HEAD}; font-size:2.6rem; font-weight:700; line-height:1; color:rgba(184,147,90,.26); }}
.fxa-badge {{ width:56px; height:56px; border-radius:17px; background:linear-gradient(135deg,{NAVY_1},{NAVY_2}); display:flex; align-items:center; justify-content:center; margin-bottom:.85rem; box-shadow:0 6px 14px rgba(12,32,56,.28); }}
.fxa-badge svg {{ width:28px; height:28px; }}
.fxa-obj h3 {{ font-family:{FONT_HEAD}; font-size:1.5rem; font-weight:700; color:{NAVY_1}; margin:0 0 .35rem 0; line-height:1.15; padding-right:2.6rem; }}
.fxa-obj p {{ font-size:.92rem; color:{INK}; margin:0 0 .75rem 0; }}
.fxa-chips span {{ display:inline-block; font-size:.72rem; font-weight:600; color:{NAVY_1}; background:rgba(220,184,132,.28); border:1px solid rgba(184,147,90,.45); border-radius:999px; padding:.1rem .65rem; margin:0 .3rem .3rem 0; }}
.fxa-lims-wrap {{ margin:2.6rem 0 1rem 0; background:linear-gradient(180deg,rgba(252,248,239,.92),rgba(252,248,239,.55)); border:1px solid rgba(220,184,132,.55); border-radius:28px; padding:.4rem 1.4rem 1.5rem 1.4rem; }}
.fxa-lims {{ display:flex; flex-wrap:wrap; justify-content:center; gap:.9rem; }}
.fxa-lim {{ flex:1 1 340px; max-width:520px; display:flex; gap:1rem; align-items:flex-start; background:#fff; border-radius:18px; padding:1rem 1.15rem; border:1px solid rgba(8,24,44,.08); border-left:5px solid {GOLD}; box-shadow:0 4px 14px rgba(8,24,44,.06); }}
.fxa-lim .ic {{ flex:0 0 46px; width:46px; height:46px; border-radius:50%; background:rgba(220,184,132,.28); border:1px solid rgba(184,147,90,.5); display:flex; align-items:center; justify-content:center; }}
.fxa-lim .ic svg {{ width:24px; height:24px; }}
.fxa-lim .tag {{ font-size:.66rem; font-weight:700; letter-spacing:.13em; text-transform:uppercase; color:{GOLD_DARK}; }}
.fxa-lim h4 {{ font-family:{FONT_HEAD}; font-size:1.25rem; font-weight:700; color:{NAVY_1}; margin:.05rem 0 .2rem 0; }}
.fxa-lim p {{ font-size:.9rem; color:{INK}; margin:0; }}
.fxa-foot {{ position:relative; margin:2.2rem 0 .2rem 0; border-radius:26px; overflow:hidden; width:100%; height:clamp(230px,24vw,380px); background:transparent; }}
.fxa-foot img {{ position:absolute; inset:0; width:100%; height:100%; object-fit:cover; object-position:center bottom; -webkit-mask-image:linear-gradient(180deg,transparent 0%,#000 34%); mask-image:linear-gradient(180deg,transparent 0%,#000 34%); }}
.fxa-foot::after {{ content:""; position:absolute; inset:0; background:linear-gradient(90deg,rgba(8,24,44,.55),rgba(8,24,44,0) 62%); pointer-events:none; }}
.fxa-foot .cap {{ position:absolute; z-index:2; left:2.4rem; top:44%; transform:translateY(-50%); font-family:{FONT_HEAD}; font-size:2rem; font-weight:700; line-height:1.15; color:#fff; max-width:34rem; text-shadow:0 2px 14px rgba(8,24,44,.7); }}
.fxa-foot .cap span {{ color:{GOLD}; }}
@media (max-width: 760px) {{
  .fxa-title {{ font-size:2rem; }}
  .fxa-obj {{ flex-basis:100%; max-width:none; }}
  .fxa-lims-wrap {{ padding:.2rem .8rem 1rem .8rem; border-radius:22px; }}
  .fxa-lim {{ flex-basis:100%; max-width:none; }}
  .fxa-foot {{ height:250px; border-radius:20px; }}
  .fxa-foot .cap {{ left:1.2rem; font-size:1.3rem; max-width:15rem; top:36%; }}
}}
"""


def style_block() -> str:
    return "<style>" + "\n".join(l.strip() for l in CSS.splitlines() if l.strip()) + "</style>"


def heading(eyebrow: str, title: str) -> str:
    return _h(f'<div class="fxa-intro"><span class="fxa-eyebrow">{esc(eyebrow)}</span><div class="fxa-title">{esc(title)}</div></div><div class="fxa-rule"></div>')


def objectives(items: list[dict]) -> str:
    """items: icon, title, text, pages (list of dashboard pages where the objective can be followed)."""
    cards = ""
    for n, it in enumerate(items, 1):
        chips = "".join(f"<span>{esc(p)}</span>" for p in it["pages"])
        cards += (f'<div class="fxa-obj"><div class="num">{n:02d}</div><div class="fxa-badge">{icon(it["icon"], GOLD)}</div>'
                  f'<h3>{esc(it["title"])}</h3><p>{esc(it["text"])}</p><div class="fxa-chips">{chips}</div></div>')
    return _h(f'<div class="fxa-objs">{cards}</div>')


def limitations(items: list[dict]) -> str:
    """items: icon, tag, title, text."""
    cards = "".join(
        f'<div class="fxa-lim"><div class="ic">{icon(it["icon"], NAVY_1)}</div><div><div class="tag">{esc(it["tag"])}</div>'
        f'<h4>{esc(it["title"])}</h4><p>{esc(it["text"])}</p></div></div>' for it in items)
    return _h(f'<div class="fxa-lims-wrap">{{HEAD}}<div class="fxa-lims">{cards}</div></div>')


def city_footer(caption_html: str) -> str:
    src = data_uri(ASSETS / "about_footer_city.svg")
    return _h(f'<div class="fxa-foot"><img alt="Stylised city with a bridge and street lights at dusk (illustration)" src="{src}"/><div class="cap">{caption_html}</div></div>')
