"""Floute les visages des photos du site : détection Vision (image entière + tuiles agrandies) + boîtes manuelles.
usage: blur.py <orig_root> <site_root> <manual.json> [--review out_dir]"""
import sys, os, json, subprocess, tempfile, glob
from PIL import Image, ImageFilter, ImageDraw
ORIG, SITE, MANUAL = sys.argv[1:4]
REVIEW = sys.argv[5] if len(sys.argv) > 5 else None
HERE = os.path.dirname(os.path.abspath(__file__))
manual = json.load(open(MANUAL)) if os.path.exists(MANUAL) else {}

def detect(paths):
    out = subprocess.run([os.path.join(HERE, "faces")] + paths, capture_output=True, text=True).stdout
    return [json.loads(l) for l in out.splitlines()]

def find_faces(im):
    W, H = im.size
    tmpd = tempfile.mkdtemp()
    jobs = []
    p = os.path.join(tmpd, "full.png"); im.save(p); jobs.append((p, 0, 0, W, H))
    for frac in (0.5, 0.34):
        tw, th = int(W * frac), int(H * frac)
        sx, sy = max(1, int(tw * 0.6)), max(1, int(th * 0.6))
        for y0 in range(0, max(1, H - th) + sy, sy):
            for x0 in range(0, max(1, W - tw) + sx, sx):
                x0c, y0c = min(x0, W - tw), min(y0, H - th)
                k = max(1.0, 1800 / max(tw, th))
                c = im.crop((x0c, y0c, x0c + tw, y0c + th)).resize((int(tw * k), int(th * k)), Image.LANCZOS)
                p = os.path.join(tmpd, f"t{len(jobs)}.png"); c.save(p); jobs.append((p, x0c, y0c, tw, th))
    res = detect([j[0] for j in jobs])
    boxes = []
    for r, (p, x0, y0, tw, th) in zip(res, jobs):
        for x, y, w, h, conf in r.get("faces", []):
            if conf < 0.5: continue
            boxes.append([x0 + x * tw, y0 + y * th, w * tw, h * th])
    # fusion des doublons
    boxes.sort(key=lambda b: -b[2] * b[3]); keep = []
    for b in boxes:
        cx, cy = b[0] + b[2] / 2, b[1] + b[3] / 2
        if any(k[0] - k[2] * .2 <= cx <= k[0] + k[2] * 1.2 and k[1] - k[3] * .2 <= cy <= k[1] + k[3] * 1.2 for k in keep): continue
        keep.append(b)
    return keep

def blur(im, boxes):
    W, H = im.size
    out = im.copy()
    for x, y, w, h in boxes:
        pad = 0.45
        x0, y0 = max(0, int(x - w * pad)), max(0, int(y - h * pad * 1.1))
        x1, y1 = min(W, int(x + w * (1 + pad))), min(H, int(y + h * (1 + pad * 0.8)))
        if x1 - x0 < 2 or y1 - y0 < 2: continue
        region = out.crop((x0, y0, x1, y1))
        r = max(4, int(max(w, h) * 0.35))
        small = region.resize((max(1, (x1 - x0) // 8), max(1, (y1 - y0) // 8)), Image.BILINEAR).resize(region.size, Image.BILINEAR)
        blurred = small.filter(ImageFilter.GaussianBlur(r / 3))
        mask = Image.new("L", region.size, 0)
        ImageDraw.Draw(mask).ellipse((0, 0, region.size[0] - 1, region.size[1] - 1), fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(max(2, r / 6)))
        region.paste(blurred, (0, 0), mask)
        out.paste(region, (x0, y0))
    return out

for f in sorted(glob.glob(os.path.join(ORIG, "**/*.*"), recursive=True)):
    rel = os.path.relpath(f, ORIG)
    im = Image.open(f).convert("RGB")
    W, H = im.size
    auto = find_faces(im) if max(W, H) > 200 else []
    man = [[x * W, y * H, w * W, h * H] for x, y, w, h in manual.get(rel, [])]
    boxes = auto + man
    dest = os.path.join(SITE, rel)
    if boxes:
        q = 82 if max(W, H) > 200 else 90
        blur(im, boxes).save(dest, quality=q, optimize=True, progressive=True)
    else:
        Image.open(f).save(dest) if not os.path.exists(dest) else None
    print(len(auto), len(man), rel)
    if REVIEW:
        rv = blur(im, boxes); d = ImageDraw.Draw(rv)
        for x, y, w, h in auto: d.rectangle((x, y, x + w, y + h), outline=(255, 0, 0), width=max(2, W // 400))
        for x, y, w, h in man: d.rectangle((x, y, x + w, y + h), outline=(0, 120, 255), width=max(2, W // 400))
        rv.thumbnail((900, 900)); rv.save(os.path.join(REVIEW, rel.replace("/", "__")), quality=80)
