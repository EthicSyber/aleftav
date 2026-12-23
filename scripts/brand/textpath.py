"""Shape text with HarfBuzz and return SVG path data (y down), plus advance width, for a font size."""
import io, uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

_cache = {}
def _load(path):
    if path not in _cache:
        t = TTFont(path); buf = io.BytesIO(); t.flavor = None; t.save(buf)
        data = buf.getvalue()
        face = hb.Face(data); font = hb.Font(face)
        _cache[path] = (t, font, t['head'].unitsPerEm)
    return _cache[path]

def text_path(path, text, size, x=0, y=0, rtl=False, tracking=0):
    t, font, upem = _load(path)
    b = hb.Buffer(); b.add_str(text); b.guess_segment_properties()
    if rtl: b.direction = "rtl"
    hb.shape(font, b, {"kern": True, "liga": True})
    gs = t.getGlyphSet(); order = t.getGlyphOrder()
    s = size / upem
    pen = SVGPathPen(gs); cx = 0
    for info, pos in zip(b.glyph_infos, b.glyph_positions):
        name = order[info.codepoint]
        tp = TransformPen(pen, (s, 0, 0, -s, x + (cx + pos.x_offset) * s, y - pos.y_offset * s))
        gs[name].draw(tp)
        cx += pos.x_advance + tracking
    return pen.getCommands(), cx * s
