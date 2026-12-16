"""py build.py -> ../index.html (app.html + parse.js + assets inlined as base64)."""
import base64, json
from pathlib import Path
H = Path(__file__).parent
A = H.parent / "assets"
b64 = lambda f, mime: f"data:{mime};base64," + base64.b64encode((A / f).read_bytes()).decode()
assets = (f"const LOGO={json.dumps(b64('logo.png', 'image/png'))},AGENT_IMG={json.dumps(b64('agent.png', 'image/png'))},"
          # only a royalty-free music.mp3 is published; the old tool's music.m4a stays local
          f"MUSIC={json.dumps(b64('music.mp3', 'audio/mpeg') if (A / 'music.mp3').exists() else '')},AGENT={(A / 'agent.json').read_text(encoding='utf-8').strip()},"
          # feedback: GitHub token encrypted with a password (node web/cle_retours.js); null = feedback form disabled
          f"RETOURS={(H / 'retours.json').read_text(encoding='utf-8') if (H / 'retours.json').exists() else 'null'};")
# version badge: web/version.txt is bumped on every build, so the page shows whether the latest update is live
V = H / "version.txt"; ver = int(V.read_text().strip() or 0) + 1; V.write_text(f"{ver}\n")
html = (H / "app.html").read_text(encoding="utf-8").replace("/*PARSE*/", (H / "parse.js").read_text(encoding="utf-8")).replace("/*ASSETS*/", assets).replace("/*VERSION*/", f"v{ver}")
(H.parent / "index.html").write_text(html, encoding="utf-8")  # repo root = GitHub Pages site
print("index.html", len(html) // 1024, "Ko")
