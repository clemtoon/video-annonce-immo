// node web/cle_retours.js -> web/retours.json: the GitHub token encrypted with the feedback password
// (PBKDF2-SHA256 310k + AES-GCM, same as the page). Only the encrypted blob is published, never the token or the password.
// The token is read from the clipboard (pasting into a terminal truncated it), which is emptied afterwards.
const C = require("crypto").webcrypto, { subtle } = C, fs = require("fs"), path = require("path"), rl = require("readline"), { execSync } = require("child_process");
const ps = cmd => execSync(`powershell -NoProfile -Command "${cmd}"`, { encoding: "utf8" });
const ask = q => new Promise(ok => { const r = rl.createInterface({ input: process.stdin, output: process.stdout }); r.question(q, a => { r.close(); ok(a.trim()); }); });
const b64 = b => Buffer.from(b).toString("base64");
const keyOf = async (pw, salt) => subtle.deriveKey({ name: "PBKDF2", salt, iterations: 310000, hash: "SHA-256" },
  await subtle.importKey("raw", new TextEncoder().encode(pw), "PBKDF2", false, ["deriveKey"]), { name: "AES-GCM", length: 256 }, false, ["encrypt", "decrypt"]);

(async () => {
  console.log("J'attends qu'une clé github_pat_… valide soit copiée (Ctrl+C ou bouton copier, depuis votre navigateur habituel)…");
  const tried = new Set(); let token;
  for (const t0 = Date.now(); !token; await new Promise(r => setTimeout(r, 1500))) {  // poll the clipboard for up to 10 min
    if (Date.now() - t0 > 6e5) throw new Error("Aucune clé valide copiée en 10 minutes.");
    const c = (ps("Get-Clipboard -Raw") || "").trim();
    if (!/^github_pat_\w{60,}$/.test(c) || tried.has(c)) continue;
    tried.add(c);
    const r = await fetch("https://api.github.com/repos/clemtoon/video-annonce-immo", { headers: { Authorization: `Bearer ${c}` } });
    if (r.ok) token = c; else console.log(`Une clé copiée est refusée par GitHub (${r.status}, sans doute l'ancienne). J'attends la nouvelle…`);
  }
  console.log(`Clé GitHub lue dans le presse-papiers et acceptée par GitHub (${token.length} caractères).`);
  const pw = await ask("Mot de passe des retours (10 caractères minimum, il s'affiche) : ");
  if (pw.length < 10) throw new Error("Mot de passe trop court (10 caractères minimum).");
  const salt = C.getRandomValues(new Uint8Array(16)), iv = C.getRandomValues(new Uint8Array(12)), key = await keyOf(pw, salt);
  const data = new Uint8Array(await subtle.encrypt({ name: "AES-GCM", iv }, key, new TextEncoder().encode(token)));
  if (new TextDecoder().decode(await subtle.decrypt({ name: "AES-GCM", iv }, key, data)) !== token) throw new Error("Vérification du chiffrement échouée.");
  fs.writeFileSync(path.join(__dirname, "retours.json"), JSON.stringify({ salt: b64(salt), iv: b64(iv), data: b64(data) }));
  ps("Set-Clipboard -Value ' '");
  console.log("OK : web/retours.json écrit (presse-papiers vidé). Notez bien le mot de passe pour votre mère.");
})().catch(e => { console.error("Erreur :", e.message); process.exit(1); });
