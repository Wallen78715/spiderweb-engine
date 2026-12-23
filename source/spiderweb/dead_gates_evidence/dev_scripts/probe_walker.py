#!/usr/bin/env python3
"""Development prototype of the image-placement walker (pypdf only). Prints every placed image's box per page for the given PDFs."""
import sys
from pypdf import PdfReader
from pypdf.generic import ContentStream


def _obj(o):
    return o.get_object() if hasattr(o, "get_object") else o


def image_boxes(reader, pg):
    found = []

    def mul(m, n):
        a, b, c, d, e, f = m; A, B, C, D, E, F = n
        return (a * A + b * C, a * B + b * D, c * A + d * C, c * B + d * D, e * A + f * C + E, e * B + f * D + F)

    def unit_box(m):
        xs = (m[4], m[4] + m[0], m[4] + m[2], m[4] + m[0] + m[2]); ys = (m[5], m[5] + m[1], m[5] + m[3], m[5] + m[1] + m[3])
        return (min(xs), min(ys), max(xs), max(ys))

    def walk(cs, resources, ctm, depth):
        resources = _obj(resources) if resources is not None else None
        xo = _obj(resources.get("/XObject")) if resources is not None and resources.get("/XObject") is not None else {}
        stack = []
        for operands, op in cs.operations:
            if op == b"q":
                stack.append(ctm)
            elif op == b"Q":
                ctm = stack.pop() if stack else ctm
            elif op == b"cm" and len(operands) == 6:
                ctm = mul(tuple(float(v) for v in operands), ctm)
            elif op == b"Do" and operands:
                x = xo.get(operands[0]) if hasattr(xo, "get") else None
                x = _obj(x) if x is not None else None
                if x is None:
                    continue
                st = x.get("/Subtype")
                if st == "/Image":
                    found.append(("xobject", unit_box(ctm)))
                elif st == "/Form" and depth < 12:
                    mtx = tuple(float(v) for v in (x.get("/Matrix") or [1, 0, 0, 1, 0, 0]))
                    walk(ContentStream(x, reader), x.get("/Resources") if x.get("/Resources") is not None else resources, mul(mtx, ctm), depth + 1)
            elif op == b"INLINE IMAGE":
                found.append(("inline", unit_box(ctm)))

    cs = pg.get_contents()
    if cs is not None:
        walk(cs, pg.get("/Resources"), (1.0, 0.0, 0.0, 1.0, 0.0, 0.0), 0)
    return found


for p in sys.argv[1:]:
    r = PdfReader(p)
    print("==", p, len(r.pages), "pages")
    for i, pg in enumerate(r.pages, 1):
        mb = pg.mediabox
        for kind, (x0, y0, x1, y1) in image_boxes(r, pg):
            print(f"  page {i} {kind} box=({x0:.2f},{y0:.2f},{x1:.2f},{y1:.2f}) media=({float(mb.left):.1f},{float(mb.bottom):.1f},{float(mb.right):.1f},{float(mb.top):.1f}) "
                  f"edges_in L={(x0-float(mb.left))/72:.3f} R={(float(mb.right)-x1)/72:.3f} B={(y0-float(mb.bottom))/72:.3f} T={(float(mb.top)-y1)/72:.3f}")
