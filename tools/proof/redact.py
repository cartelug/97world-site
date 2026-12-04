#!/usr/bin/env python3
"""Paint solid blocks over the private parts of ONE screenshot.

    python3 tools/proof/redact.py original.png redacted.png  x1,y1,x2,y2  [x1,y1,x2,y2 ...]

Each box is a rectangle in the original image's pixels. Values between 0
and 1 are read as fractions of the width/height instead, so 0,0.05,1,0.11
covers a band across the top whatever the screenshot's size.

The blocks are solid and opaque (never a blur, which can be undone), and the
output is re-encoded from pixels only, so EXIF data such as GPS location and
the phone model is dropped. Keep originals OUT of the repo: they still hold
everything this script covers. Look at the output before publishing it,
then run add-shot.py on it.
"""
import sys
from PIL import Image, ImageDraw

INK = (36, 32, 29)       # the dark block already used on /proof/

args = sys.argv[1:]
crop = None
if '--crop' in args:      # --crop x1,y1,x2,y2: keep only that part (e.g. the phone in a promo graphic)
    k = args.index('--crop')
    crop = tuple(int(n) for n in args[k + 1].split(','))
    del args[k:k + 2]
if len(args) < 3:
    sys.exit(__doc__)
src, out, boxes = args[0], args[1], args[2:]
im = Image.open(src).convert('RGB')   # drops EXIF and other metadata
W, H = im.size
d = ImageDraw.Draw(im)
r = max(4, round(W / 90))
for b in boxes:
    v = [float(n) for n in b.split(',')]
    if len(v) != 4:
        sys.exit(f'bad box {b!r}: need x1,y1,x2,y2')
    if all(0 <= n <= 1 for n in v):
        v = [v[0] * W, v[1] * H, v[2] * W, v[3] * H]
    x1, y1, x2, y2 = (round(n) for n in v)
    d.rounded_rectangle([min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)], radius=r, fill=INK)
if crop:   # applied after the blocks, so box coordinates stay in the original's pixels
    im = im.crop(crop)
im.save(out)
print(f'{out}: {len(boxes)} block(s) on {W}x{H}')
