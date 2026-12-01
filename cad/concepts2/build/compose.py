# Puts the transparent viewport captures on one plain light background, trimmed and centred.
import sys, os, numpy as np
from PIL import Image
OUT = '/Users/paing/Documents/pursuit_drone/docs/record/concepts2/'
BG = (238, 239, 241)
def compose(name, views=('iso', 'front', 'side', 'top', 'under'), W=1800, H=1200, margin=90):
    for v in views:
        p = OUT + 'raw_' + name + '_' + v + '.png'
        if not os.path.exists(p): print('missing', p); continue
        im = Image.open(p).convert('RGBA'); a = np.array(im)[:, :, 3]
        ys, xs = np.where(a > 8)
        im = im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
        s = min((W - 2 * margin) / im.width, (H - 2 * margin) / im.height)
        im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
        c = Image.new('RGBA', (W, H), BG + (255,)); c.alpha_composite(im, ((W - im.width) // 2, (H - im.height) // 2))
        c.convert('RGB').save(OUT + name + '_' + v + '.png'); os.remove(p)
    print(name, 'pictures written')
if __name__ == '__main__':
    for n in sys.argv[1:]: compose(n)
