// node test_parse.js "<saved.html>" "<annonce.json>"
const fs = require("fs"), { parse } = require("./parse.js");
const [h, j] = process.argv.slice(2), r = parse(fs.readFileSync(h, "utf8")), a = JSON.parse(fs.readFileSync(j, "utf8")), bad = [];
for (const k of ["titre", "ville", "quartier"]) if (r[k] !== a[k]) bad.push(`${k}: ${r[k]} != ${a[k]}`);
if (r.photos.length !== a.photos.length) bad.push(`photos ${r.photos.length} != ${a.photos.length}`);
const s = r.slides.map(x => ({ photo: `photos/${String(x.p + 1).padStart(2, "0")}.jpg`, titre: x.titre, texte: x.texte }));
if (JSON.stringify(s) !== JSON.stringify(a.slides)) bad.push("slides differ: " + JSON.stringify(s));
console.log(bad.length ? "FAIL\n" + bad.join("\n") : `OK  ${r.titre} | ${r.ville} | ${r.quartier} | ${r.photos.length} photos | ${s.length} slides`);
try { parse("<html>rien</html>"); console.log("FAIL no error"); } catch (e) { console.log("non-SeLoger rejected:", e.message.slice(0, 40)); }
