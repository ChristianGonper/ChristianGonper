"""Generate bilingual profile cards locally with the Python standard library."""

from math import sin, cos, pi
from random import Random
from pathlib import Path
from html import escape

copy = [
    (
        "ilargi",
        "ILARGI",
        "Lunar Landing Site Navigator",
        "Análisis de misión lunar",
        "Where and when should we land on the Moon?|Compare up to ten sites to find periods with|sunlight and a direct view of Earth.",
        "¿Dónde y cuándo alunizar? Compara hasta diez|lugares para encontrar periodos con luz solar|y visión directa de la Tierra.",
        "NASA Space Apps 2026  ·  Global Nominee",
    ),
    (
        "quadcopter",
        "Quadcopter 6DOF",
        "Flight control",
        "Control de vuelo",
        "Compare how PD, MLP, GRU and LSTM controllers|track a flight path in 33 simulated scenarios.",
        "¿Qué controlador sigue mejor la trayectoria?|Compara PD, MLP, GRU y LSTM en 33 escenarios|de vuelo simulados.",
        "TFG  ·  Python  /  PyTorch",
    ),
    (
        "skybrief",
        "SkyBrief",
        "Aviation weather",
        "Meteorología aeronáutica",
        "Check airport conditions and explore how wind|and temperature change along a flight route.",
        "Consulta las condiciones en los aeropuertos y|explora cómo varían el viento y la temperatura|a lo largo de la ruta.",
        "METAR · TAF   /   ERA5   /   WGS84",
    ),
]


def card(i, mode, es, mobile=False):
    name, title, en, sp, desc, descripcion, stack = copy[i]
    dark = mode == "dark"
    bg, fg, mut, edge = (
        ("#101923", "#f1f6fd", "#becbd9", "#283544")
        if dark
        else ("#f9fbfe", "#142338", "#394f65", "#d5dfeb")
    )
    a = (
        ["#ffbd74", "#52e1d4", "#90baff"] if dark else ["#9e5004", "#00776e", "#215eb2"]
    )[i]
    rng = Random(7)
    s = []
    add = s.append

    def path(d, c=a, w=1, o=1, f="none", extra=""):
        add(
            f'<path d="{d}" stroke="{c}" stroke-width="{w}" opacity="{o}" fill="{f}" {extra}/>'
        )

    def dot(x, y, r, c=a, o=1):
        add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{c}" opacity="{o}"/>')

    def ring(x, y, r, h, c=a, o=1, w=1):
        add(
            f'<ellipse cx="{x}" cy="{y}" rx="{r}" ry="{h}" fill="none" stroke="{c}" stroke-width="{w}" opacity="{o}"/>'
        )

    def label(x, y, t, size, c=fg, b=400, mono=False):
        font = "monospace" if mono else "Arial, sans-serif"
        add(
            f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" font-weight="{b}" fill="{c}">{escape(t)}</text>'
        )

    add(
        f'<rect x=".5" y=".5" width="759" height="191" rx="14" fill="{bg}" stroke="{edge}"/>'
    )

    label(26, 31, f"0{i + 1}   /   " + (sp if es else en).upper(), 13, a, 600, True)
    label(25, 69, "Cuadricóptero 6DOF" if es and i == 1 else title, 31, fg, 700)
    for j, t in enumerate((descripcion if es else desc).split("|")):
        label(26, 99 + j * 21, t, 17, mut)
    label(
        26, 169, stack if es else stack.replace("TFG", "BSc thesis"), 13, a, 400, True
    )
    add("""<style>
@media (prefers-reduced-motion:no-preference){
.signal{animation:flow 2s linear infinite}
.solar{animation:sunrise 14s ease-in-out infinite alternate}
.shadow{transform-origin:-12px 33px;animation:shorten 14s ease-in-out infinite alternate}
.ray{transform-origin:-90px -36px;animation:tilt 14s ease-in-out infinite alternate}
.fly{animation:move 9s ease-in-out infinite}
.spin{animation:spin 1.7s linear infinite}
}
@keyframes flow{to{stroke-dashoffset:-18}}
@keyframes sunrise{from{transform:translate(-35px,35px)}to{transform:translate(35px,-19px)}}
@keyframes shorten{from{transform:scaleX(1.88)}to{transform:scaleX(.35)}}
@keyframes tilt{from{transform:scale(1.45,.48)}to{transform:scale(.55,1.27)}}
@keyframes move{0%,100%{transform:translateX(-29px)}50%{transform:translateX(31px)}}
@keyframes spin{to{transform:rotate(360deg)}}
</style>""")
    add(
        f'<defs><clipPath id="scene"><rect x="{0 if mobile else 380}" y="0" width="760" height="375"/></clipPath><clipPath id="window"><rect x=".8" y=".8" width="758.4" height="190.4" rx="13"/></clipPath><linearGradient id="fade"><stop offset=".42" stop-color="{bg}"/><stop offset="1" stop-color="{bg}" stop-opacity="0"/></linearGradient></defs><g clip-path="url(#window)"><g clip-path="url(#scene)">'
    )
    add(
        '<g transform="translate(600 96)" stroke-linejoin="round" stroke-linecap="round">'
    )
    if i == 0:
        add('<rect x="-220" y="-96" width="440" height="192" fill="#0b1323"/>')
        add("""<defs>
        <radialGradient id="glow"><stop stop-color="#fff7bc"/><stop offset=".15" stop-color="#ffbc62" stop-opacity=".8"/><stop offset=".45" stop-color="#ff993d" stop-opacity=".22"/><stop offset="1" stop-color="#ef6622" stop-opacity="0"/></radialGradient>
        <radialGradient id="blue" cx=".25" cy=".35" r=".8"><stop stop-color="#b8edff"/><stop offset=".48" stop-color="#498ddb"/><stop offset="1" stop-color="#0c1b3e"/></radialGradient>
        <linearGradient id="soil" x2=".2" y2="1"><stop stop-color="#ada598"/><stop offset="1" stop-color="#343744"/></linearGradient>
        </defs>""")
        for _ in range(135):
            dot(
                rng.randrange(-183, 160),
                rng.randrange(-96, 25),
                rng.choice([0.39, 0.55, 0.85]),
                "#eef7ff",
                rng.random() * 0.65 + 0.2,
            )
        dot(84, -48, 24, "url(#blue)")
        path(
            "M64 -60l8 -6 7 4 -3 4 6 2 3 5 -6 3 -2 11 -6 -10 -5 -1 -5 -5Z M82 -69l9 3 7 6 -7 4 -7 -5Z M95 -38l2 -5 6 -4 -2 10Z",
            "none",
            0,
            0.83,
            "#9cd4be",
        )
        path(
            "M61 -52q9 -4 13 -1t20 -4 M67 -35Q77 -40 89 -38T103 -43", "#fff", 1.8, 0.62
        )
        path("M80 -71Q112 -44 72 -27A24 24 0 1 0 80 -71", "none", 0, 0.7, "#0a1631")
        ring(84, -48, 24, 24, "#b4e6ff", 0.77, 0.8)
        path(
            "M-153 19Q-99 -79 -14 -73",
            "#efc480",
            0.9,
            0.45,
            extra='stroke-dasharray="2 5"',
        )
        add('<g class="solar">')
        dot(-90, -46, 95, "url(#glow)")
        dot(-90, -46, 10, "#fff8db")
        path("M-90 -36L-12 31", "#ffdc98", 1.2, 0.72, extra='class="ray"')
        add("</g>")
        for j in range(3):
            pts = [
                (
                    x,
                    round(
                        6
                        + j * 17
                        + (11 - j * 2) * cos(x / 25 + j)
                        + 7 * sin(x / 13)
                        + rng.uniform(-4, 4)
                    ),
                )
                for x in range(-220, 221, 5)
            ]
            d = "M" + " L".join(f"{x} {y}" for x, y in pts)
            path(
                d + "V100H-220Z", "none", 0, 1, ["#454859", "#616170", "url(#soil)"][j]
            )
            for (x, y), (u, v) in zip(pts, pts[1:]):
                path(
                    f"M{x} {y}L{u} {v}l{-rng.randint(1, 26)} {rng.randint(7, 24)}Z",
                    "none",
                    0,
                    rng.uniform(0.1, 0.44),
                    "#ffdfaf" if y > v else "#10152c",
                )
            path(d, "#ffe8c6", 0.7, 0.45)
        path(
            "M-220 61L-118 52 -86 59 -12 33 27 49 83 54 128 41 220 49V101H-220Z",
            "none",
            0,
            1,
            "url(#soil)",
        )
        path("M-12 33L-83 58 -14 43 4 51 66 63Z", "none", 0, 0.74, "#383743")
        for _ in range(185):
            x, y = rng.randint(-172, 165), rng.randint(61, 96)
            path(
                f"M{x} {y}h{rng.randint(1, 6)}",
                rng.choice(["#ffe4c9", "#141829"]),
                0.75,
                rng.uniform(0.1, 0.5),
            )
        for x, y, r in [
            (-95, 74, 30),
            (72, 65, 16),
            (122, 54, 9),
            (-42, 86, 9),
            (27, 87, 26),
            (131, 82, 14),
        ]:
            add(f'<ellipse cx="{x}" cy="{y}" rx="{r}" ry="{r * 0.24}" fill="#252736"/>')
            path(f"M{x - r} {y}a{r} {r * 0.24} 0 0 0 {r * 2} 0", "#e7d3b7", 1.2)
        path(
            "M-12 33L59 49 72 46 80 50 64 51Z",
            "none",
            0,
            0.68,
            "#181a26",
            'class="shadow"',
        )
        path(
            "M-12 33L63 -32",
            "#95ddff",
            1.5,
            1,
            extra='stroke-dasharray="4 4" class="signal"',
        )
        ring(-12, 33, 17, 5, "#ffd491", 1, 1.3)
        ring(-12, 33, 24, 8, "#ffd491", 0.6, 0.7)
        path("M-12 33V3", "#fff", 1.7)
        path("M-11 3Q-4 -1 7 4V15Q-4 10 -11 14Z", "none", 0, 1, "#ffc475")
    elif i == 1:
        for k in range(-6, 7):
            path(f"M{-132} {k * 9 - 28}l264 56M-132 {k * 9 + 28}l264 -56", a, 0.6, 0.11)
        for x in range(-130, 131, 20):
            for y in range(-70, 71, 20):
                dot(x, y, 0.8, mut, 0.3)
        path(
            "M-140 65 C-60 -16 -43 111 52 53 S111 55 138 17",
            a,
            1.6,
            1,
            extra='stroke-dasharray="4 5" class="signal"',
        )
        for x, y in [(-140, 65), (138, 17)]:
            dot(x, y, 4)
        add('<g transform="translate(0 -11) rotate(-9)">')
        for x, y in [(-80, -17), (48, -42), (-48, 42), (80, 17)]:
            path(f"M0 5L{x} {y + 5}", edge, 10)
            path(f"M0 0L{x} {y}", mut, 7)
            path(f"M0 0L{x} {y}", bg, 3)
            add(
                f'<rect x="{x - 7}" y="{y - 10}" width="14" height="17" rx="4" fill="{fg}"/>'
            )
            ring(x, y - 11, 43, 14, a, 0.45)
            ring(x, y - 11, 38, 12, a, 0.24)
            path(
                f"M{x - 43} {y - 11}a43 14 0 0 1 36 -14M{x + 43} {y - 11}a43 14 0 0 1 -36 14",
                a,
                2,
            )
            add(
                f'<g transform="translate({x} {y - 11}) scale(1 .32) rotate({42 if x * y > 0 else -42})"><ellipse class="spin" rx="36" ry="6" fill="{a}" opacity=".9"/></g>'
            )
            dot(x, y - 11, 4, fg)
        path("M-27 -5L-25 8L-4 19L26 8L27 -5Z", mut, 1, 1, bg)
        path("M-27 -5L-5 -17L27 -5L-3 7Z", fg, 1, 1, edge)
        path("M-13 -5L-5 -10L12 -4L-3 1Z", a, 1, 1, a)
        dot(7, 9, 2)
        dot(15, 6, 2)
        add("</g>")
    else:
        for y in range(-60, 70, 20):
            path(f"M-139 {y}h277", mut, 0.7, 0.25, extra='stroke-dasharray="2 5"')
        for x in range(-120, 130, 40):
            path(f"M{x} -70v139", a, 0.6, 0.2, extra='stroke-dasharray="2 5"')
        for j in range(10):
            path(
                f"M-139 {-26 + j * 5} C-77 {-105 + j * 6} -16 {35 + j * 4} 43 {-26 + j * 6} S91 {-76 + j * 8} 138 {-49 + j * 6}",
                a,
                1,
                0.24 + 0.03 * j,
            )
        for j in range(3):
            pts = [
                (
                    x,
                    round(
                        61
                        + j * 7
                        - (38 - j * 12)
                        * sin((x + 130) / 270 * pi) ** 2
                        * (0.8 + 0.33 * cos(x / 11 + j) + rng.random() * 0.4)
                    ),
                )
                for x in range(-138, 139, 6)
            ]
            d = "M" + " L".join(f"{x} {y}" for x, y in pts)
            path(d + "V77H-138Z", "none", 0, 0.22, a)
            path(d, a, 1, 0.65)
        path("M-127 57L-63 -41H73L127 57", fg, 2)
        for x in [-127, 127]:
            dot(x, 57, 5, fg)
            dot(x, 57, 3, bg)
        add('<g class="fly">')
        path(
            "M-14 -42L-20 -50H-16L-8 -44L3 -44L-7 -64H-1L14 -44H26Q40 -41 26 -38H14L-1 -18H-7L3 -38H-8L-16 -32H-20Z",
            bg,
            1.5,
            1,
            a,
        )
        add("</g>")
    if i == 0:
        add('<rect x="-220" y="-97" width="108" height="194" fill="url(#fade)"/>')
    add("</g></g></g>")
    result = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="760" height="192" viewBox="0 0 760 192"><title>{title}</title>'
        + "".join(part for part in s if not part.startswith("<text "))
        + "".join(part for part in s if part.startswith("<text "))
        + "</svg>"
    )

    if mobile:
        result = (
            result.replace(
                '760" height="192" viewBox="0 0 760 192',
                '430" height="375" viewBox="0 0 430 375',
            )
            .replace('width="759" height="191"', 'width="429" height="374"')
            .replace('width="758.4" height="190.4"', 'width="428.4" height="373.4"')
            .replace("translate(600 96)", "translate(215 278)")
            .replace('x="26"', 'x="16"')
            .replace('x="25"', 'x="16"')
            .replace('fill="url(#fade)"', 'fill="none"')
        )
    return result


def generate():
    folder = Path(__file__).resolve().parents[1] / "assets"
    folder.mkdir(exist_ok=True)
    for i, item in enumerate(copy):
        for mode in ("dark", "light"):
            for es in (False, True):
                for mobile in (False, True):
                    suffix = ("-es" if es else "") + ("-mobile" if mobile else "")
                    target = folder / f"project-{item[0]}{suffix}-{mode}.svg"
                    target.write_text(
                        card(i, mode, es, mobile) + "\n", encoding="utf-8"
                    )


if __name__ == "__main__":
    generate()
