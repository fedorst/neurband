"""pod_lib.py - shared helpers for the rev D pod sensor board libraries.

Writes KiCad symbols as plain boxes with pins on four sides, and footprints with KiCad's
library tools (KicadModTree, pinned in boards/neurband_d_flex/requirements.txt).
Used by gen_pod_acc_lib.py and ../neurband_d_pod_ppg/gen_pod_ppg_lib.py.
"""
G = 2.54


def q(s):
    return '"' + str(s).replace('"', "'") + '"'


def prop(name, value, x, y, hide=False, justify=None):
    j = f'\t\t\t\t(justify {justify})\n' if justify else ''
    return (f'\t\t(property {q(name)} {q(value)}\n\t\t\t(at {x} {y} 0)\n'
            + ('\t\t\t(hide yes)\n' if hide else '')
            + '\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n' + j + '\t\t\t)\n\t\t)\n')


def pin(ptype, x, y, ang, name, num, hide=False):
    h = '\t\t\t\t(hide yes)\n' if hide else ''
    return (f'\t\t\t(pin {ptype} line\n\t\t\t\t(at {round(x, 3)} {round(y, 3)} {ang})\n\t\t\t\t(length 2.54)\n{h}'
            f'\t\t\t\t(name {q(name)}\n\t\t\t\t\t(effects\n\t\t\t\t\t\t(font\n\t\t\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t\t\t)\n\t\t\t\t\t)\n\t\t\t\t)\n'
            f'\t\t\t\t(number {q(num)}\n\t\t\t\t\t(effects\n\t\t\t\t\t\t(font\n\t\t\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t\t\t)\n\t\t\t\t\t)\n\t\t\t\t)\n\t\t\t)\n')


def box_symbol(name, ref, footprint, descr, half_w, half_h, left=(), right=(), top=(), bottom=(),
               datasheet="", fields=None, in_bom=True):
    """Pins are (number, name, type, offset) with offset in grid units along the side (left/right: y up,
    top/bottom: x right). Body half sizes are in grid units. A pin of type no_connect is hidden."""
    W, H = half_w * G, half_h * G
    out = [f'\t(symbol {q(name)}\n\t\t(pin_names\n\t\t\t(offset 0.508)\n\t\t)\n\t\t(exclude_from_sim no)\n'
           f'\t\t(in_bom {"yes" if in_bom else "no"})\n\t\t(on_board yes)\n']
    out.append(prop("Reference", ref, -W, H + 3.81, justify="left"))   # above the body's left half, clear of top pins
    out.append(prop("Value", name, -W, H + 1.27, justify="left"))
    out.append(prop("Footprint", footprint, 0, 0, hide=True))
    out.append(prop("Datasheet", datasheet, 0, 0, hide=True))
    out.append(prop("Description", descr, 0, 0, hide=True))
    for k, v in (fields or {}).items():
        out.append(prop(k, v, 0, 0, hide=True))
    out.append(f'\t\t(symbol {q(name + "_0_1")}\n\t\t\t(rectangle\n\t\t\t\t(start {-W} {H})\n\t\t\t\t(end {W} {-H})\n'
               '\t\t\t\t(stroke\n\t\t\t\t\t(width 0.254)\n\t\t\t\t\t(type default)\n\t\t\t\t)\n'
               '\t\t\t\t(fill\n\t\t\t\t\t(type background)\n\t\t\t\t)\n\t\t\t)\n\t\t)\n')
    out.append(f'\t\t(symbol {q(name + "_1_1")}\n')
    for num, pname, ptype, off in left:
        out.append(pin(ptype, -W - G, off * G, 0, pname, num, ptype == "no_connect"))
    for num, pname, ptype, off in right:
        out.append(pin(ptype, W + G, off * G, 180, pname, num, ptype == "no_connect"))
    for num, pname, ptype, off in top:
        out.append(pin(ptype, off * G, H + G, 270, pname, num, ptype == "no_connect"))
    for num, pname, ptype, off in bottom:
        out.append(pin(ptype, off * G, -H - G, 90, pname, num, ptype == "no_connect"))
    out.append('\t\t)\n\t\t(embedded_fonts no)\n\t)\n')
    return "".join(out)


def write_symbol_lib(path, symbols, generator):
    text = ('(kicad_symbol_lib\n\t(version 20251024)\n\t(generator ' + q(generator) + ')\n\t(generator_version "1.0")\n'
            + "".join(symbols) + ')\n')
    path.write_text(text)


def land_row(Footprint, FootprintType, Pad, Property, Line, name, descr, nets, pitch, pad_size, layer_side, outline=None):
    """A row of solder pads along x, centred on the origin, pad 1 at the most negative x.
    layer_side 'B' puts the pads on B.Cu (the face that meets the flex)."""
    n = len(nets)
    fp = Footprint(name, FootprintType.SMD)
    fp.setDescription(descr)
    fp.setTags("pod sensor board flex land")
    fp.excludeFromBOM = True                 # bare pads, nothing to place
    lay = ["B.Cu", "B.Mask", "B.Paste"] if layer_side == "B" else ["F.Cu", "F.Mask", "F.Paste"]
    crt = "B.CrtYd" if layer_side == "B" else "F.CrtYd"
    fab = "F.Fab"                            # text reads from above; the pad 1 mark goes on the pads' own fab layer
    mark = "B.Fab" if layer_side == "B" else "F.Fab"
    fp.append(Property(name=Property.REFERENCE, text="REF**", at=[0, -1.3], layer=fab))
    fp.append(Property(name=Property.VALUE, text=name, at=[0, 1.3], layer=fab))
    for i in range(n):
        fp.append(Pad(number=i + 1, type=Pad.TYPE_SMT, shape=Pad.SHAPE_RECT, at=[(i - (n - 1) / 2) * pitch, 0],
                      size=list(pad_size), layers=lay, solder_mask_margin=0.03))
    hx = (n - 1) / 2 * pitch + pad_size[0] / 2 + 0.15
    hy = pad_size[1] / 2 + 0.15
    for a, b in (((-hx, -hy), (hx, -hy)), ((hx, -hy), (hx, hy)), ((hx, hy), (-hx, hy)), ((-hx, hy), (-hx, -hy))):
        fp.append(Line(start=a, end=b, layer=crt, width=0.05))
    # pad 1 marker on the fab layer
    x1 = -(n - 1) / 2 * pitch
    fp.append(Line(start=(x1 - 0.25, -hy + 0.05), end=(x1 + 0.25, -hy + 0.05), layer=mark, width=0.1))
    return fp
