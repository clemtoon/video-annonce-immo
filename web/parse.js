// Port of scrape.py: saved SeLoger page (text) -> {titre, ville, quartier, photos:[{id,url,description}], slides:[{p, titre, texte}]}
// slide.p = index into photos. Throws an Error with a French message if the page is not a SeLoger listing.
const ROOMS = [
  ["sejour", /s[ée]jour|salon|salle . manger/i, "Séjour", [["cheminée", "Cheminée à insert"], ["double séjour", "Double séjour lumineux"]]],
  ["cuisine", /cuisine/i, "Cuisine", [["îlot", "Îlot central"], ["équipée", "Cuisine équipée"]]],
  ["chambre", /chambre/i, "Chambre", [["suite parentale", "Suite parentale"], ["placards", "Avec placards"]]],
  ["sdb", /salle de bain|salle d.eau|douche/i, "Salle de bain", [["balnéo", "Baignoire balnéo"], ["baignoire", "Baignoire et douche"]]],
  ["bureau", /bureau/i, "Bureau", [["faire office de chambre", "Peut faire office de chambre"]]],
  ["jardin", /jardin|terrasse|piscine|ext[ée]rieur|balcon/i, "Jardin", [["piscine", "Piscine"], ["terrasse", "Terrasse"], ["paysag", "Jardin paysager"]]],
];
const txt = s => (s || "").replace(/[\u00a0\u202f ]/g, " ").trim();

function loadBlob(t) {
  const mark = '__UFRN_LIFECYCLE_SERVERREQUEST__"]=JSON.parse(';
  let i = t.indexOf(mark);
  if (i < 0 || t[i += mark.length] !== '"') return {};
  let j = i + 1;  // scan to the closing quote (a regex over a multi-MB string risks stack overflow)
  while (j < t.length && t[j] !== '"') j += t[j] === "\\" ? 2 : 1;
  try { return JSON.parse(JSON.parse(t.slice(i, j + 1))).app_cldp.data.classified || {}; }
  catch (e) { return {}; }  // shortcut: fallback below gives photos only, upgrade if SeLoger changes the blob
}

function photosOf(c, t) {
  let imgs = ((c.domains || {}).medias || {}).images;
  if (!imgs || !imgs.length) {
    const u = t.replace(/\\"/g, '"'), re = /"id":"([0-9a-f-]{36})","key":"[^"]*","url":"(https:\/\/cdnihddipa[^"]+)","description":"([^"]*)"/g;
    imgs = [...u.matchAll(re)].map(m => ({ id: m[1], url: m[2], description: m[3] }));
  }
  const seen = new Set();
  return imgs.filter(i => !seen.has(i.id) && seen.add(i.id));
}

function slidesOf(photos, desc, info) {
  const lo = desc.toLowerCase(), out = [], used = new Set();
  for (const [key, rx, label, facts] of ROOMS)
    for (let n = 1; n < photos.length; n++)  // photo 0 = cover
      if (!used.has(key) && rx.test(photos[n].description || "")) {
        used.add(key);
        const f = facts.find(([k]) => lo.includes(k));
        let texte = f ? f[1] : "";
        if (key === "sejour" && info.surface) texte = `${info.surface} habitables`;
        if (key === "jardin" && info.terrain) texte = `Terrain de ${info.terrain}`;
        out.push({ p: n, titre: key === "chambre" && info.chambres ? `${info.chambres} chambre${+info.chambres > 1 ? "s" : ""}` : label, texte });
        break;
      }
  return out.slice(0, 6);
}

function parse(html) {
  const c = loadBlob(html), photos = photosOf(c, html);
  if (!photos.length) throw new Error("Ce fichier ne ressemble pas à une annonce SeLoger enregistrée. Ouvrez l'annonce sur SeLoger, faites Ctrl+S (« Page web complète ») puis glissez le fichier .html ici.");
  const S = c.sections || {}, hf = S.hardFacts || {}, raw = c.rawData || {};
  const kf = (hf.keyfacts || []).map(txt).join(" | ");
  const pick = rx => ((kf.match(rx) || [])[1] || "").trim();
  const info = { surface: pick(/([\d ]+ m²)(?! de terrain)/), terrain: pick(/([\d ]+ m²) de terrain/), chambres: pick(/(\d+) chambre/), pieces: pick(/(\d+) pi[eè]ce/) };
  if (info.terrain && info.surface.endsWith(info.terrain)) info.surface = "";
  const addr = (S.location || {}).address || {};
  let kind = { Maison: "Maison", Appartement: "Appartement" }[raw.propertyTypeLabel] || hf.shortTitle || "Bien";
  if (kind === "Maison" && parseInt(info.chambres || 0) >= 4) kind += " familiale";
  const verb = raw.distributionType === "RENT" ? "à louer" : "à vendre";
  const desc = (((S.description || {}).description) || "").replace(/\r/g, "").split("\n\n")
    .filter(p => !/^(Les informations sur les risques|Contactez)/.test(p.trim())).join("\n\n");
  return { titre: `${kind} ${verb}`.slice(0, 30), ville: addr.city || "", quartier: addr.district || "", surface: info.surface, pieces: info.pieces, chambres: info.chambres, prix: txt((hf.price || {}).formatted), photos, slides: slidesOf(photos, desc, info) };
}
if (typeof module !== "undefined") module.exports = { parse };
