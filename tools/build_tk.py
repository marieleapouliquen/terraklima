"""Construit le contenu du site Jekyll Terra Klima (version de juin 2023) à partir des captures archivées.
usage: python build_tk.py <archives_anciens_sites> <site_dir> <blog_root>

- articles : pages de juin 2023 (v5) + fiches d'atmosphère listées en juin 2023 mais captées en 2024 (v6) ;
- images : copie locale si le fichier existe déjà (photos floutées du site Enviro'SYA en priorité),
  sinon notée dans tools/images-manquantes.tsv (à récupérer ensuite avec fetch_tk.py).
"""
import os, re, sys, json, shutil
from bs4 import BeautifulSoup
from markdownify import markdownify

ARCH, SITE, ROOT = sys.argv[1:4]
TK = os.path.join(ARCH, "2_TerraKlima_2021-2024")
V5 = os.path.join(TK, "v5_2023-06")
V6 = os.path.join(TK, "v6_2023-12_2024-05")

# ---------- index des images disponibles en local (ordre = priorité) ----------
IDX = {}
for root in [os.path.join(ROOT, "site_envirosya/assets/img"),       # photos de classe déjà floutées
             os.path.join(TK, "sauvegardes_navigateur"),
             os.path.join(SITE, "tools/wayback"),                   # images récupérées par fetch_tk.py
             os.path.join(SITE, "tools/cours")]:                    # schémas repris des documents de cours (tools/cours/SOURCES.tsv)
    for dp, dn, fn in os.walk(root):
        for f in fn:
            IDX.setdefault(f.lower(), os.path.join(dp, f))

missing = []


def clean_url(u):
    return re.sub(r"https?://web\.archive\.org/web/\d+(im_|id_|js_|cs_|if_)?/", "", u or "")


def base_name(url):
    b = os.path.basename(clean_url(url).split("?")[0])
    stem, ext = os.path.splitext(b)
    stem = re.sub(r"-\d+x\d+$", "", stem)
    stem = re.sub(r"-scaled$", "", stem)
    stem = re.sub(r"-e\d{9,}$", "", stem)
    return stem, ext.lower()


def find_local(url):
    stem, ext = base_name(url)
    for cand in (stem + ext, stem + "-scaled" + ext, stem + "-1" + ext, stem.removesuffix("-1") + ext):
        if cand.lower() in IDX:
            return IDX[cand.lower()]
    return None


def place_image(url, slug, page):
    url = clean_url(url)
    stem, ext = base_name(url)
    rel = f"/assets/img/posts/{slug}/{stem}{ext}"
    dest = os.path.join(SITE, rel.lstrip("/"))
    if not os.path.exists(dest):
        src = find_local(url)
        if src:
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.copyfile(src, dest)
        else:
            full = re.sub(r"-\d+x\d+(\.\w+)$", r"\1", url)
            missing.append((rel, full, page))
    return rel


def width_hint(img):
    for k in ("width",):
        v = img.get(k)
        if v and str(v).isdigit():
            return int(v)
    m = re.search(r"-(\d+)x(\d+)\.\w+$", clean_url(img.get("src", "")))
    return int(m.group(1)) if m else None


# ---------- liens internes ----------
GEOSONS = "https://www.marieleapouliquen.com/geosons/"
ENVIROSYA = "https://www.marieleapouliquen.com/envirosya/"
DOMAINES = {
    "ecologie": "Écologie", "geologie": "Géologie", "climatologie": "Climatologie",
    "oceanographie": "Océanographie", "physico-chimie-de-latmosphere": "Physico-chimie de l'atmosphère",
    "pollution-de-lair": "Pollution de l'air",
}
PAGES = {"envirosya", "blog", "activites-en-ligne", "mediation-scientifique", "mentions-legales"}
POSTS = set()   # rempli plus bas


def map_link(href):
    h = clean_url(href)
    m = re.match(r"https?://(?:www\.)?terraklima\.fr/?(.*?)/?(#.*)?$", h)
    if not m:
        if "geosons.fr" in h:
            return GEOSONS
        if "club-environnement-sya-france.fr" in h:
            return ENVIROSYA
        return h
    p = m.group(1).strip("/")
    if p == "":
        return "LOCAL/"
    if p.startswith("wp-content/"):
        return h
    if p.startswith("carnets-de-sciences/") or p == "category/carnets-de-sciences":
        return "LOCAL/" + (p if p != "category/carnets-de-sciences" else "carnets-de-sciences") + "/"
    if p in PAGES or p in POSTS:
        return "LOCAL/" + p + "/"
    if p.startswith(("tag/", "category/", "author/")):
        return "LOCAL/blog/"
    if "a-lecoute-de-ma-ville" in p:
        return GEOSONS + "ecoacoustique/a-l-ecoute-de-ma-ville/"
    return None   # page non archivée : le lien est retiré


def to_markdown(el, slug, page):
    for t in el.select("script,style,noscript,form,#comments,.comments-area,.elementor-share-buttons,"
                       ".elementor-post-navigation,.elementor-widget-post-navigation,.elementor-author-box,"
                       ".sharedaddy,.ez-toc-container,#ez-toc-container,.elementor-widget-post-comments"):
        t.decompose()
    for ifr in el.find_all("iframe"):
        src = clean_url(ifr.get("src", ""))
        if "umap.openstreetmap.fr" in src:
            ifr.replace_with(BeautifulSoup(f'<p>UMAPLINK</p>', "html.parser"))
        elif "youtube" in src:
            vid = re.search(r"embed/([\w-]{11})", src)
            ifr.replace_with(BeautifulSoup(f"<p>YOUTUBE{vid.group(1)}</p>" if vid else "", "html.parser"))
        else:
            ifr.decompose()
    for img in el.find_all("img"):
        src = img.get("data-src") or img.get("data-lazy-src") or img.get("src") or ""
        if not src or "gravatar" in src or src.startswith("data:") or "/plugins/" in src:
            img.decompose()
            continue
        w = width_hint(img)
        new = place_image(src, slug, page)
        tag = BeautifulSoup("", "html.parser").new_tag("img", src="IMGBASE" + new + (f"#w{w}" if w and w < 700 else ""),
                                                      alt=img.get("alt", ""))
        parent_a = img.find_parent("a")
        if parent_a and re.search(r"\.(jpe?g|png|webp|gif)$", clean_url(parent_a.get("href", "")), re.I):
            parent_a.replace_with(tag)
        else:
            img.replace_with(tag)
    for a in el.find_all("a"):
        href = a.get("href", "")
        if href in ("#", "") or href.startswith("#"):
            a.unwrap()
            continue
        new = map_link(href)
        if new is None:
            a.unwrap()
        else:
            a["href"] = new
    md = markdownify(str(el), heading_style="ATX", bullets="-", escape_underscores=False, escape_misc=False)

    def img_md(m):
        ial = f'{{: style="width: {m.group(3)}px"}}' if m.group(3) else ""
        return f"![{m.group(1)}]({{{{ '{m.group(2)}' | relative_url }}}}){ial}"
    md = re.sub(r"!\[([^\]]*)\]\(IMGBASE([^)\s#]+)(?:#w(\d+))?\)", img_md, md)
    md = re.sub(r"\(LOCAL(/[^)]*)\)", lambda m: "({{ '" + m.group(1) + "' | relative_url }})", md)
    # une image par paragraphe
    md = re.sub(r"(!\[[^\]]*\]\([^)]*\)(?:\{:[^}]*\})?)[ \t]*(?=[^\s{])", r"\1\n\n", md)
    md = re.sub(r"(\S)[ \t]*(!\[[^\]]*\]\()", r"\1\n\n\2", md)
    # images-liens éclatées sur plusieurs lignes par markdownify
    md = re.sub(r"\[\s*(!\[[^\]]*\]\([^)]*\)(?:\{:[^}]*\})?)\s*\]\(([^)]*)\)", r"\1\n\n[Lire la fiche →](\2)", md)
    md = re.sub(r"(?<!!)\[\s*\]\([^)]*\)", "", md)
    md = md.replace("UMAPLINK", '{% include umap.html %}')
    md = re.sub(r"YOUTUBE([\w-]{11})", r"{% include youtube.html id='\1' %}", md)
    md = re.sub(r"[ \t]+\n", "\n", md)
    md = re.sub(r"\n{3,}", "\n\n", md).strip() + "\n"
    return md


def front(d):
    lines = ["---"]
    for k, v in d.items():
        if v is None or v == []:
            continue
        lines.append(f"{k}: {json.dumps(v, ensure_ascii=False)}")
    return "\n".join(lines) + "\n---\n\n"


def soup(path):
    return BeautifulSoup(open(path, encoding="utf-8", errors="replace"), "html.parser")


def meta(s, prop):
    m = s.find("meta", attrs={"property": prop})
    return m["content"] if m and m.get("content") else None


def write(rel, fm, body):
    p = os.path.join(SITE, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write(front(fm) + body)


# ---------- inventaire des articles ----------
LISTES = {"", "activites-en-ligne", "blog", "envirosya", "mediation-scientifique"}
sources = {}
for f in sorted(os.listdir(V5)):
    slug = re.sub(r"^20230610_terraklima\.fr_?|\.html$", "", f)
    if slug in LISTES or slug.startswith("carnets-de-sciences"):
        continue
    sources[slug] = os.path.join(V5, f)
ATMO = ["le-milieu-atmospherique", "la-basse-atmosphere", "la-haute-atmosphere",
        "absorption-emission-du-rayonnement-electromagnetique", "les-couleurs-du-ciel", "principe-de-la-convection",
        "la-convection-planetaire", "fronts-anticyclones-et-depressions", "les-cyclones"]
for slug in ATMO:
    cand = [f for f in os.listdir(V6) if f.endswith("_" + slug + ".html")]
    sources[slug] = os.path.join(V6, cand[0])
# compléments récupérés sur la Wayback Machine (captures absentes ou tronquées dans l'archive locale)
CAPT = os.path.join(SITE, "tools/captures")
ECOLOGIE = ["fiche-n1-les-debuts-de-la-biologie", "fiche-n2-la-selection-naturelle",
            "fiche-n3-mendel-et-les-debuts-de-la-genetique", "fiche-n4-derive-genetique-et-speciation",
            "fiche-n5-la-biodiversite"]
for slug in ECOLOGIE + ["fronts-anticyclones-et-depressions", "la-haute-atmosphere"]:
    if os.path.exists(os.path.join(CAPT, slug + ".html")):
        sources[slug] = os.path.join(CAPT, slug + ".html")
POSTS.update(sources)

# rubriques (d'après les pages de rubrique de juin 2023)
DOM = {}
for d in DOMAINES:
    p = os.path.join(V5, f"20230610_terraklima.fr_carnets-de-sciences_{d}.html")
    if not os.path.exists(p):
        continue
    for a in soup(p).select("a[href]"):
        m = re.match(r"https?://terraklima\.fr/([a-z0-9-]+)/?$", clean_url(a["href"]))
        if m and m.group(1) in sources and a.get_text(strip=True):
            DOM.setdefault(m.group(1), [])
            if d not in DOM[m.group(1)]:
                DOM[m.group(1)].append(d)
for s_ in ECOLOGIE:
    DOM[s_] = ["ecologie"]
for s_ in ("lozone", "le-smog", "les-pluies-acides"):
    DOM[s_] = ["pollution-de-lair", "physico-chimie-de-latmosphere"]

# billets du blog (auteur affiché sur la page Blog)
BLOG = {}
bs = soup(os.path.join(V5, "20230610_terraklima.fr_blog.html"))
for art in bs.select("article"):
    a = art.find("a", href=re.compile(r"terraklima\.fr/[a-z0-9-]+/?$"))
    if not a:
        continue
    slug = clean_url(a["href"]).rstrip("/").split("/")[-1]
    txt = art.get_text("\n", strip=True)
    auteur = "EnviroSYA" if "\nEnviroSYA\n" in "\n" + txt + "\n" else ("Marie-Léa Pouliquen" if "Marie-Léa Pouliquen" in txt else None)
    BLOG[slug] = auteur

report = []
for slug, path in sources.items():
    s = soup(path)
    title = (s.select_one("h1.elementor-heading-title, h1.page-header-title, h1.entry-title, h1") or s.title).get_text(" ", strip=True)
    title = re.sub(r"\s+-\s+terra ?klima$", "", title).replace("Fiche Fiche", "Fiche")
    date = (meta(s, "article:published_time") or "")[:19].replace("T", " ")
    if not date and slug == "la-station-meteo":
        date = "2022-12-20 12:00:00"
    body = s.select_one(".entry-content") or s.select_one("[data-elementor-type='wp-page'], [data-elementor-type='wp-post']") or s.select_one("main, #main")
    if body is None:
        print("SANS CONTENU", slug, path); continue
    tags = sorted({a.get_text(strip=True) for a in s.select('a[href*="/tag/"]') if a.get_text(strip=True)})
    md = to_markdown(body, slug, slug)
    # la page station météo répète son chapeau
    md = re.sub(r"^(.{80,}?)\n\n\1\n", r"\1\n", md, flags=re.S)
    # citation mal balisée dans l'original
    md = md.replace("gel par an).**Les vents", "gel par an). Les vents").replace("nord-est.**Ils", "nord-est. Ils") \
           .replace("péninsule.**Le ciel", "péninsule. Le ciel")
    og = meta(s, "og:image")
    image = place_image(og, slug, slug) if og and "uploads" in og else None
    if slug in BLOG:
        fm = {"title": title, "date": date, "categories": ["blog"], "auteur": BLOG[slug], "tags": tags, "image": image}
    else:
        doms = DOM.get(slug, ["climatologie"])
        fm = {"title": title, "date": date, "categories": ["carnets"], "domaines": doms, "tags": tags, "image": image}
        if path.startswith(V6) or path.startswith(CAPT):
            fm["source"] = "capture Wayback " + ("de juin 2023" if "fiche-n" in slug else "de 2024")
    write(f"_posts/{date[:10]}-{slug}.md", fm, md)
    report.append((slug, fm["categories"][0], fm.get("domaines"), len(md.split())))

# ---------- pages ----------
def page_body(name, slug):
    s = soup(os.path.join(V5, name))
    el = s.select_one("[data-elementor-type='wp-page']") or s.select_one(".entry-content") or s.select_one("#content")
    return s, el


def strip_listing(el):
    """retire les grilles d'articles (régénérées par Jekyll)"""
    for t in el.select(".elementor-widget-posts, .elementor-widget-eael-post-grid, .elementor-widget-eael-post-list, "
                       ".elementor-widget-archive-posts, .elementor-widget-ucaddon_post_grid, .eael-post-grid-container, "
                       ".elementor-widget-wp-widget-recent-posts, .elementor-posts-container, .elementor-pagination"):
        t.decompose()
    return el


for d, label in DOMAINES.items():
    p = os.path.join(V5, f"20230610_terraklima.fr_carnets-de-sciences_{d}.html")
    if os.path.exists(p):
        s, el = page_body(os.path.basename(p), d)
        md = to_markdown(strip_listing(el), "carnets-" + d, "carnets/" + d)
        md = re.sub(r"^#\s+" + re.escape(label.replace("'", "’")) + r"\s*\n", "", md)
    else:
        md = ""
    write(f"carnets-de-sciences/{d}.md", {"title": label, "layout": "domaine", "domaine": d,
                                          "permalink": f"/carnets-de-sciences/{d}/"}, md)

for name, slug, title in [("20230610_terraklima.fr_envirosya.html", "envirosya", "Enviro'SYA"),
                          ("20230610_terraklima.fr_mediation-scientifique.html", "mediation-scientifique", "Médiation scientifique"),
                          ("20230610_terraklima.fr_activites-en-ligne.html", "activites-en-ligne", "Activités en ligne")]:
    s, el = page_body(name, slug)
    md = to_markdown(strip_listing(el), slug, slug)
    write(f"_pages_src/{slug}.md", {"title": title, "permalink": f"/{slug}/"}, md)

# galeries de photos de classe (déjà floutées) reprises du site Enviro'SYA
GALERIES = {"atelier-fresque-du-climat": "2021-11-25-la-fresque-du-climat.md",
            "experience-fabriquer-des-capteurs-de-qualite-de-lair": "2023-03-07-fabriquer-des-capteurs-de-qualite-de-lair.md"}
for slug, src in GALERIES.items():
    es = open(os.path.join(ROOT, "site_envirosya/_posts", src), encoding="utf-8").read()
    i = es.find("### En images")
    if i < 0:
        continue
    bloc = es[i:].strip() + "\n"
    for old in set(re.findall(r"/assets/img/posts/([^/']+)/([^']+)", bloc)):
        srcf = os.path.join(ROOT, "site_envirosya/assets/img/posts", *old)
        dest = os.path.join(SITE, "assets/img/posts", slug, old[1])
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copyfile(srcf, dest)
        bloc = bloc.replace(f"/assets/img/posts/{old[0]}/{old[1]}", f"/assets/img/posts/{slug}/{old[1]}")
    post = [f for f in os.listdir(os.path.join(SITE, "_posts")) if f.endswith(slug + ".md")][0]
    with open(os.path.join(SITE, "_posts", post), "a", encoding="utf-8") as f:
        f.write("\n" + bloc)

# (mentions légales : page écrite à la main, la capture contient des coordonnées personnelles)

with open(os.path.join(SITE, "tools/images-manquantes.tsv"), "w") as f:
    f.write("chemin_dans_le_site\turl_d_origine\tpage\n")
    seen = set()
    for r in missing:
        if r[0] not in seen:
            seen.add(r[0])
            f.write("\t".join(r) + "\n")
for r in sorted(report, key=lambda r: (r[1], str(r[2]))):
    print(*r)
print("articles", len(report), "images manquantes", len(seen))
