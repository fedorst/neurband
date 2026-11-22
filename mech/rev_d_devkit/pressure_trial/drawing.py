"""Draw the longitudinal centre section using FreeCAD section vertices."""

from pathlib import Path

OUT = Path(__file__).resolve().parents[3] / "docs/rev_d/pressure_trial"


def section(profiles):
    out = OUT
    colours = ["#d8be8d", "#61bdbf", "#3c4947", "#9ea7ad", "#458066"]

    def x(y):
        return 190 + 35 * (y + 5)

    def y(z):
        return 243 - 35 * z

    polygons = ""
    for (_, loops), colour in zip(profiles, colours):
        for loop in loops:
            pts = " ".join(f"{x(a):g},{y(b):g}" for a, b in loop)
            polygons += f'<polygon points="{pts}" fill="{colour}" stroke="#293e38" stroke-width="1"/>\n'
    labels = ""
    for a, z, ty, label in [
        (-1.8, 4.4, 55, "Shuttle PCB"),
        (-2.45, 3.25, 91, "Compressed gasket"),
        (-4.7, 3.0, 122, "BMP581 package"),
        (-5.3, 1.75, 153, "Sealed air cavity"),
        (-2.5, 1.45, 192, "Rigid shoe"),
        (-5.05, 0.12, 239, "Silicone diaphragm"),
    ]:
        labels += f'<polyline points="{x(a):g},{y(z):g} 383,{ty} 405,{ty}" fill="none" stroke="#374b43"/><circle cx="{x(a):g}" cy="{y(z):g}" r="2.8" fill="#263b32"/><text x="414" y="{ty + 5}">{label}</text>\n'
    (
        out / "section.svg"
    ).write_text(f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 610 295" role="img" aria-labelledby="title desc">
    <title id="title">Section through the circular diaphragm and sealed air cavity</title><desc id="desc">A FreeCAD section along the arm. At the bottom the membrane spans a two millimetre opening. Air reaches the sensor above. A ring seals the chamber to the circuit board.</desc>
    <style>text{{font:16px Arial,sans-serif;fill:#203c32}}.minor{{font-size:13px}}</style><rect width="610" height="295" fill="#faf8ef"/><defs><clipPath id="zoom"><rect x="28" y="27" width="321" height="220"/></clipPath></defs><g clip-path="url(#zoom)">{polygons}</g>{labels}
    <path d="M40 266 h70 m-70 -4 v8 m70 -8 v8" stroke="#374b43" fill="none"/><text x="48" y="287" class="minor">2 mm</text><text x="191" y="270" text-anchor="middle" class="minor">Skin side</text></svg>""")


def face(shape):
    """Draw true cross sections of the shoe from the skin side; Y runs left to right."""
    from FreeCAD import Vector

    def projection(height, fill, stroke):
        paths = []
        for wire in shape.slice(Vector(0, 0, 1), height):
            points = wire.discretize(Deflection=0.008)
            if not points:
                continue
            path = " ".join(
                f"{320 + p.y * 15.5:.2f},{116 - p.x * 15.5:.2f}" for p in points
            )
            paths.append(
                f'<polygon points="{path}" fill="{fill}" stroke="{stroke}" stroke-width="1.4"/>'
            )
        return "".join(paths)

    outline = projection(0.8, "#d8be8d", "#544d3c")
    pads = projection(0.1, "#ebd9b6", "#594f3b")
    # At Z=0.1 the removable diaphragm also intersects this plane.
    import pressure_shoe as s

    membrane_x = 320 + s.SENSOR_Y * 15.5
    disc = f'<circle cx="{membrane_x}" cy="116" r="{s.LAND_R * 15.5}" fill="#8ac9c7" stroke="#316767"/><circle cx="{membrane_x}" cy="116" r="{s.APERTURE_R * 15.5}" fill="none" stroke="#316767" stroke-dasharray="3 2"/>'
    (
        OUT / "face.svg"
    ).write_text(f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 220" role="img" aria-labelledby="t">
<title id="t">Skin side of the 32 by 7 millimetre shoe, with diaphragm between first and middle dummy contacts</title>
<style>text{{font:15px Arial,sans-serif;fill:#213d31}}.m{{font-size:13px}}</style><rect width="640" height="220" fill="#faf8ef"/>
<path d="M72 46H568 M72 40v20 M568 40v20 M55 61.75v108.5 M49 61.75h13 M49 170.25h13" stroke="#566d5e" fill="none"/>
<text x="320" y="37" text-anchor="middle">32 mm</text><text x="18" y="118">7 mm</text>{outline}{pads}{disc}
<g text-anchor="middle"><text x="165" y="121">−10</text><text x="320" y="121">0</text><text x="475" y="121">+10</text></g>
<path d="M243 145v39h33" stroke="#416759" fill="none"/><text x="281" y="189">Diaphragm at −5 mm</text>
<text x="72" y="208" class="m">Hand end</text><text x="568" y="208" text-anchor="end" class="m">Elbow end</text></svg>""")
