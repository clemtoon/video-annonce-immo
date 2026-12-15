// node web/cle_retours.js -> web/retours.json: the GitHub token encrypted with the feedback password
// (PBKDF2-SHA256 310k + AES-GCM, same as the page). Only the encrypted blob is published, never the token or the password.
const C = require("crypto").webcrypto, { subtle } = C, fs = require("fs"), path = require("path"), rl = require("readline");
const ask = q => new Promise(ok => {  // hidden input
  const r = rl.createInterface({ input: process.stdin, output: process.stdout, terminal: true });
  r._writeToOutput = s => { if (s.startsWith(q)) process.stdout.write(s); };
  r.question(q, a => { r.close(); process.stdout.write("\n"); ok(a.trim()); });
});
const b64 = b => Buffer.from(b).toString("base64");
const keyOf = async (pw, salt) => subtle.deriveKey({ name: "PBKDF2", salt, iterations: 310000, hash: "SHA-256" },
  await subtle.importKey("raw", new TextEncoder().encode(pw), "PBKDF2", false, ["deriveKey"]), { name: "AES-GCM", length: 256 }, false, ["encrypt", "decrypt"]);

(async () => {
  const token = await ask("Clé GitHub (github_pat_…) : "), pw = await ask("Mot de passe des retours : "), pw2 = await ask("Mot de passe (encore) : ");
  if (!token.startsWith("github_pat_")) throw new Error("Utilisez une clé « fine-grained » (elle commence par github_pat_).");
  if (pw !== pw2 || pw.length < 10) throw new Error("Les mots de passe diffèrent, ou font moins de 10 caractères.");
  const r = await fetch("https://api.github.com/repos/clemtoon/video-annonce-immo", { headers: { Authorization: `Bearer ${token}` } });
  if (!r.ok) throw new Error(`GitHub refuse cette clé (${r.status}).`);
  const salt = C.getRandomValues(new Uint8Array(16)), iv = C.getRandomValues(new Uint8Array(12)), key = await keyOf(pw, salt);
  const data = new Uint8Array(await subtle.encrypt({ name: "AES-GCM", iv }, key, new TextEncoder().encode(token)));
  const back = new TextDecoder().decode(await subtle.decrypt({ name: "AES-GCM", iv }, key, data));
  if (back !== token) throw new Error("Vérification du chiffrement échouée.");
  fs.writeFileSync(path.join(__dirname, "retours.json"), JSON.stringify({ salt: b64(salt), iv: b64(iv), data: b64(data) }));
  console.log("OK : web/retours.json écrit. Lancez maintenant : py web/build.py");
})().catch(e => { console.error("Erreur :", e.message); process.exit(1); });
