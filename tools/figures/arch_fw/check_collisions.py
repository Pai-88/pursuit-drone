"""Collision check for the arch_fw_* vector PDFs: text over text, and straight line segments through text.
Usage: python3 tools/figures/arch_fw/check_collisions.py docs/record/fig/arch_fw_states.pdf [shrink_pt]  (needs PyMuPDF)
Prints the page size, every text-text overlap, and every line segment that passes through a text box."""
import sys, fitz, itertools
pdf = sys.argv[1]
shrink = float(sys.argv[2]) if len(sys.argv) > 2 else 0.8
d = fitz.open(pdf); pg = d[0]
print('page', round(pg.rect.width, 1), 'x', round(pg.rect.height, 1))
spans = []
for b in pg.get_text('dict')['blocks']:
    for l in b.get('lines', []):
        for s in l['spans']:
            if s['text'].strip():
                r = fitz.Rect(s['bbox'])
                # tighten to the glyph body: pdf bboxes include ascender/descender space
                h = r.height
                r = fitz.Rect(r.x0 + shrink, r.y0 + 0.22 * h, r.x1 - shrink, r.y1 - 0.22 * h)
                spans.append((s['text'], r, round(s['size'], 1)))
print('text spans', len(spans), 'sizes', sorted(set(sz for _, _, sz in spans)))
bad = 0
for (t1, r1, _), (t2, r2, _) in itertools.combinations(spans, 2):
    if r1.intersects(r2):
        print('TEXT OVERLAP:', repr(t1), repr(t2)); bad += 1
segs = []
for dr in pg.get_drawings():
    for it in dr['items']:
        if it[0] == 'l':
            segs.append((it[1], it[2]))
        elif it[0] == 're':
            r = it[1]
            segs += [(r.tl, r.tr), (r.tr, r.br), (r.br, r.bl), (r.bl, r.tl)]
def seg_hits_rect(p, q, r):
    # Liang-Barsky clip
    x0, y0, x1, y1 = p.x, p.y, q.x, q.y
    dx, dy = x1 - x0, y1 - y0
    t0, t1 = 0.0, 1.0
    for pp, qq in ((-dx, x0 - r.x0), (dx, r.x1 - x0), (-dy, y0 - r.y0), (dy, r.y1 - y0)):
        if pp == 0:
            if qq < 0: return False
        else:
            t = qq / pp
            if pp < 0: t0 = max(t0, t)
            else: t1 = min(t1, t)
            if t0 > t1: return False
    return True
for t, r, _ in spans:
    for p, q in segs:
        if seg_hits_rect(p, q, r):
            print('LINE THROUGH TEXT:', repr(t), 'segment', (round(p.x,1), round(p.y,1)), (round(q.x,1), round(q.y,1))); bad += 1
            break
print('problems', bad)
