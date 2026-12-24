"""Draws the README images into assets/. Colors, fonts and flowers come from juwitajessica.com.

Run: python3 scripts/build.py   (needs fonttools and brotli)
"""
import base64, io, json
from pathlib import Path
from xml.sax.saxutils import escape
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

SRC, OUT = Path(__file__).parent / "src", Path(__file__).parent.parent / "assets"
CREAM, CREAM2, TAN, WINE, WINE2, WINEDK, INK, MUTED, PAPER, LEAF = "#FFFCEF #F8F0DA #EEDFBF #66001F #851335 #4A0016 #22070E #6B4A52 #FFFEF8 #B8B186".split()
SHAPES = json.loads((SRC / "shapes.json").read_text())

FONT = {}
for key, file in (("R", "poppins-400"), ("M", "poppins-500"), ("B", "poppins-600"), ("H", "playpen")):
    f = TTFont(SRC / f"{file}.woff2")
    if "fvar" in f: f = instancer.instantiateVariableFont(f, {"wght": 450})
    f.flavor = None; b = io.BytesIO(); f.save(b)
    FONT[key] = (b.getvalue(), f.getBestCmap(), f["hmtx"].metrics, f["head"].unitsPerEm)

def width(s, size, font, ls=0):
    _, cmap, m, upm = FONT[font]
    return sum(m[cmap[ord(c)]][0] for c in s) * size / upm + ls * len(s)

def b64(data, mime): return f"data:{mime};base64,{base64.b64encode(data).decode()}"


class Svg:
    def __init__(self, w, h, title, pad=(0, 0)):
        self.w, self.h, self.title, self.pad = w, h, title, pad
        self.body, self.css, self.defs, self.chars = [], [], {}, {}

    def add(self, *s): self.body += s
    def style(self, s): self.css.append(s)

    def text(self, x, y, s, size, font="R", fill=INK, anchor="start", ls=0, fit=None):
        if fit and width(s, size, font, ls) > fit:
            raise SystemExit(f"text too wide ({width(s, size, font, ls):.0f} > {fit}): {s}")
        self.chars.setdefault(font, set()).update(s)
        l = f' letter-spacing="{ls}"' if ls else ""
        return f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" fill="{fill}" text-anchor="{anchor}"{l} xml:space="preserve">{escape(s)}</text>'

    def rich(self, x, y, parts, size, anchor="start", ls=0):
        """parts: (text, font, fill). One line in several colors."""
        x -= sum(width(t, size, f, ls) for t, f, _ in parts) / 2 if anchor == "middle" else 0
        out = ""
        for t, f, c in parts:
            out += self.text(round(x, 1), y, t, size, f, c, ls=ls); x += width(t, size, f, ls)
        return out

    def flower(self, kind, cx, cy, size, petal, center, cls="", style=""):
        a, b = SHAPES[kind]
        self.defs[kind] = f'<path id="{kind}p" d="{a}"/><path id="{kind}c" d="{b}"/>'
        k = size / 200
        return (f'<g transform="translate({cx} {cy}) scale({k:.3f})"><g class="{cls}" style="{style}"><g transform="translate(-100 -100)">'
                f'<use href="#{kind}p" fill="{petal}"/><use href="#{kind}c" fill="{center}"/></g></g></g>')

    def tulip(self, cx, base, h, leaf, bloom, cls=""):
        a, b = SHAPES["tu"]; k = h / 138.65
        return (f'<g transform="translate({cx} {base}) scale({k:.3f})"><g class="{cls}"><g transform="translate(-838.2 -2210)">'
                f'<path d="{a}" fill="{leaf}" fill-rule="evenodd"/><path d="{b}" fill="{bloom}" fill-rule="evenodd"/></g></g></g>')

    def icon(self, name, x, y, size, color, sw=1.5):
        return (f'<g transform="translate({x} {y}) scale({size/24:.3f})" fill="none" stroke="{color}" stroke-width="{sw}" '
                f'stroke-linecap="round" stroke-linejoin="round">{SHAPES.get(name) or DOODLES[name]}</g>')

    def pill(self, x, y, s, size=16, font="R", fill="none", ink=WINE, stroke=None, pad=14, h=None):
        w = width(s, size, font) + pad * 2; h = h or size * 1.9
        return (f'<rect x="{x}" y="{y}" width="{w:.1f}" height="{h:.1f}" rx="{h/2:.1f}" fill="{fill}" stroke="{stroke or "none"}" stroke-width="1.5"/>'
                + self.text(round(x + w / 2, 1), round(y + h / 2 + size * .35, 1), s, size, font, ink, "middle")), w

    def save(self, name):
        faces = ""
        for k, chars in self.chars.items():
            o = subset.Options(); o.flavor = "woff2"; o.layout_features = ["kern"]; o.hinting = False
            f = TTFont(io.BytesIO(FONT[k][0]), recalcTimestamp=False); s = subset.Subsetter(o); s.populate(text="".join(sorted(chars))); s.subset(f)
            f.flavor = "woff2"; b = io.BytesIO(); f.save(b)
            faces += f'@font-face{{font-family:{k};src:url({b64(b.getvalue(), "font/woff2")})}}'
        css = faces + "".join(self.css) + "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
        OUT.mkdir(exist_ok=True)
        px, py = self.pad; w, h = self.w + 2 * px, self.h + 2 * py
        (OUT / name).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-px} {-py} {w} {h}" width="{w}" height="{h}" role="img">'
            f'<title>{escape(self.title)}</title><style>{css}</style><defs>{"".join(self.defs.values())}</defs>{"".join(self.body)}</svg>')

DOODLES = {
    "mic": '<rect x="9" y="3" width="6" height="10.5" rx="3"/><path d="M5.8 11.2a6.2 6.2 0 0 0 12.4 0M12 17.4v3.4M9 20.8h6"/>',
    "racket": '<ellipse cx="9.6" cy="8.6" rx="5.4" ry="6.2" transform="rotate(-38 9.6 8.6)"/><path d="M13.6 13.4l6 6.8M6.4 6.6l6.2 5M9.4 4l4.6 4.4M6 10.6l5.6-6.8"/><circle cx="19" cy="6" r="1.9"/>',
    "brush": '<path d="M20.4 3.6c-4.8 2-8.4 5.4-10.4 9.4l2.4 2.2c3.8-2.4 6.8-6.4 8-11.6zM9.4 13.8c-2.4 0-3.4 1.6-3.6 3.4-.1 1.2-.9 2-2 2.4 3.4 1.6 7.6.6 7.8-3.4"/>',
}
SWAY = "@keyframes sw{0%,100%{transform:rotate(-7deg)}50%{transform:rotate(7deg)}}.sw{animation:sw 7s ease-in-out infinite}"
FLOAT = "@keyframes fl{0%,100%{transform:none}50%{transform:translateY(-7px)}}.fl{animation:fl 5s ease-in-out infinite}"
GROW = "@keyframes gr{0%,100%{transform:rotate(-4deg)}50%{transform:rotate(4deg) scaleY(1.04)}}.gr{animation:gr 4.4s ease-in-out infinite}"


# ---------- header ----------
def header(theme):
    dark = theme == "dark"
    bg, ink, acc, soft = (WINE, CREAM, TAN, "#E9CFC6") if dark else (CREAM, INK, WINE, MUTED)
    s = Svg(1000, 496, "Hi, I'm Juwita Jessica Pangestu. Finance and Information Systems at UW Foster.")
    s.defs["c"] = '<clipPath id="c"><rect width="1000" height="470" rx="40"/></clipPath>'
    s.style("@keyframes bl{0%{transform:scale(0) rotate(-120deg)}70%{transform:scale(1.07) rotate(8deg)}100%{transform:none}}.bl{animation:bl 1.5s cubic-bezier(.3,.7,.3,1) backwards}"
            "@keyframes sw{0%,100%{transform:rotate(-8deg)}50%{transform:rotate(8deg)}}.sw{animation:sw 9s ease-in-out infinite}"
            "@keyframes sp{to{transform:rotate(360deg)}}.sp{animation:sp 16s linear infinite}"
            "@keyframes hp{0%,24%,100%{transform:none}12%{transform:translateY(-9px)}}.hp{animation:hp 3.6s ease-in-out infinite}"
            "@keyframes up{from{opacity:0;transform:translateY(22px)}}.up{animation:up .9s cubic-bezier(.2,.7,.3,1) backwards}"
            "@keyframes ln{0%,6%{stroke-dashoffset:175}22%,92%{stroke-dashoffset:0}100%{stroke-dashoffset:-175}}.ln{stroke-dasharray:175;animation:ln 7s ease-in-out infinite}")
    s.add(f'<g clip-path="url(#c)"><rect width="1000" height="470" fill="{bg}"/>')
    def bloom(kind, x, y, size, p, c, delay, cls="sw", dur=9):
        inner = s.flower(kind, 0, 0, size, p, c, cls, f"animation-duration:{dur}s")
        s.add(f'<g transform="translate({x} {y})"><g class="bl" style="animation-delay:{delay}s">{inner}</g></g>')
    big, tan, small = ((CREAM, WINE), (TAN, WINE), (CREAM, WINE)) if dark else ((WINE, CREAM), (TAN, WINE), (WINE, CREAM))
    bloom("fA", 900, 165, 400, *big, .1); bloom("fB", 690, 345, 250, *tan, .4, dur=7)
    bloom("fA", 655, 92, 74, *small, .7, "sp"); bloom("fA", 442, 262, 40, *small, .9, "sp", 11); bloom("fB", 905, 420, 58, *tan, 1, "sp", 13)
    x = 56
    for i, (c, dy, r) in enumerate(zip("jessica", (0, 7, -3, 6, -4, 5, -2), (-6, 8, -8, 6, -5, 7, -6))):
        w = width(c, 33, "H")
        s.add(f'<g class="hp" style="animation-delay:{i*.13:.2f}s"><g transform="rotate({r} {x+w/2:.0f} {62+dy})">{s.text(round(x, 1), 68 + dy, c, 33, "H", acc)}</g></g>'); x += w + 2
    up = lambda d, t: f'<g class="up" style="animation-delay:{d}s">{t}</g>'
    s.add(up(.1, s.text(56, 146, "Hi, I’m", 25, "R", ink)), up(.2, s.text(53, 211, "Juwita Jessica", 65, "B", ink, ls=-1.6)),
          up(.3, s.text(53, 278, "Pangestu", 65, "B", acc, ls=-1.6)),
          up(.45, s.rich(56, 330, [("Finance & Information Systems ", "M", ink), ("@ UW Foster", "M", acc)], 22)),
          up(.55, s.rich(56, 366, [("Finance, strategy and AI, shaped with ", "R", ink), ("creativity.", "R", acc)], 20)))
    lx = 56 + width("Finance, strategy and AI, shaped with ", 20, "R"); lw = width("creativity", 20, "R")
    s.add(f'<path class="ln" d="M{lx:.0f} 376q{lw/4:.0f} -6 {lw/2:.0f} 0t{lw/2:.0f} -1" fill="none" stroke="{acc}" stroke-width="2.5" stroke-linecap="round"/>',
          up(.7, s.text(56, 424, "Open to full-time roles in strategy, finance & product · 2027", 16, "R", soft)), "</g>")
    s.save(f"header-{theme}.svg")


# ---------- diary ----------
def diary():
    s = Svg(1000, 610, "Jessica's diary opens: nice to meet you, what I'm into, and singing, tennis, digital art and exploring after class.")
    turn = lambda n, *k: s.style(f"@keyframes {n}{{{''.join(k)}}}.{n}{{transform-origin:500px 300px;animation:{n} 20s infinite}}")
    IN, UT = "animation-timing-function:ease-in", "animation-timing-function:ease-out"
    turn("cf", f"0%,7%{{transform:none;{IN}}}9.5%,95%{{transform:scaleX(0);{UT}}}97.5%,100%{{transform:none}}")
    turn("cb", f"0%,9.5%{{transform:scaleX(0);{UT}}}12%,92.5%{{transform:none;{IN}}}95%,100%{{transform:scaleX(0)}}")
    turn("lf", f"0%,50%{{transform:none;{IN}}}52.5%,97.5%{{transform:scaleX(0)}}97.6%,100%{{transform:none}}")
    turn("lb", f"0%,52.5%{{transform:scaleX(0);{UT}}}55%,92.5%{{transform:none;{IN}}}95%,100%{{transform:scaleX(0)}}")
    s.style(".cf,.lb{transform:scaleX(0)}@keyframes bk{0%,7%,97.5%,100%{transform:translateX(-215px)}12%,92.5%{transform:none}}.bk{animation:bk 20s ease-in-out infinite}"
            "@keyframes bob{0%,100%{transform:rotate(-5deg)}50%{transform:rotate(6deg) translateY(-3px)}}.bob{transform-box:fill-box;transform-origin:center;animation:bob 2.4s ease-in-out infinite}" + SWAY)
    s.defs["g"] = ('<linearGradient id="gl"><stop offset=".86" stop-color="#4A0016" stop-opacity="0"/><stop offset="1" stop-color="#4A0016" stop-opacity=".1"/></linearGradient>'
                   '<linearGradient id="gr"><stop offset="0" stop-color="#4A0016" stop-opacity=".1"/><stop offset=".14" stop-color="#4A0016" stop-opacity="0"/></linearGradient>'
                   '<clipPath id="ph"><rect x="165" y="78" width="240" height="256" rx="34"/></clipPath><clipPath id="cv"><path d="M500 30h414a16 16 0 0 1 16 16v508a16 16 0 0 1-16 16H500z"/></clipPath>')
    L = "M500 30H86a16 16 0 0 0-16 16v508a16 16 0 0 0 16 16h414z"; P = "M500 30h414a16 16 0 0 1 16 16v508a16 16 0 0 1-16 16H500z"
    page = lambda d, g: f'<path d="{d}" fill="{PAPER}"/><path d="{d}" fill="url(#{g})"/>'
    left = lambda: f'<path d="{L}" transform="translate(-9 9)" fill="{TAN}"/><path d="M490 569h20v10h-20z" fill="{TAN}"/>' + page(L, "gl")
    s.add(f'<g class="bk"><path d="{P}" transform="translate(9 9)" fill="{TAN}"/>', page(P, "gr"))
    # page 4: after class
    s.add(s.rich(715, 122, [("After ", "M", INK), ("class", "M", WINE)], 40, "middle", -.8))
    for i, (ic, l) in enumerate((("mic", "singing"), ("racket", "tennis"), ("brush", "digital art"), ("i-pin", "exploring"))):
        x, y = 625 + (i % 2) * 180, 240 + (i // 2) * 170
        bg, fg = ((WINE, CREAM), (TAN, WINE), (TAN, WINE), (WINE, CREAM))[i]
        s.add(f'<rect x="{x-56}" y="{y-56}" width="112" height="112" rx="30" fill="{bg}"/><g class="bob" style="animation-delay:-{i*.6}s">{s.icon(ic, x-33, y-33, 66, fg)}</g>', s.text(x, y + 88, l, 24, "H", WINE, "middle"))
    # page 2, turns over
    s.add('<g class="lf">', page(P, "gr"), s.rich(715, 150, [("Nice to ", "M", INK), ("meet", "M", WINE), (" you", "M", INK)], 40, "middle", -.8))
    for i, l in enumerate(("I study Finance and", "Information Systems, and I", "like solving real business", "problems with data, AI and", "a bit of creativity.")):
        s.add(s.text(715, 212 + i * 39, l, 24, "R", INK, "middle", fit=350))
    s.add(s.flower("fA", 715, 465, 84, WINE, PAPER, "sw"), "</g>")
    # cover
    s.add('<g class="cf">', f'<path d="{P}" fill="{WINE}"/><g clip-path="url(#cv)">', s.flower("fB", 520, 55, 170, TAN, WINE, "sw"), s.flower("fC", 905, 520, 250, CREAM, WINE, "sw"), "</g>",
          f'<path d="M526 56h378v488H526z" fill="none" stroke="{CREAM}" stroke-opacity=".35" stroke-width="1.5"/>', s.icon("i-book", 693, 176, 44, CREAM),
          s.text(715, 280, "Juwita Jessica", 40, "M", CREAM, "middle", -.8), s.text(715, 326, "Pangestu", 40, "M", CREAM, "middle", -.8), s.text(715, 376, "my diary", 26, "H", TAN, "middle"), "</g>")
    # page 1
    s.add('<g class="cb">', left(), f'<image href="{b64((SRC/"photo.webp").read_bytes(), "image/webp")}" x="165" y="78" width="240" height="256" clip-path="url(#ph)" preserveAspectRatio="xMidYMid slice"/>',
          f'<g transform="rotate(-3 285 392)">{s.text(285, 392, "Welcome to my diary", 29, "H", WINE, "middle")}</g>', s.tulip(285, 535, 105, LEAF, WINE), "</g>")
    # page 3
    s.add('<g class="lb">', left(), s.rich(285, 122, [("What I’m ", "M", INK), ("into", "M", WINE)], 40, "middle", -.8))
    for i, (ic, l) in enumerate((("i-chart", "Finance and strategy"), ("i-book", "Working with data"), ("i-bulb", "AI for real problems"), ("i-sparkle", "Product design"))):
        y = 206 + i * 86
        s.add(f'<circle cx="128" cy="{y}" r="28" fill="{TAN}"/>', s.icon(ic, 111, y - 17, 34, WINE), s.text(174, y + 9, l, 25, "R", INK, fit=300))
    s.add("</g></g>"); s.save("diary.svg")


# ---------- work ----------
def slip(s, x, y, w, h, rot, fill, inner, delay, border=None):
    return (f'<g transform="translate({x} {y}) rotate({rot})"><g class="fl" style="animation-delay:-{delay}s"><rect x="3" y="9" width="{w}" height="{h}" rx="20" fill="{WINEDK}" opacity=".13"/>'
            f'<rect width="{w}" height="{h}" rx="20" fill="{fill}"{f""" stroke="{border}" stroke-width="7" """ if border else ""}/>{inner}</g></g>')

def cateroute():
    s = Svg(1000, 390, "Cateroute. Co-founder. Catering software that keeps the team in sync from the order to cleanup.", (0, 10)); s.style(SWAY + FLOAT + GROW)
    s.add(f'<rect width="770" height="390" rx="36" fill="{CREAM2}"/>', s.icon("i-sparkle", 38, 34, 32, WINE), s.text(82, 57, "CO-FOUNDER · 2026 TO NOW", 17, "R", WINE, ls=2),
          f'<circle cx="716" cy="50" r="24" fill="{PAPER}"/>', s.icon("i-arrow", 703, 37, 26, WINE))
    s.add(slip(s, 48, 124, 390, 166, -5, "#FFFFFF", f'<image href="{b64((SRC/"cateroute.svg").read_bytes(), "image/svg+xml")}" x="32" y="30" width="270" height="47"/>'
               + s.text(34, 114, "Keeps catering teams", 22, "R", MUTED) + s.text(34, 142, "in sync.", 22, "R", MUTED), 0),
          slip(s, 440, 126, 268, 166, 6, WINE, s.text(28, 46, "FOR EVENT CATERERS", 14, "R", TAN, ls=1.6) + s.text(28, 92, "From the order", 29, "M", CREAM, ls=-.4, fit=230) + s.text(28, 129, "to cleanup", 29, "M", CREAM, ls=-.4), 2.4, "#FFFFFF"))
    s.add(s.rich(42, 352, [("Cateroute ", "M", INK), ("catering software, operations, design", "R", MUTED)], 23))
    s.add(f'<rect x="790" width="210" height="185" rx="36" fill="{WINE}"/>', s.flower("fC", 895, 92, 150, CREAM, WINE, "sw"), f'<rect x="790" y="205" width="210" height="185" rx="36" fill="{TAN}"/>', s.tulip(895, 365, 135, LEAF, WINE, "gr"))
    s.save("cateroute.svg")

def whitespace():
    s = Svg(1000, 390, "Whitespace Solutions. Product Manager Intern, 2026. 20 product menus designed and prototyped in 6 weeks.", (0, 10)); s.style(SWAY + FLOAT + "@keyframes tw{0%,100%{transform:scale(.86) rotate(-6deg)}50%{transform:scale(1.08) rotate(6deg)}}.tw{transform-box:fill-box;transform-origin:center;animation:tw 3.2s ease-in-out infinite}")
    s.add(f'<rect width="210" height="185" rx="36" fill="{TAN}"/><g class="tw">{s.icon("i-bow", 55, 42, 100, WINE, 1.3)}</g><rect y="205" width="210" height="185" rx="36" fill="{CREAM2}"/>', s.flower("fA", 105, 297, 130, WINE, CREAM2, "sw"))
    s.defs["w"] = '<clipPath id="w"><rect x="268" y="28" width="46" height="46" rx="12"/></clipPath>'
    s.add(f'<rect x="230" width="770" height="390" rx="36" fill="{WINE}"/><image href="{b64((SRC/"whitespace.webp").read_bytes(), "image/webp")}" x="268" y="28" width="46" height="46" clip-path="url(#w)"/>', s.text(332, 57, "PRODUCT MANAGER INTERN · 2026", 17, "R", TAN, ls=2),
          )
    p, _ = s.pill(30, 26, "AI sales coaching", 17, "R", TAN, WINE)
    s.add(slip(s, 278, 124, 390, 166, -5, "#FFFFFF", p + s.text(30, 105, "20 product menus", 36, "M", INK, ls=-.7, fit=340) + s.text(32, 138, "designed & prototyped in 6 weeks", 18, "R", MUTED), .8),
          slip(s, 674, 130, 262, 156, 6, CREAM2, s.text(28, 46, "COMPETITIVE ANALYSIS", 13, "R", WINE, ls=1.4, fit=220) + s.text(28, 106, "APAC + US", 38, "M", WINE, ls=-.7, fit=220), 3, "#FFFFFF"))
    s.add(s.rich(272, 352, [("Whitespace Solutions ", "M", CREAM), ("product, AI", "R", "#E9CFC6")], 23)); s.save("whitespace.svg")


# ---------- projects ----------
def project(name, icon, label, title, desc, chips, link, wine, bars=False):
    s = Svg(480, 370, f"{' '.join(title)}. {' '.join(desc)}", (7, 7)); s.style(SWAY)
    bg, ink, soft, acc = (WINE, CREAM, "#EBD6CE", TAN) if wine else (CREAM2, INK, MUTED, WINE)
    s.defs["c"] = '<clipPath id="c"><rect width="480" height="370" rx="32"/></clipPath>'
    s.add(f'<g clip-path="url(#c)"><rect width="480" height="370" fill="{bg}"/>')
    if bars:
        s.style("@keyframes ba{0%,100%{transform:scaleY(.45)}50%{transform:none}}.ba{transform-box:fill-box;transform-origin:bottom;animation:ba 3.4s ease-in-out infinite}")
        s.add("".join(f'<rect class="ba" style="animation-delay:-{i*.5}s" x="{318+i*29}" y="{370-h}" width="23" height="{h+8}" rx="7" fill="{TAN if i%2 else WINE}"/>' for i, h in enumerate((50, 72, 98, 122, 88))))
    else: s.add(s.flower("fC" if wine else "fA", 432, 326, 150, TAN if wine else WINE, bg, "sw"))
    s.add(s.icon(icon, 30, 29, 24, acc), s.text(64, 47, label, 14, "R", acc, ls=1.3, fit=390))
    for i, t in enumerate(title): s.add(s.text(30, 100 + i * 38, t, 31, "M", ink, ls=-.6, fit=425))
    y = 100 + len(title) * 38 + 4
    for i, d in enumerate(desc): s.add(s.text(30, y + i * 28, d, 19, "R", soft, fit=425))
    x, y = 30, y + len(desc) * 28 - 2
    for c in chips:
        t, w = s.pill(round(x, 1), y, c, 15, "R", "none", ink, acc, 13); s.add(t); x += w + 8
    if x > 465: raise SystemExit(f"chips too wide: {name}")
    if link:
        s.add(s.text(30, 338, link, 19, "M", ink), s.icon("i-arrow", 34 + width(link, 19, "M"), 322, 19, ink, 2), f'<path d="M30 346h{width(link, 19, "M")+24:.0f}" stroke="{acc}" stroke-width="1.5"/>')
    s.add("</g>"); s.save(f"{name}.svg")


# ---------- tools ----------
def tools():
    s = Svg(1000, 158, "What I work with: SQL, BigQuery, Looker Studio, Excel, Python, Canva, market research, user flows, prototyping, financial analysis.")
    s.style("@keyframes wv{0%,30%,100%{transform:none}15%{transform:translateY(-8px)}}.wv{animation:wv 5s ease-in-out infinite}" + SWAY)
    k = 0
    for r, row in enumerate((["SQL", "BigQuery", "Looker Studio", "*", "Excel", "Python", "Canva"], ["Market research", "User flows", "*", "Prototyping", "Financial analysis"])):
        ws = [52 if t == "*" else width(t, 23, "M") + 52 for t in row]; x = (1000 - sum(ws) - 14 * (len(ws) - 1)) / 2; y = 12 + r * 74
        for t, w in zip(row, ws):
            if t == "*": s.add(s.flower("fB" if r else "fA", round(x + 26), y + 28, 66, TAN if r else WINE2, WINE if r else CREAM, "sw"))
            else:
                fill, ink = ((WINE, CREAM), (TAN, WINE), (CREAM2, WINE))[k % 3]
                p, _ = s.pill(round(x, 1), y, t, 23, "M", fill, ink, WINE if fill == CREAM2 else fill, 26, 56); s.add(f'<g class="wv" style="animation-delay:{k*.16:.2f}s">{p}</g>'); k += 1
            x += w + 14
    s.save("tools.svg")


# ---------- envelope ----------
def envelope():
    s = Svg(1000, 600, "An envelope opens and a letter comes out: you're invited to get in touch. With love, Jessica.")
    E = "ease-in-out"
    s.style(f"@keyframes f1{{0%,7%{{transform:none}}10%,95%{{transform:scaleY(0)}}98%,100%{{transform:none}}}}.f1{{transform-origin:500px 250px;transform:scaleY(0);animation:f1 14s {E} infinite}}"
            f"@keyframes f2{{0%,10%{{transform:scaleY(0)}}13%,92%{{transform:none}}95%,100%{{transform:scaleY(0)}}}}.f2{{transform-origin:500px 250px;animation:f2 14s {E} infinite}}"
            f"@keyframes lt{{0%,13%{{transform:translateY(236px)}}25%,82%{{transform:none}}92%,100%{{transform:translateY(236px)}}}}.lt{{animation:lt 14s cubic-bezier(.45,.05,.25,1) infinite}}"
            "@keyframes sl{0%,6%{transform:none}8%,97%{transform:scale(0)}99%,100%{transform:none}}.sl{transform:scale(0);animation:sl 14s infinite}" + SWAY)
    s.defs["c"] = '<clipPath id="c"><path d="M0 0h1000v572H0z"/></clipPath><clipPath id="r"><rect x="240" y="250" width="520" height="326" rx="16"/></clipPath>'
    s.add(s.flower("fA", 130, 420, 190, WINE, CREAM, "sw"), s.flower("fB", 872, 210, 150, TAN, WINE, "sw"), s.flower("fA", 850, 480, 60, WINE, CREAM, "sw"),
          f'<path class="f2" d="M240 256L500 96L760 256z" fill="{WINE2}"/><rect x="240" y="250" width="520" height="326" rx="16" fill="{WINEDK}"/>',
          f'<g clip-path="url(#c)"><g class="lt"><rect x="276" y="34" width="448" height="400" rx="14" fill="{CREAM}"/><rect x="288" y="46" width="424" height="376" rx="8" fill="none" stroke="{WINE}" stroke-width="1.5"/>',
          s.flower("fA", 290, 48, 52, WINE, CREAM, "sw"), s.icon("i-phone", 480, 66, 40, WINE), s.text(500, 138, "You’re invited to", 24, "H", WINE, "middle"),
          s.rich(500, 195, [("Get in ", "B", INK), ("touch", "B", WINE)], 54, "middle", -1.2), s.text(500, 234, "For an opportunity, a collaboration,", 19, "R", MUTED, "middle"), s.text(500, 261, "or just to say hi.", 19, "R", MUTED, "middle"),
          s.text(500, 315, "with love, Jessica", 24, "H", WINE, "middle"), "</g></g>",
          f'<g clip-path="url(#r)"><path d="M240 250L500 410L760 250V576H240z" fill="{WINE}"/><path d="M240 576L500 404L760 576z" fill="{WINE2}"/></g>',
          f'<path class="f1" d="M240 262q0-12 12-12h496q12 0 12 12L500 420z" fill="#7A0A2B"/>', s.flower("fC", 500, 408, 84, CREAM, WINE, "sl"))
    s.save("envelope.svg")

def button(theme, name, label, icon):
    bg, ink = (CREAM, WINE) if theme == "dark" else (WINE, CREAM)
    w = round(width(label, 21, "M")) + 88; s = Svg(w, 58, label, (4, 5))
    s.style("@keyframes wg{0%,82%,100%{transform:none}86%{transform:rotate(-14deg)}90%{transform:rotate(12deg)}94%{transform:rotate(-6deg)}}.wg{transform-box:fill-box;transform-origin:center;animation:wg 4s infinite}")
    s.add(f'<rect width="{w}" height="58" rx="29" fill="{bg}"/><g class="wg">{s.icon(icon, 25, 16, 26, ink, 1.8)}</g>', s.text(62, 36.5, label, 21, "M", ink)); s.save(f"btn-{name}-{theme}.svg")


if __name__ == "__main__":
    for t in ("light", "dark"):
        header(t); button(t, "site", "My website", "i-book"); button(t, "linkedin", "LinkedIn", "i-in"); button(t, "email", "Email me", "i-mail")
    diary(); cateroute(); whitespace(); tools(); envelope()
    project("transfer", "i-trophy", "1ST PLACE · CLAUDE HACKATHON @ UW", ["AI Transfer", "Evaluation Tool"], ["Turns transcripts into UW transfer reports.", "I shaped the product and the pitch."], ["Product strategy", "AI", "Pitching"], "See the demo", True)
    project("ishowstream", "i-bulb", "GOOGLE CLOUD RUN HACKATHON", ["IShowStream"], ["Five AI agents read Twitch chat live.", "I did the market research and scoped", "the first version."], ["Market research", "MVP scoping"], "Read the write-up", False)
    project("bikes", "i-chart", "DATA CASE STUDY", ["Cyclistic Bike-Share"], ["How members and casual riders differ,", "across more than 5 million trips."], ["SQL", "BigQuery", "Looker Studio"], "See the analysis", False, True)
    project("bnpl", "i-flag", "CASE COMPETITION · UNIFY @ UW", ["BNPL Strategy", "Analysis"], ["A shared-risk way to enter the market,", "with a phased rollout."], ["Market entry", "Risk analysis"], None, True)
    fs = list(OUT.glob("*.svg")); print(f"{len(fs)} files, {sum(f.stat().st_size for f in fs)/1024:.0f} KB")
