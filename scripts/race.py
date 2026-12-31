#!/usr/bin/env python3
"""Dessine le triathlon des visiteurs (SVG) : 52 km, un clic par kilomètre.

Le relief du parcours vient des contributions par semaine. Polices système, thèmes clair
et sombre, animations CSS coupées si le visiteur a désactivé les animations.
Aucune dépendance : bibliothèque standard uniquement.
"""
import math

W, H, TOTAL, SWIM, BIKE = 846, 300, 52, 2, 42          # nage : 0-2, vélo : 2-42, course : 42-52
X0, X1, SEA, SEA_W = 4, 812, 240, 120     # la nage est élargie pour rester lisible
THEMES = {
    "light": dict(fg="#1f2328", mu="#59636e", land="#eaeef2", done="#ffd8bf", line="#afb8c1", hot="#d9480f", sea="#b6e3f4", bg="#ffffff"),
    "dark": dict(fg="#f0f6fc", mu="#9198a1", land="#212830", done="#5a2d16", line="#4d5661", hot="#ff8b4d", sea="#164b66", bg="#0d1117"),
}


def course(weeks):
    wk = list(weeks)[-(TOTAL + 1):]
    wk = [0] * (TOTAL + 1 - len(wk)) + wk
    top = max(wk) or 1
    # léger lissage : des collines praticables plutôt que des pics
    sm = [(wk[max(0, i - 1)] + 2 * wk[i] + wk[min(TOTAL, i + 1)]) / 4 for i in range(TOTAL + 1)]
    pts = []
    for i in range(TOTAL + 1):
        y = SEA if i <= SWIM else SEA - 10 - 104 * math.sqrt(sm[i] / top) * min(1, (i - SWIM) / 2)
        x = X0 + SEA_W * i / SWIM if i <= SWIM else X0 + SEA_W + (X1 - X0 - SEA_W) * (i - SWIM) / (TOTAL - SWIM)
        pts.append((x, y))
    return pts


def at(pts, km):
    """Position sur la courbe (même interpolation cubique que le tracé) et pente en degrés."""
    i = min(int(km), TOTAL - 1)
    u, (xa, ya), (xb, yb) = km - i, pts[i], pts[i + 1]
    s = u * u * (3 - 2 * u)
    return xa + (xb - xa) * u, ya + (yb - ya) * s, math.degrees(math.atan2((yb - ya) * 6 * u * (1 - u), xb - xa))


def path(pts, a, b):
    d = "M" + " ".join(f"{x:.1f} {y:.1f}" if not k else f"L{x:.1f} {y:.1f}" for k, (x, y, _) in enumerate(at(pts, a + (b - a) * j / max(1, (b - a) * 5)) for j in range(int((b - a) * 5) + 1)))
    return d


def leg(km):
    return "swim" if km < SWIM else "bike" if km < BIKE else "run" if km < TOTAL else "done"


def athlete(kind, c):
    st = f'fill="none" stroke="{c["fg"]}" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"'
    if kind == "swim":
        return (f'<g {st}><path d="M-22 -3L-4 -6"/><g class="arm"><path d="M-4 -6L10 -20L20 -8"/></g></g><circle cx="4" cy="-8" r="5.5" fill="{c["hot"]}"/>')
    if kind == "bike":
        wheel = "".join(f'<path d="M0 0L{8.5 * math.cos(a):.1f} {8.5 * math.sin(a):.1f}"/>' for a in (0, 2.09, 4.19))
        w = lambda x: f'<g transform="translate({x} -10)"><g class="wh"><circle r="9" stroke-width="2.6"/><g stroke-width="1.3">{wheel}</g></g></g>'
        return (f'<g {st}>{w(-15)}{w(15)}<path stroke="{c["hot"]}" d="M-15 -10L-6 -24H9L15 -10M-6 -24L0 -10L9 -24L8 -28H13M-15 -10H0"/>'
                f'<path d="M-7 -28L3 -42L12 -29M-7 -28L3 -21L0 -11"/></g><circle cx="9" cy="-47" r="5.5" fill="{c["hot"]}"/>')
    if kind == "run":
        return (f'<g {st}><path d="M0 -20L4 -37"/><path class="l1" d="M0 -20L9 -13L5 -1"/><path class="l2" d="M0 -20L-4 -10L-14 -9"/>'
                f'<path d="M4 -36L-6 -30L-9 -22M4 -36L12 -28L19 -33"/></g><circle cx="7" cy="-44" r="5.5" fill="{c["hot"]}"/>')
    return (f'<g {st}><path d="M0 -20L0 -37M0 -20L-7 -1M0 -20L7 -1M0 -35L-11 -48M0 -35L11 -48"/></g><circle cx="0" cy="-44" r="5.5" fill="{c["hot"]}"/>')


def render(km, theme, weeks):
    c, pts = THEMES[theme], course(weeks)
    font = '-apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif'
    prev, kind = max(0, km - 1), leg(km)
    x, y, a = at(pts, min(max(km, .35), TOTAL - .001))      # au départ, le nageur est déjà dans l'eau
    a = 0 if kind in ("swim", "run", "done") else max(-32, min(32, a))
    steps = []
    for j in range(11):                                     # rejoue le dernier kilomètre gagné
        px, py, pa = at(pts, min(max(prev + (km - prev) * j / 10, .35), TOTAL - .001))
        pa = 0 if kind != "bike" else max(-32, min(32, pa))
        steps.append(f"{j * 10}%{{transform:translate({px:.1f}px,{py:.1f}px) rotate({pa:.0f}deg)}}")
    head = {"swim": "First, the swim", "bike": "Now on the bike", "run": "Last leg, the run", "done": "Finished"}[kind]
    sub = ("52 kilometres, one visitor at a time. A new race starts with the next click." if km >= TOTAL else
           "Every visitor can move the athlete by one kilometre. The hills are my commits, week by week.")
    zones = ""
    for s, e, n in ((0, SWIM, "Swim"), (SWIM, BIKE, "Bike, 40 km"), (BIKE, TOTAL, "Run, 10 km")):
        xa, xb = at(pts, s)[0], at(pts, min(e, TOTAL - .001))[0]
        on = s <= km < e or (km >= TOTAL and e == TOTAL)
        anchor, tx = ("start", xa) if n == "Swim" else ("middle", (xa + xb) / 2)
        zones += (f'<path d="M{xa + 2:.1f} 262H{xb - 2:.1f}" stroke="{c["hot"] if on else c["line"]}" stroke-width="3" stroke-linecap="round"/>'
                  f'<text x="{tx:.1f}" y="285" font-size="14" text-anchor="{anchor}" fill="{c["fg"] if on else c["mu"]}"{" font-weight=" + chr(34) + "600" + chr(34) if on else ""}>{n}</text>')
    sx = at(pts, SWIM)[0]
    sea = f'<path d="M{X0} {SEA}q7.5 -6 15 0{"t15 0" * 7}V252H{X0}z" fill="{c["sea"]}"/>'
    fx, fy = pts[-1]
    flag = "".join(f'<rect x="{fx + 1.5 + i * 6}" y="{fy - 50 + j * 6}" width="6" height="6" fill="{c["fg"] if (i + j) % 2 == 0 else c["bg"]}"/>' for i in range(4) for j in range(3))
    anim = (
        ".a{animation:mv 1.8s cubic-bezier(.4,0,.3,1) .5s both}@keyframes mv{" + "".join(steps) + "}"
        ".wh{animation:wh 1.4s linear infinite}@keyframes wh{to{transform:rotate(360deg)}}"
        ".arm{transform-origin:-4px -6px;animation:arm 1.6s linear infinite}@keyframes arm{to{transform:rotate(360deg)}}"
        ".l1,.l2{transform-origin:0 -20px;animation:l .45s ease-in-out infinite alternate}.l2{animation-name:m}"
        "@keyframes l{to{transform:rotate(48deg)}}@keyframes m{to{transform:rotate(-52deg)}}")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Community triathlon: kilometre {km} of {TOTAL}. {head}.">'
            f"<style>text{{font-family:{font}}}.a{{transform:translate({x:.1f}px,{y:.1f}px) rotate({a:.0f}deg)}}{anim}"
            "@media(prefers-reduced-motion:reduce){*{animation:none!important}}</style>"
            f'<text x="{X0 - 4}" y="38" font-size="26" font-weight="600" fill="{c["fg"]}">{head}</text>'
            f'<text x="{X0 - 4}" y="64" font-size="15.5" fill="{c["mu"]}">{sub}</text>'
            f'<text x="{W}" y="38" font-size="26" font-weight="600" fill="{c["hot"]}" text-anchor="end">{km} of {TOTAL} km</text>'
            f'<path d="{path(pts, SWIM, TOTAL)}L{X1} 252L{sx:.1f} 252z" fill="{c["land"]}"/>'
            + (f'<path d="{path(pts, SWIM, km)}L{x:.1f} 252L{sx:.1f} 252z" fill="{c["done"]}"/>' if km > SWIM else "")
            + sea + f'<path d="{path(pts, SWIM, TOTAL)}" fill="none" stroke="{c["line"]}" stroke-width="3" stroke-linejoin="round"/>'
            + (f'<path d="{path(pts, SWIM, km)}" fill="none" stroke="{c["hot"]}" stroke-width="3.5" stroke-linejoin="round"/>' if km > SWIM else "")
            + f'<path d="M{fx} {fy}V{fy - 50}" stroke="{c["fg"]}" stroke-width="3"/>{flag}{zones}<g class="a"><g transform="scale(1.2)">{athlete(kind, c)}</g></g></svg>')


def button(km):
    verb = {"swim": "Swim", "bike": "Ride", "run": "Run"}.get(leg(km))
    label = f"{verb} the next kilometre" if verb else "Start a new race"
    w = 28 + int(len(label) * 7.7)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="40" viewBox="0 0 {w} 40" role="img" aria-label="{label}"><rect width="{w}" height="40" rx="6" fill="#1f883d"/>'
            f'<text x="{w / 2}" y="25.5" font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Noto Sans,Helvetica,Arial,sans-serif" font-size="15" font-weight="600" fill="#fff" text-anchor="middle">{label}</text></svg>')

