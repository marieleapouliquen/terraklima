"""Récupère sur la Wayback Machine les images de tools/images-manquantes.tsv qui y ont été archivées.
usage: python fetch_tk.py <site_dir> <cdx.txt>...
Les fichiers sont déposés dans tools/wayback/ (hors du site) ; relancer ensuite build_tk.py.
Toute photo de personnes doit être floutée (tools/blur.py du site Enviro'SYA) avant publication."""
import os, re, sys, time, subprocess

SITE, CDX = sys.argv[1], sys.argv[2:]
OUT = os.path.join(SITE, "tools/wayback")
os.makedirs(OUT, exist_ok=True)
avail = {}
for f in CDX:
    for line in open(f):
        p = line.split()
        if p and p[0].startswith("http"):
            avail[p[0]] = p[1]


def norm(stem):
    stem = re.sub(r"-\d+x\d+$", "", stem)
    return re.sub(r"(-scaled|-1|-e\d{9,})+$", "", stem)


rows = [l.rstrip("\n").split("\t") for l in open(os.path.join(SITE, "tools/images-manquantes.tsv"))][1:]
for rel, url, page in rows:
    stem, ext = os.path.splitext(os.path.basename(url))
    name = os.path.basename(rel)
    if os.path.exists(os.path.join(OUT, name)):
        continue
    cands = []
    for u, ts in avail.items():
        s, e = os.path.splitext(os.path.basename(u))
        if e.lower() != ext.lower() or norm(s) != norm(stem):
            continue
        m = re.search(r"-(\d+)x\d+$", s)
        w = int(m.group(1)) if m else 99999
        cands.append((0 if w == 99999 else (1 if w <= 1600 else 2), -w if w != 99999 else 0, u, ts))
    if not cands:
        continue
    cands.sort()
    _, _, u, ts = cands[0]
    dest = os.path.join(OUT, name)
    for attempt in range(3):
        r = subprocess.run(["curl", "-sL", "--max-time", "90", "-o", dest, "-w", "%{http_code}",
                            f"https://web.archive.org/web/{ts}id_/{u}"], capture_output=True, text=True)
        if r.stdout == "200" and os.path.getsize(dest) > 500:
            subprocess.run(["sips", "-Z", "1400", dest], capture_output=True)
            print("OK", name, "<-", u)
            break
        time.sleep(15 * (attempt + 1))
    else:
        if os.path.exists(dest):
            os.remove(dest)
        print("ECHEC", name)
    time.sleep(4)
