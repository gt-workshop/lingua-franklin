"""Do browsers draw what HarfBuzz computes? Compare the width of every tuning sentence. browsers.py writes the expected widths, browsers.cjs measures."""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import translate as t, uharfbuzz as hb
F = t.Font(); out = []
for l in t.tuning():
    s = l.strip()
    if s: b = hb.Buffer(); b.add_str(s); b.guess_segment_properties(); hb.shape(F.font, b, {}); out.append([s, sum(p.x_advance for p in b.glyph_positions) / F.font.face.upem])
json.dump(out, open(t.R + '/proofs/widths.json', 'w')); print(len(out))
