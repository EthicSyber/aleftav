"""Generate the Aleftav menorah symbol, banner and favicon as SVG (text converted to paths, so they
look the same everywhere, including on GitHub where web fonts can't load inside an image).

  pip install fonttools brotli uharfbuzz
  python3 scripts/brand/make_brand.py          # writes assets/*.svg and src/aleftav/web/favicon.svg

The social preview PNGs are 1280x640 screenshots of banner(theme, animate=False, h=640, social=True):
assets/social-preview.png ("light") and assets/social-preview-onyx.png ("onyx"). Upload one in the
repository's Settings -> General -> Social preview.
"""
import math
import re
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from textpath import text_path  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
F = os.path.join(ROOT, "src", "aleftav", "web", "fonts") + "/"
SERIF = F + "source-serif-4-latin-600-normal.woff2"
SERIF_R = F + "source-serif-4-latin-400-normal.woff2"
HEB = F + "noto-serif-hebrew-hebrew-600-normal.woff2"
SANS = F + "inter-latin-500-normal.woff2"

THEMES = {
    "light": dict(gold="#A87A22", gold2="#D2A84A", ink="#1F1B16", quiet="#6B6258", accent="#3F4A8A", bg="#FBF8F3"),
    "dark": dict(gold="#D9B25E", gold2="#F1D58C", ink="#ECE7DF", quiet="#A39C92", accent="#9DA8E8", bg="#15171C"),
    # the website's Onyx theme: black, white and gold (used for assets/social-preview-onyx.png)
    "onyx": dict(gold="#E2BE5A", gold2="#F1D58C", ink="#F7F5F0", quiet="#A29E95", accent="#F2F0EA", bg="#050505"),
}


# --------------------------------------------------------------------------- the menorah, in a 400 x 400 box
def menorah(cx=200.0, top=120.0, theme=None, animate=True, delay=0.0, sw=11):
    """Seven lamps on a central stem, three pairs of arms as nested half-circles, a stepped base."""
    g = theme
    radii = [46, 92, 138]
    lamp_y = top                                       # where the cups sit
    stem_bottom = 330
    parts = []

    def draw(d, i, extra=""):
        a = f' style="animation-delay:{delay + 0.18 * i:.2f}s"' if animate else ""
        return f'<path class="{"draw" if animate else ""}" pathLength="1" d="{d}" {extra}{a}/>'

    # stem and arms
    parts.append(draw(f"M{cx} {stem_bottom} V{lamp_y + 6}", 0))          # the stem grows upward
    for n, r in enumerate(radii):                                          # each arm flows down from its lamp into the stem
        y0 = lamp_y + 6 + r
        parts.append(draw(f"M{cx - r} {lamp_y + 6} A{r} {r} 0 0 0 {cx} {y0}", 2 + n * 0.6))
        parts.append(draw(f"M{cx + r} {lamp_y + 6} A{r} {r} 0 0 1 {cx} {y0}", 2 + n * 0.6))
    # knops: small decorative bands where the arms meet the stem
    knops = "".join(f'<rect x="{cx - 9}" y="{lamp_y + 6 + r - 3.5}" width="18" height="7" rx="3.5"/>' for r in radii)
    # cups: small almond cups at each lamp
    xs = [cx - radii[2], cx - radii[1], cx - radii[0], cx, cx + radii[0], cx + radii[1], cx + radii[2]]
    cups = "".join(
        f'<path d="M{x - 15} {lamp_y - 4} Q{x} {lamp_y + 18} {x + 15} {lamp_y - 4} Z"/>' for x in xs)
    # base: two steps
    base = (f'<rect x="{cx - 52}" y="{stem_bottom - 2}" width="104" height="16" rx="3"/>'
            f'<rect x="{cx - 78}" y="{stem_bottom + 16}" width="156" height="18" rx="3"/>')
    # flames: teardrops, lit from the centre outward
    order = [3, 2, 4, 1, 5, 0, 6]
    flames = []
    for k, idx in enumerate(order):
        x = xs[idx]
        fd = (f"M{x} {lamp_y - 52} C{x + 4} {lamp_y - 36} {x + 13} {lamp_y - 26} {x + 13} {lamp_y - 17} "
              f"C{x + 13} {lamp_y - 9} {x + 7} {lamp_y - 5} {x} {lamp_y - 5} "
              f"C{x - 7} {lamp_y - 5} {x - 13} {lamp_y - 9} {x - 13} {lamp_y - 17} "
              f"C{x - 13} {lamp_y - 26} {x - 4} {lamp_y - 36} {x} {lamp_y - 52} Z")
        inner = (f"M{x} {lamp_y - 30} C{x + 3} {lamp_y - 22} {x + 6} {lamp_y - 17} {x + 6} {lamp_y - 13} "
                 f"C{x + 6} {lamp_y - 9} {x + 3} {lamp_y - 8} {x} {lamp_y - 8} "
                 f"C{x - 3} {lamp_y - 8} {x - 6} {lamp_y - 9} {x - 6} {lamp_y - 13} "
                 f"C{x - 6} {lamp_y - 17} {x - 3} {lamp_y - 22} {x} {lamp_y - 30} Z")
        if animate:
            light = delay + 1.5 + 0.16 * k
            flicker = 1.6 + (idx % 3) * 0.37
            st = (f' style="animation: light .7s ease-out {light:.2f}s both, '
                  f'flicker {flicker:.2f}s ease-in-out {light + 0.7:.2f}s infinite alternate"')
        else:
            st = ""
        flames.append(f'<g class="{"flame" if animate else ""}"{st}>'
                      f'<path d="{fd}" fill="url(#flame)"/><path d="{inner}" fill="#FFF6D8" opacity=".85"/></g>')
    glow = "".join(f'<circle cx="{x}" cy="{lamp_y - 22}" r="30"/>' for x in xs)
    fade = f' class="fade" style="animation-delay:{delay + 0.9:.2f}s"' if animate else ""
    glowfade = f' class="fade" style="animation-delay:{delay + 2.4:.2f}s"' if animate else ""
    return f"""
  <g fill="url(#glow)" {glowfade}>{glow}</g>
  <g fill="none" stroke="url(#gold)" stroke-width="{sw}" stroke-linecap="round">{''.join(parts)}</g>
  <g fill="url(#gold)"{fade}>{knops}{cups}{base}</g>
  {''.join(flames)}"""


def defs(t):
    return f"""<defs>
    <linearGradient id="gold" gradientUnits="userSpaceOnUse" x1="0" y1="60" x2="0" y2="380">
      <stop offset="0" stop-color="{t['gold2']}"/><stop offset="1" stop-color="{t['gold']}"/>
    </linearGradient>
    <linearGradient id="flame" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#FFE7A3"/><stop offset=".55" stop-color="#FFB547"/><stop offset="1" stop-color="#E8741E"/>
    </linearGradient>
    <radialGradient id="glow">
      <stop offset="0" stop-color="#FFC45C" stop-opacity=".38"/><stop offset="1" stop-color="#FFC45C" stop-opacity="0"/>
    </radialGradient>
  </defs>"""


STYLE = """<style>
    .draw { stroke-dasharray: 1; animation: draw 1.4s cubic-bezier(.6,0,.3,1) both; }
    .fade { animation: fade .9s ease-out both; }
    .rise { animation: rise 1.1s cubic-bezier(.2,.7,.2,1) both; }
    .flame { transform-box: fill-box; transform-origin: 50% 100%; }
    @keyframes draw { from { stroke-dashoffset: 1; } to { stroke-dashoffset: 0; } }
    @keyframes fade { from { opacity: 0; } to { opacity: 1; } }
    @keyframes rise { from { opacity: 0; transform: translateY(14px); } to { opacity: 1; transform: none; } }
    @keyframes light { from { opacity: 0; transform: scale(.2); } to { opacity: 1; transform: scale(1); } }
    @keyframes flicker { from { transform: scale(1, 1) skewX(0deg); } 50% { transform: scale(.96, 1.05) skewX(1.5deg); } to { transform: scale(1.02, .97) skewX(-1.5deg); } }
    @media (prefers-reduced-motion: reduce) { * { animation: none !important; } }
  </style>"""


def logo(theme, animate=True):
    t = THEMES[theme]
    word, ww = text_path(SERIF, "Aleftav", 66)
    word, ww = text_path(SERIF, "Aleftav", 66, x=200 - ww / 2, y=448)
    heb, hw = text_path(HEB, "אֵת", 30, rtl=True)
    heb, hw = text_path(HEB, "אֵת", 30, x=200 - hw / 2, y=368.5, rtl=True)
    rise = ' class="rise" style="animation-delay:2.6s"' if animate else ""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="30 40 340 440" width="340" height="440" role="img" aria-labelledby="t">
  <title id="t">Aleftav: a seven-branched menorah</title>
  {defs(t)}
  {STYLE if animate else ""}
  {menorah(theme=t, animate=animate)}
  <g{rise}><path d="{word}" fill="{t['ink']}"/></g>
</svg>
"""


def banner(theme, animate=True, w=1280, h=360, social=False):
    t = THEMES[theme]
    oy = (h - 360) / 2                                  # centre the 360-high design vertically
    s = 0.92
    mx, my = 70, oy + 2
    tx = 470
    title, tw = text_path(SERIF, "Aleftav", 124, x=tx, y=oy + 186)
    heb, hw = text_path(HEB, "אֵת", 58, x=0, y=0, rtl=True)
    heb, hw = text_path(HEB, "אֵת", 58, x=tx + tw + 30, y=oy + 183, rtl=True)
    tag1, _ = text_path(SANS, "Read and study the Bible in Hebrew, Aramaic and Greek", 28, x=tx + 4, y=oy + 252)
    tag2, _ = text_path(SANS, "Transliteration · word meanings · parsha · extra-biblical reading", 21,
                        x=tx + 4, y=oy + 292)
    line_y = oy + 211
    a = (lambda d: f' class="rise" style="animation-delay:{d}s"') if animate else (lambda d: "")
    bgrect = f'<rect width="{w}" height="{h}" fill="{t["bg"]}"/>' if social else ""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="t">
  <title id="t">Aleftav: read and study the Bible in Hebrew, Aramaic and Greek</title>
  {defs(t)}
  {STYLE if animate else ""}
  {bgrect}
  <g transform="translate({mx} {my}) scale({s})">{menorah(theme=t, animate=animate)}</g>
  <g{a(2.3)}><path d="{title}" fill="{t['ink']}"/><path d="{heb}" fill="{t['gold']}"/></g>
  <g{a(2.6)}><rect x="{tx + 4}" y="{line_y}" width="72" height="3" rx="1.5" fill="{t['gold']}"/></g>
  <g{a(2.8)}><path d="{tag1}" fill="{t['ink']}" opacity=".88"/></g>
  <g{a(3.0)}><path d="{tag2}" fill="{t['quiet']}"/></g>
</svg>
"""


def favicon():
    t = THEMES["light"]
    d = THEMES["dark"]
    body = menorah(theme=t, animate=False, sw=16)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="40 50 320 330">
  {defs(t)}
  <style>@media (prefers-color-scheme: dark) {{ #gold stop:first-child {{ stop-color: {d['gold2']}; }} #gold stop:last-child {{ stop-color: {d['gold']}; }} }}</style>
  {body}
</svg>
"""


def home_mark():
    """The menorah alone, for the website's home page. It is inlined into the page, so its gold follows the
    site's theme (Day, Parchment, Night) through CSS variables; ids are prefixed so they can't clash."""
    t = dict(gold="var(--gold-2, #A87A22)", gold2="var(--gold-2, #D2A84A)")
    d = defs(dict(THEMES["light"], **t))
    d = d.replace('stop-color="var(--gold-2, #D2A84A)"', 'style="stop-color:var(--gold-2, #D2A84A)"', 1)
    d = d.replace('stop-color="var(--gold-2, #A87A22)"', 'style="stop-color:var(--gold, #A87A22)"', 1)
    body = menorah(animate=True)
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="40 40 320 320" class="home-menorah" role="img" aria-label="A seven-branched menorah">
  {d}
  {STYLE}
  {body}
</svg>
"""
    for i in ("gold", "flame", "glow"):
        svg = svg.replace(f'id="{i}"', f'id="hm-{i}"').replace(f"url(#{i})", f"url(#hm-{i})")
    # inlined <style> applies to the whole page, so scope the animation classes and keyframes too
    for c in ("draw", "fade", "rise", "flame", "light", "flicker"):
        svg = re.sub(rf'(?<=[ ."]){c}(?=[ "{{,])', f"hm-{c}", svg)
    svg = svg.replace("* { animation: none !important; }", ".home-menorah * { animation: none !important; }")
    return svg


def tidy(svg):
    return re.sub(r"(\d+\.\d)\d+", r"\1", svg)


if __name__ == "__main__":
    out = os.path.join(ROOT, "assets")
    fav = os.path.join(ROOT, "src", "aleftav", "web", "favicon.svg")
    os.makedirs(out, exist_ok=True)
    for th in THEMES:
        open(os.path.join(out, f"logo-{th}.svg"), "w").write(tidy(logo(th)))
        open(os.path.join(out, f"banner-{th}.svg"), "w").write(tidy(banner(th)))
    open(fav, "w").write(tidy(favicon()))
    open(os.path.join(ROOT, "src", "aleftav", "web", "menorah.svg"), "w").write(tidy(home_mark()))
    print("wrote assets/logo-*.svg, assets/banner-*.svg, src/aleftav/web/favicon.svg")
