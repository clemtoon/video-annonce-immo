"""py render.py <annonce_folder>  ->  <annonce_folder>/video.mp4 (1080x1080, 25 fps slideshow)."""
import json, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
import imageio_ffmpeg

W, FPS, TR = 1080, 25, 0.4
ORANGE, PURPLE, NAVY = (255, 92, 0), (110, 40, 150), (40, 40, 90)
HERE = Path(__file__).parent
FD = "C:/Windows/Fonts/"


def font(size, bold=False):
    for n in (("poppins-semibold.ttf" if bold else "poppins-regular.ttf"), "segoeuib.ttf" if bold else "segoeui.ttf"):
        try:
            return ImageFont.truetype(FD + n, size)
        except OSError:
            pass
    return ImageFont.load_default()


def fit(d, txt, size, maxw, bold=False):
    f = font(size, bold)
    while d.textlength(txt, font=f) > maxw and size > 12:
        size -= 2
        f = font(size, bold)
    return f


def text(layer, xy, txt, size, bold=False, fill="white", shadow=False, maxw=1000):
    """Draw centered (x = center) text on an RGBA layer."""
    d = ImageDraw.Draw(layer)
    f = fit(d, txt, size, maxw, bold)
    x, y = xy
    if shadow:
        blur = Image.new("RGBA", layer.size, 0)
        ImageDraw.Draw(blur).text((x + 2, y + 3), txt, font=f, fill=(0, 0, 0, 170), anchor="mm")
        layer.alpha_composite(blur.filter(ImageFilter.GaussianBlur(3)))
    d.text((x, y), txt, font=f, fill=fill, anchor="mm")


def cover(img, w, h=None):
    h = h or w
    s = max(w / img.width, h / img.height)
    img = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    l, t = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((l, t, l + w, t + h))


def load(p):
    return ImageOps.exif_transpose(Image.open(p)).convert("RGB")


def kb(img, p, zin=True):
    S = img.width
    z = 1 + 0.08 * (p if zin else 1 - p)
    w = S / z
    o = (S - w) / 2
    return img.resize((W, W), Image.BILINEAR, box=(o, o, o + w, o + w))


def ease(x):
    x = min(max(x, 0), 1)
    return 1 - (1 - x) ** 3


def fade(layer, f):
    l = layer.copy()
    l.putalpha(l.getchannel("A").point(lambda v: int(v * f)))
    return l


def circle(img, d):
    img = cover(img, d)
    m = Image.new("L", (d * 4, d * 4), 0)
    ImageDraw.Draw(m).ellipse((0, 0, d * 4 - 1, d * 4 - 1), fill=255)
    img.putalpha(m.resize((d, d), Image.LANCZOS))
    return img


def portrait_layer(agent_img, cx, cy, d=250, ring=304, bg=None):
    L = Image.new("RGBA", (W, W), 0)
    L.alpha_composite(circle(agent_img, d), (cx - d // 2, cy - d // 2))
    ImageDraw.Draw(L).ellipse((cx - ring // 2, cy - ring // 2, cx + ring // 2, cy + ring // 2), outline="white", width=2)
    return L


def caption_layer(titre, texte):
    L = Image.new("RGBA", (W, W), 0)
    d = ImageDraw.Draw(L)
    ft, fx = font(40, True), font(36)
    pad = 46 if titre else 18  # leave room under the pill, which overlaps the card's top edge
    words, lines, cur = texte.split(), [], ""
    for w_ in words:  # wrap texte to max 2 lines
        if d.textlength((cur + " " + w_).strip(), font=fx) > 640 and cur:
            lines.append(cur); cur = w_
        else:
            cur = (cur + " " + w_).strip()
    if cur:
        lines.append(cur)
    lines = lines[:2]
    bottom = 880
    top = bottom
    if lines:
        cw = min(max(d.textlength(l, font=fx) for l in lines) + 70, 760)
        cw = max(cw, 480 if titre else 0)
        top = bottom - (len(lines) * 48 + pad + 20)
        d.rounded_rectangle((540 - cw / 2, top, 540 + cw / 2, bottom), 26, fill="white")
        for i, l in enumerate(lines):
            d.text((540, top + pad + 24 + i * 48), l, font=fx, fill=NAVY, anchor="mm")
    if titre:
        pw, ph = d.textlength(titre, font=ft) + 90, 76
        if not lines:
            top = bottom - ph // 2
        x0, y0 = 540 - pw / 2, top - ph / 2
        g = Image.new("RGB", (W, 1))
        for x in range(W):  # purple -> orange horizontal gradient across the pill
            u = min(max((x - x0) / pw, 0), 1)
            g.putpixel((x, 0), tuple(int(a + (b - a) * u) for a, b in zip(PURPLE, ORANGE)))
        m = Image.new("L", (W * 2, W * 2), 0)
        md = ImageDraw.Draw(m)
        md.rounded_rectangle((x0 * 2, y0 * 2, (x0 + pw) * 2, (y0 + ph) * 2), ph, fill=255)
        md.rounded_rectangle((x0 * 2 + 6, y0 * 2 + 6, (x0 + pw) * 2 - 6, (y0 + ph) * 2 - 6), ph - 6, fill=0)
        ring = Image.new("RGBA", (W, W), 0)
        ring.paste(g.resize((W, W)), (0, 0), m.resize((W, W), Image.LANCZOS))
        L.alpha_composite(ring)
        d.rounded_rectangle((x0 + 3, y0 + 3, x0 + pw - 3, y0 + ph - 3), ph, fill="white")
        d.text((540, top + 1), titre, font=ft, fill=NAVY, anchor="mm")
    return L


def render(folder):
    folder = Path(folder)
    a = json.loads((folder / "annonce.json").read_text(encoding="utf-8"))
    assets = HERE / "assets"
    try:
        ag = json.loads((assets / "agent.json").read_text(encoding="utf-8"))
    except Exception:
        ag = {}
    ag = {"nom": "Agent", "email": "", "site": "", "telephone": "", **ag}
    try:
        aimg = Image.open(assets / "agent.png").convert("RGB")
    except Exception:
        aimg = Image.new("RGB", (300, 300), (220, 220, 220))
    try:
        logo = Image.open(assets / "logo.png").convert("RGBA")
        logo = logo.resize((260, round(logo.height * 260 / logo.width)), Image.LANCZOS)
    except Exception:
        logo = Image.new("RGBA", (260, 77), ORANGE + (255,))
        text(logo, (130, 38), "optimhome", 36, True)
    logoL = Image.new("RGBA", (W, W), 0)
    logoL.alpha_composite(logo, (410, 0))

    S = 1188
    photos = [load(folder / p) for p in a["photos"]]
    slides = [(load(folder / s["photo"]), s.get("titre", ""), s.get("texte", "")) for s in a.get("slides", [])]
    cov = cover(photos[0], S)

    # --- scene 1: intro (3 s) + cover reveal (3 s) ---
    panel = Image.new("RGBA", (W, W), 0)
    ImageDraw.Draw(panel).rectangle((0, 540, W, W), fill=ORANGE)
    panel.alpha_composite(portrait_layer(aimg, 540, 540))
    info = Image.new("RGBA", (W, W), 0)
    text(info, (540, 760), ag["nom"], 56, True, maxw=900)
    text(info, (540, 838), ag["email"], 32, maxw=900)
    text(info, (540, 908), ag["site"], 32, maxw=900)
    ville = a.get("ville", "").upper()
    quartier = a.get("quartier", "").upper()

    def head(y):
        h = Image.new("RGBA", (W, W), 0)
        text(h, (540, y), a["titre"], 48, True, shadow=True, maxw=960)
        text(h, (540, y + 85), ville, 40, shadow=True, maxw=960)
        if quartier:
            text(h, (540, y + 127), quartier, 40, shadow=True, maxw=960)
        return h
    h_top = head(125)

    def intro(t):
        img = kb(cov, t / 6)
        img = Image.blend(img, Image.new("RGB", (W, W), 0), 0.25)
        off = round(ease((t - 3) / 0.9) * 560)
        if off < 560:
            img.paste(panel, (0, off), panel)
            img.paste(fade(info, ease((t - 0.3) / 0.7)), (0, off), fade(info, ease((t - 0.3) / 0.7)))
        e = ease((t - 3) / 0.9)
        hl = fade(h_top, ease((t - 0.2) / 0.6)) if t < 3 else h_top
        img.paste(hl, (0, round(e * 275)), hl)
        return img

    # --- slides ---
    def slide(i):
        im, ti, tx = slides[i]
        im = cover(im, S)
        cap = caption_layer(ti, tx) if (ti or tx) else None

        def f(t):
            img = kb(im, t / 3, i % 2 == 0)
            if cap:
                e = ease((t - 0.5) / 0.35)
                if e > 0:
                    c = fade(cap, e)
                    img.paste(c, (0, round((1 - e) * 24)), c)
            return img
        return f

    # --- outro (5 s) ---
    pool = (photos[1:] + photos[:1] + [x[0] for x in slides])[:3] or [photos[0]]
    while len(pool) < 3:
        pool.append(pool[0])
    og = Image.new("RGB", (W, W), ORANGE)
    for k, p in enumerate(pool):
        og.paste(cover(p, 540), ((k % 2) * 540, (k // 2) * 540))
    ol = Image.new("RGBA", (W, W), 0)
    ol.alpha_composite(portrait_layer(aimg, 810, 540))
    text(ol, (810, 780), ag["nom"].upper(), 44, True, maxw=480)
    for y, k in ((850, "email"), (890, "site"), (930, "telephone")):
        text(ol, (810, y), ag[k], 26, maxw=500)
    og.paste(ol, (0, 0), ol)

    scenes = [(6, intro)] + [(3, slide(i)) for i in range(len(slides))] + [(5, lambda t: og)]
    total = sum(d for d, _ in scenes)
    out = folder / "video.mp4"
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{W}", "-r", str(FPS), "-i", "-"]
    music = next((p for p in (assets / "music.mp3", assets / "music.m4a") if p.exists()), None)
    if music:
        cmd += ["-i", str(music), "-af", f"afade=t=out:st={total - 1}:d=1", "-c:a", "aac", "-t", str(total)]
    cmd += ["-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for si, (dur, fn) in enumerate(scenes):
        prev = scenes[si - 1][1](scenes[si - 1][0]) if si > 1 else None  # intro->cover has no push
        for k in range(round(dur * FPS)):
            t = k / FPS
            img = fn(t)
            if prev is not None and t < TR:
                off = round(W * (1 - ease(t / TR)))
                c = Image.new("RGB", (W, W))
                c.paste(prev, (off - W, 0))
                c.paste(img, (off, 0))
                ImageDraw.Draw(c).rectangle((off, 0, off + 9, W), fill=ORANGE)
                img = c
            img = img.convert("RGBA")
            img.alpha_composite(logoL)
            pr.stdin.write(img.convert("RGB").tobytes())
    pr.stdin.close()
    if pr.wait():
        raise RuntimeError("ffmpeg failed")
    return str(out)


if __name__ == "__main__":
    print(render(sys.argv[1]))
