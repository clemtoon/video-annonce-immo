"""Saved SeLoger page (Ctrl+S) -> <name>/photos/NN.jpg + annonce.json.  Usage: py scrape.py <file.html | folder>"""
import io, json, os, re, sys, glob, requests
from PIL import Image

# photo 1 (facade) is the cover, so no facade slide.
# (room key, label regex on the photo description, label shown, [(keyword in text, caption line)])
ROOMS = [
    ("sejour", r"s[ée]jour|salon|salle . manger", "Séjour", [("cheminée", "Cheminée à insert"), ("double séjour", "Double séjour lumineux")]),
    ("cuisine", r"cuisine", "Cuisine", [("îlot", "Îlot central"), ("équipée", "Cuisine équipée")]),
    ("chambre", r"chambre", "Chambre", [("suite parentale", "Suite parentale"), ("placards", "Avec placards")]),
    ("sdb", r"salle de bain|salle d.eau|douche", "Salle de bain", [("balnéo", "Baignoire balnéo"), ("baignoire", "Baignoire et douche")]),
    ("bureau", r"bureau", "Bureau", [("faire office de chambre", "Peut faire office de chambre")]),
    ("jardin", r"jardin|terrasse|piscine|ext[ée]rieur|balcon", "Jardin", [("piscine", "Piscine"), ("terrasse", "Terrasse"), ("paysag", "Jardin paysager")]),
]

def txt(s):  # no-break / narrow spaces -> plain
    return re.sub(r"[ \xa0]", " ", s or "").strip()

def load(html):
    t = open(html, encoding="utf-8", errors="replace").read()
    m = re.search(r'__UFRN_LIFECYCLE_SERVERREQUEST__"\]=JSON\.parse\(("(?:[^"\\]|\\.)*")\)', t)
    try:
        return json.loads(json.loads(m.group(1)))["app_cldp"]["data"]["classified"], t
    except Exception:  # shortcut: regex fallback gives photos only (no price/city...), upgrade if SeLoger changes the JSON blob
        return {}, t

def photos_of(c, t):
    imgs = (c.get("domains") or {}).get("medias", {}).get("images")
    if not imgs:
        u = t.replace('\\"', '"')
        imgs = [dict(id=i, url=x, description=d) for i, x, d in re.findall(
            r'"id":"([0-9a-f-]{36})","key":"[^"]*","url":"(https://cdnihddipa[^"]+)","description":"([^"]*)"', u)]
    seen, out = set(), []
    for i in imgs:
        if i["id"] not in seen:
            seen.add(i["id"]); out.append(i)
    return out

def fetch(img, html, dest):
    cands = [img["url"], img["url"].split("?")[0]]  # as given, then without the seal
    for u in cands:
        try:
            r = requests.get(u, timeout=30)
            if r.ok:
                return Image.open(io.BytesIO(r.content)), r.content
        except Exception:
            pass
    local = f"{html[:-5]}_files/{img['id']}.jpg"  # Ctrl+S copy
    if os.path.exists(local):
        return Image.open(local), open(local, "rb").read()
    return None, None

def slides_of(photos, desc, info):
    lo, out, used = desc.lower(), [], set()
    for key, rx, label, facts in ROOMS:
        for n, p in enumerate(photos[1:], 2):  # photo 1 = cover
            if key not in used and re.search(rx, p.get("description") or "", re.I):
                used.add(key)
                titre = f"{info['chambres']} chambres" if key == "chambre" and info["chambres"] else label
                texte = next((v for k, v in facts if k in lo), "")
                if key == "sejour" and info["surface"]: texte = f"{info['surface']} habitables"
                if key == "jardin" and info["terrain"]: texte = f"Terrain de {info['terrain']}"
                out.append({"photo": f"photos/{n:02d}.jpg", "titre": titre, "texte": texte}); break
    return out[:6]

def scrape(path):
    if os.path.isdir(path):
        path = max(glob.glob(os.path.join(path, "*.html")), key=os.path.getmtime)
    html = os.path.abspath(path)
    out = html[:-5]
    os.makedirs(out + "/photos", exist_ok=True)
    c, t = load(html)
    photos = photos_of(c, t)
    for n, img in enumerate(photos, 1):
        f = f"{out}/photos/{n:02d}.jpg"
        if os.path.exists(f):
            continue
        im, raw = fetch(img, html, f)
        if im is None:
            print("photo manquante:", img["url"][:80]); continue
        if im.format == "JPEG": open(f, "wb").write(raw)
        else: im.convert("RGB").save(f, quality=95)
    ann = out + "/annonce.json"
    if os.path.exists(ann):  # user may have edited captions
        return out
    S = c.get("sections", {}); hf = S.get("hardFacts", {})
    kf = " | ".join(txt(x) for x in hf.get("keyfacts", []))
    pick = lambda rx: (re.search(rx, kf) or [0, ""])[1].strip()
    info = dict(surface=pick(r"([\d ]+ m²)(?! de terrain)"), terrain=pick(r"([\d ]+ m²) de terrain"),
                pieces=pick(r"(\d+) pièce"), chambres=pick(r"(\d+) chambre"))
    if info["terrain"] and info["surface"].endswith(info["terrain"]): info["surface"] = ""
    addr = S.get("location", {}).get("address", {})
    kind = {"Maison": "Maison", "Appartement": "Appartement"}.get(c.get("rawData", {}).get("propertyTypeLabel"), hf.get("shortTitle") or "Bien")
    if kind == "Maison" and int(info["chambres"] or 0) >= 4: kind += " familiale"
    verb = "à louer" if c.get("rawData", {}).get("distributionType") == "RENT" else "à vendre"
    desc = "\n\n".join(p for p in (S.get("description", {}).get("description") or "").replace("\r", "").split("\n\n")
                       if not re.match(r"Les informations sur les risques|Contactez", p.strip()))
    names = [f"photos/{n:02d}.jpg" for n in range(1, len(photos) + 1) if os.path.exists(f"{out}/photos/{n:02d}.jpg")]
    data = {"titre": f"{kind} {verb}"[:30], "ville": addr.get("city", ""), "quartier": addr.get("district", ""),
            "prix": txt(hf.get("price", {}).get("formatted")), "surface": info["surface"], "pieces": info["pieces"],
            "chambres": info["chambres"], "description": desc.strip(), "photos": names,
            "slides": slides_of(photos, desc, info)}
    json.dump(data, open(ann, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    return out

if __name__ == "__main__":
    print(scrape(sys.argv[1]))
