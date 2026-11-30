"""Generates an animated SVG header for the GitHub profile README.

Pure SVG + CSS/SMIL (GitHub README does not run JS). Fonts are subset and
embedded, so the header looks identical everywhere.
Edit CONFIG / PALETTE and run:  python3 scripts/generate_header.py
"""
import base64
import os
import io
import math
import random

from fontTools import subset
from fontTools.ttLib import TTFont

# ---------------------------------------------------------------- config ---
CONFIG = {
    "width": 1200,
    "height": 320,
    "greeting": "Hi, I'm",
    "name": "Yuliia Demianchuk",
    "role": "Front-End / Full Stack Developer",
    "phrases": [
        "4 years of commercial experience",
        "Three.js · React Three Fiber · GLSL",
        "React · Redux · TypeScript · Next.js",
        "Node.js · Express · MongoDB · Firebase",
        "WordPress · ACF · custom themes",
        "UI/UX: Figma -> Blender -> browser",
    ],
    "phrase_seconds": 4.5,
    "output": os.path.join(os.path.dirname(__file__), "..", "assets", "header.svg"),
}

# Taken from the avatar / Twitch banner.
PALETTE = {
    "plum_dark": "#2a1428",
    "plum": "#4a2544",
    "berry": "#7e3c75",
    "mauve": "#b878b8",
    "mauve_light": "#e2b3dd",
    "cream": "#fbf1e6",
    "magenta": "#ff3cb4",
    "blue": "#4a6cff",
}

FONTS = {
    "Poppins Bold": "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf",
    "Poppins Medium": "/usr/share/fonts/truetype/google-fonts/Poppins-Medium.ttf",
    "Anonymous Pro": "/usr/share/fonts/truetype/google-fonts/ofl/anonymouspro/AnonymousPro-Bold.ttf",
}

W, H = CONFIG["width"], CONFIG["height"]
P = PALETTE
rnd = random.Random(42)


# ----------------------------------------------------------------- fonts ---
def embed_font(family: str, path: str, text: str) -> str:
    options = subset.Options()
    options.flavor = "woff2"
    font = TTFont(path)
    subsetter = subset.Subsetter(options)
    subsetter.populate(text=text + " ")
    subsetter.subset(font)
    buf = io.BytesIO()
    font.flavor = "woff2"
    font.save(buf)
    data = base64.b64encode(buf.getvalue()).decode()
    return (f"@font-face{{font-family:'{family}';"
            f"src:url(data:font/woff2;base64,{data}) format('woff2');}}")


def fonts_css() -> str:
    mono_text = "> _" + "".join(CONFIG["phrases"])
    return "".join([
        embed_font("Poppins Bold", FONTS["Poppins Bold"], CONFIG["name"]),
        embed_font("Poppins Medium", FONTS["Poppins Medium"],
                   CONFIG["role"] + CONFIG["greeting"]),
        embed_font("Anonymous Pro", FONTS["Anonymous Pro"], mono_text),
    ])


# ---------------------------------------------------------------- helpers ---
def fmt(v: float) -> str:
    return f"{v:.1f}".rstrip("0").rstrip(".")


def smil(attr: str, values, dur: float, extra: str = "") -> str:
    vals = ";".join(fmt(v) if isinstance(v, (int, float)) else v for v in values)
    return (f'<animate attributeName="{attr}" values="{vals}" dur="{dur}s" '
            f'repeatCount="indefinite"{extra}/>')


# ------------------------------------------------------------- background ---
def defs() -> str:
    return f"""
<defs>
  <clipPath id="frame"><rect width="{W}" height="{H}" rx="22"/></clipPath>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="{P['plum_dark']}"/>
    <stop offset=".45" stop-color="{P['plum']}"/>
    <stop offset="1" stop-color="{P['berry']}">
      {smil('stop-color', [P['berry'], P['mauve'], P['berry']], 10)}
    </stop>
  </linearGradient>
  <radialGradient id="glow">
    <stop offset="0" stop-color="{P['magenta']}" stop-opacity=".55"/>
    <stop offset=".5" stop-color="{P['mauve']}" stop-opacity=".18"/>
    <stop offset="1" stop-color="{P['mauve']}" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="floorFade" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#fff" stop-opacity="0"/>
    <stop offset="1" stop-color="#fff" stop-opacity=".9"/>
  </linearGradient>
  <mask id="floorMask"><rect y="{H*0.62}" width="{W}" height="{H*0.38}" fill="url(#floorFade)"/></mask>
  <filter id="neon" x="-30%" y="-30%" width="160%" height="160%">
    <feGaussianBlur stdDeviation="3" result="b"/>
    <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter>
</defs>"""


def background() -> str:
    return f'<rect width="{W}" height="{H}" fill="url(#bg)"/>'


def perspective_floor(frames: int = 24, dur: float = 3.0) -> str:
    """Retro 3D grid floor that scrolls toward the viewer."""
    horizon, cx = H * 0.62, W * 0.5
    depth_lines, focal, cam_h, spacing = 9, 260.0, 1.0, 1.0

    radials = []
    for i in range(-14, 15):
        x_far = cx + i * 18
        x_near = cx + i * 150
        radials.append(f"M{fmt(x_far)} {fmt(horizon)}L{fmt(x_near)} {H}")

    def rows(phase: float) -> str:
        parts = []
        for k in range(depth_lines):
            z = (k + 1 - phase) * spacing + 0.15
            y = horizon + focal * cam_h / (z * 6)
            if y <= H + 2:
                parts.append(f"M0 {fmt(min(y, H + 2))}H{W}")
            else:
                parts.append(f"M0 {H + 2}H{W}")
        return "".join(parts)

    values = [rows(f / frames) for f in range(frames + 1)]
    return f"""
<g mask="url(#floorMask)" stroke="{P['mauve_light']}" stroke-width="1.2" opacity=".55" fill="none">
  <path d="{''.join(radials)}"/>
  <path d="{values[0]}">{smil('d', values, dur)}</path>
</g>"""


# ---------------------------------------------------------- 3D polyhedron ---
def icosahedron():
    t = (1 + 5 ** 0.5) / 2
    verts = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0),
             (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
             (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    norm = math.sqrt(1 + t * t)
    verts = [(x / norm, y / norm, z / norm) for x, y, z in verts]
    edges = [(i, j) for i in range(12) for j in range(i + 1, 12)
             if abs(sum((a - b) ** 2 for a, b in zip(verts[i], verts[j])) - (2 / norm) ** 2) < 1e-6]
    return verts, edges


def project(v, angle, tilt, cx, cy, radius):
    x, y, z = v
    x, z = x * math.cos(angle) + z * math.sin(angle), -x * math.sin(angle) + z * math.cos(angle)
    y, z = y * math.cos(tilt) - z * math.sin(tilt), y * math.sin(tilt) + z * math.cos(tilt)
    persp = 3.2 / (3.2 - z)
    return cx + x * radius * persp, cy + y * radius * persp, z


def polyhedron(cx: float, cy: float, radius: float, frames: int = 60, dur: float = 14.0) -> str:
    verts, edges = icosahedron()
    # One full turn = 2*pi; icosahedron symmetry makes the loop seamless.
    proj = [[project(v, 2 * math.pi * f / frames, 0.42, cx, cy, radius) for v in verts]
            for f in range(frames + 1)]

    depth_op = lambda z: 0.25 + 0.75 * (z + 1) / 2  # back edges dimmer

    lines = []
    for a, b in edges:
        anims = "".join([
            smil("x1", [p[a][0] for p in proj], dur), smil("y1", [p[a][1] for p in proj], dur),
            smil("x2", [p[b][0] for p in proj], dur), smil("y2", [p[b][1] for p in proj], dur),
            smil("stroke-opacity", [round(depth_op((p[a][2] + p[b][2]) / 2), 2) for p in proj], dur),
        ])
        lines.append(f"<line>{anims}</line>")

    dots = []
    for i in range(len(verts)):
        anims = "".join([
            smil("cx", [p[i][0] for p in proj], dur), smil("cy", [p[i][1] for p in proj], dur),
            smil("r", [2.2 + 2.2 * (p[i][2] + 1) / 2 for p in proj], dur),
        ])
        dots.append(f"<circle>{anims}</circle>")

    return f"""
<circle cx="{cx}" cy="{cy}" r="{radius * 2.1}" fill="url(#glow)">
  {smil('r', [radius * 1.9, radius * 2.3, radius * 1.9], 5)}
</circle>
<g filter="url(#neon)">
  <g stroke="{P['cream']}" stroke-width="2" stroke-linecap="round">{''.join(lines)}</g>
  <g fill="{P['magenta']}">{''.join(dots)}</g>
</g>"""


# --------------------------------------------------------- voxel particles ---
def voxels(cx: float, cy: float, count: int = 36) -> str:
    """Pixel cubes bursting out of the shape, like on the avatar's monitor."""
    colors = [P["magenta"], P["blue"], P["cream"], P["mauve_light"], P["magenta"]]
    css, shapes = [], []
    for i in range(count):
        ang = rnd.uniform(0, 2 * math.pi)
        dist = rnd.uniform(120, 260)
        dx, dy = math.cos(ang) * dist, math.sin(ang) * dist * 0.75
        size = rnd.uniform(7, 16)
        dur = rnd.uniform(3.5, 6.5)
        delay = -rnd.uniform(0, dur)
        rot = rnd.choice([-1, 1]) * rnd.randint(180, 540)
        css.append(
            f"@keyframes v{i}{{0%{{transform:translate(0,0) rotate(0) scale(.3);opacity:0}}"
            f"15%{{opacity:1}}100%{{transform:translate({fmt(dx)}px,{fmt(dy)}px) "
            f"rotate({rot}deg) scale(1);opacity:0}}}}"
            f".v{i}{{animation:v{i} {fmt(dur)}s {fmt(delay)}s linear infinite;"
            f"transform-box:fill-box;transform-origin:center}}")
        shapes.append(
            f'<rect class="v{i}" x="{fmt(cx - size / 2)}" y="{fmt(cy - size / 2)}" '
            f'width="{fmt(size)}" height="{fmt(size)}" rx="1.5" fill="{rnd.choice(colors)}"/>')
    return "".join(css), f"<g>{''.join(shapes)}</g>"


# -------------------------------------------------------------------- text ---
def mono_advance() -> float:
    """Glyph advance of the monospace font, in em."""
    font = TTFont(FONTS["Anonymous Pro"])
    return font["hmtx"]["a"][0] / font["head"].unitsPerEm


def name_block(x: float, y: float) -> str:
    """Name with an anaglyph (3D glasses) offset and periodic glitch bursts."""
    name = CONFIG["name"]
    base = f'x="{x}" y="{y}" font-family="Poppins Bold" font-size="66" letter-spacing="-.5"'
    return f"""
<text {base} fill="{P['magenta']}" class="gl-a" style="mix-blend-mode:screen">{name}</text>
<text {base} fill="{P['blue']}" class="gl-b" style="mix-blend-mode:screen">{name}</text>
<text {base} fill="{P['cream']}" class="gl-c">{name}</text>"""


GLITCH_CSS = """
@keyframes glA{0%,86%,100%{transform:translate(-2.5px,0)}88%{transform:translate(-9px,2px)}
 90%{transform:translate(5px,-2px)}92%{transform:translate(-4px,0)}}
@keyframes glB{0%,86%,100%{transform:translate(2.5px,0)}88%{transform:translate(9px,-2px)}
 90%{transform:translate(-6px,2px)}92%{transform:translate(4px,0)}}
@keyframes glC{0%,87%,100%{transform:skewX(0)}89%{transform:skewX(-8deg)}91%{transform:skewX(4deg)}}
.gl-a{animation:glA 5s steps(1) infinite}
.gl-b{animation:glB 5s steps(1) infinite}
.gl-c{animation:glC 5s steps(1) infinite;transform-box:fill-box}
@keyframes blink{50%{opacity:0}}
.cursor{animation:blink 1s steps(1) infinite}
"""


def typing_block(x: float, y: float, font_size: int = 26) -> tuple[str, str]:
    """Cycles phrases with a type / hold / erase effect (monospace -> steps())."""
    char_w = font_size * mono_advance()
    phrases, per = CONFIG["phrases"], CONFIG["phrase_seconds"]
    total = per * len(phrases)
    prompt_w = 2 * char_w
    css, svg = [], []
    cursor_frames = []
    for i, text in enumerate(phrases):
        n = len(text)
        start = i / len(phrases) * 100
        span = 100 / len(phrases)
        t_typed, t_hold, t_end = start + span * 0.45, start + span * 0.85, start + span
        # (percent, visible chars): type in, hold, erase
        timeline = [(start + (t_typed - start) * k / n, k) for k in range(n + 1)]
        timeline += [(t_hold + (t_end - t_hold) * (n - k) / n, k) for k in range(n, -1, -1)]
        css.append(
            f"@keyframes t{i}{{0%{{width:0}}"
            + "".join(f"{fmt(p)}%{{width:{fmt(k * char_w)}px}}" for p, k in timeline)
            + f"100%{{width:0}}}}.t{i}{{animation:t{i} {fmt(total)}s steps(1,end) infinite}}")
        cursor_frames += [f"{fmt(p)}%{{transform:translateX({fmt(k * char_w)}px)}}" for p, k in timeline]
        svg.append(
            f'<clipPath id="c{i}"><rect class="t{i}" x="{fmt(x + prompt_w)}" y="{y - font_size}" '
            f'width="0" height="{font_size * 1.5}"/></clipPath>'
            f'<text x="{fmt(x + prompt_w)}" y="{y}" clip-path="url(#c{i})">{text}</text>')
    css.append(f"@keyframes cur{{0%{{transform:translateX(0)}}{''.join(cursor_frames)}}}"
               f".cur{{animation:cur {fmt(total)}s steps(1,end) infinite}}")
    cursor = (f'<g class="cur"><rect class="cursor" x="{fmt(x + prompt_w + 2)}" y="{y - font_size * 0.8}" '
              f'width="{fmt(char_w * 0.9)}" height="{fmt(font_size * 0.95)}" fill="{P["magenta"]}"/></g>')
    group = (f'<g font-family="Anonymous Pro" font-size="{font_size}" fill="{P["cream"]}">'
             f'<text x="{x}" y="{y}" fill="{P["magenta"]}">&gt;</text>{"".join(svg)}{cursor}</g>')
    return "".join(css), group


# ---------------------------------------------------------------- assemble ---
def build() -> str:
    shape_cx, shape_cy = W * 0.81, H * 0.46
    voxel_css, voxel_svg = voxels(shape_cx, shape_cy)
    typing_css, typing_svg = typing_block(64, 262)
    text_x = 64
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="title">
<title id="title">{CONFIG['name']} — {CONFIG['role']}</title>
<style>{fonts_css()}{GLITCH_CSS}{voxel_css}{typing_css}</style>
{defs()}
<g clip-path="url(#frame)">
  {background()}
  {perspective_floor()}
  {voxel_svg}
  {polyhedron(shape_cx, shape_cy, 92)}
  <text x="{text_x}" y="92" font-family="Poppins Medium" font-size="26" fill="{P['mauve_light']}">{CONFIG['greeting']}</text>
  {name_block(text_x, 160)}
  <text x="{text_x}" y="205" font-family="Poppins Medium" font-size="28" fill="{P['mauve_light']}">{CONFIG['role']}</text>
  {typing_svg}
</g>
</svg>"""


if __name__ == "__main__":
    svg = build()
    with open(CONFIG["output"], "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"{os.path.normpath(CONFIG['output'])}: {len(svg) / 1024:.0f} KB")
