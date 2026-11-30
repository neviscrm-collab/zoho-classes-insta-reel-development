"""Cut Zoho Classes videos into branded, graded 9:16 Instagram reels.

usage: python reels.py [reel_id_prefix ...] [--preview] [--still] [--logos=white|cards] [--out=DIR]

  reel_id_prefix   render only reels whose id starts with this (default: all)
  --preview        also save a 4-frame preview strip next to each video
  --still          only save one still frame per reel (fast layout check)
  --logos=cards    colour logos on white cards instead of white logos on video
  --out=DIR        output folder (default: ./output)
"""
import os, re, sys, json, subprocess, math
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

S = os.path.dirname(os.path.abspath(__file__))          # repo root
ARGS = sys.argv[1:]
OUT = next((a.split('=', 1)[1] for a in ARGS if a.startswith('--out=')), f'{S}/output')
PREVIEW = '--preview' in ARGS
ONLY = [a for a in ARGS if not a.startswith('--')]
STILL = '--still' in ARGS
LOGOS = next((a.split('=')[1] for a in ARGS if a.startswith('--logos=')), 'white')
def _ffmpeg():
    if os.environ.get('FFMPEG'): return os.environ['FFMPEG']
    try:
        import imageio_ffmpeg; return imageio_ffmpeg.get_ffmpeg_exe()   # static build with vibrance/curves/libx264
    except ImportError:
        return 'ffmpeg'
FF = _ffmpeg()
SRC = f'{S}/sources/vidya-mandir.mp4'   # YouTube 6vnQ8c_LVuI (see tools/fetch_source.sh)
FPS = 30000 / 1001
W, H = 1080, 1920
VID_H = 1300                      # video window height on canvas
SRC_CROP_H = 770                  # drop burned-in subtitles at bottom of source
SRC_W = 1920
FONT_DIRS = [f'{S}/fonts', os.path.expanduser('~/Library/Fonts'), '/Library/Fonts']
def font(w, size):
    for d in FONT_DIRS:
        f = f'{d}/Zoho Puvi {w}.ttf'
        if os.path.exists(f): return ImageFont.truetype(f, size)
    sys.exit(f'Zoho Puvi {w}.ttf not found. Install the Zoho Puvi fonts or copy them into {S}/fonts/')
YELLOW = (249, 178, 29)
BG = (8, 8, 11)

GRADE = ("crop=1920:770:0:0,"
         "eq=contrast=1.07:saturation=1.12:gamma=1.01,"
         "colorbalance=rs=-0.04:gs=-0.01:bs=0.05:rm=0.03:bm=-0.02:rh=0.06:gh=0.02:bh=-0.05,"
         "curves=master='0/0.035 0.25/0.225 0.5/0.52 0.78/0.82 1/0.975',"
         "vibrance=intensity=0.18")

KICKER = 'VIDYA MANDIR ESTANCIA  ·  CHENNAI'
REELS = [
    dict(id='01-learn-with-joy', segs=[(21.6, 46.6)], chip='Joyful learning',
         headline='At Vidya Mandir Estancia, children **learn with joy,** not by force'),
    dict(id='02-covid-bridge', segs=[(94.3, 113.9), (117.6, 123.3), (136.3, 145.2)], chip='Online classes',
         headline='When COVID shut classrooms, **Zoho Classes** bridged the gap'),
    dict(id='03-ai-teacher-toolkit', segs=[(172.6, 191.9), (214.3, 220.2)], chip='AI assistant',
         headline='Teachers record lessons and build quizzes with AI on **Zoho Classes**'),
    dict(id='04-like-duolingo', segs=[(231.8, 248.7), (257.0, 266.6)], chip='Microlearning',
         headline='"Like Duolingo for school subjects": students love **Zoho Classes** microlearning'),
    dict(id='05-100-notebooks', segs=[(274.2, 287.3), (295.7, 303.6)], chip='Lesson plans & tracking',
         headline='One school saves **100 notebooks a year** with Zoho Classes'),
    dict(id='06-quietest-child', segs=[(325.9, 346.9)], chip='Live classroom games',
         headline='A smartboard tug of war got even the **quietest child** responding'),
    dict(id='07-heart-of-education', segs=[(357.1, 375.25)], tail=1.05, chip='Teacher & student friendly',
         headline='"It is the heart of education." Teachers on **Zoho Classes**'),
]
END_CLIP = f'{S}/closing/end.mp4'
END_SEC = 171 / FPS

VGRADE = ("eq=contrast=1.2:saturation=1.36:gamma=0.97,"
          "colorbalance=rs=-0.03:bs=0.05:rm=0.02:bm=-0.01:rh=0.05:gh=0.01:bh=-0.05,"
          "curves=master='0/0.02 0.25/0.2 0.5/0.5 0.78/0.83 1/0.98',"
          "vibrance=intensity=0.25")
SRC2 = f'{S}/sources/A011_10151333_C043.mp4'   # raw camera clip (263 MB, not in git: copy it here)
REELS.append(dict(
    id='08-english-tug-of-war', src=SRC2, vertical=True, chip='Live classroom games',
    # (start, end, centre-x, centre-y, zoom) in source px of the 1080x1920 clip
    segs=[(1.0, 6.5, 540, 900, 1.0), (24.0, 28.5, 540, 900, 1.06), (60.0, 64.0, 540, 900, 1.0),
          (42.0, 48.0, 540, 880, 1.14)],
    beats=[(0.25, 5.3, 'Two teams. One smartboard.'),
           (5.5, 9.8, 'Every right answer pulls your team ahead'),
           (10.0, 13.8, 'English grammar, played as a game'),
           (14.0, 19.8, 'Even the quietest child joins in')],
    music=(0.4, 22.75),
    headline='Children in Chennai CBSE schools learn English through **Zoho Classes!**'))

REELS.append(dict(
    id='09-basker-chem', name='Basker Chem', segs=[(145.32, 173.15)], chip='Teacher voices',
    # speaker talks in Tamil; captions are the video's own burned-in English subtitles
    beats=[(0.21, 2.13, 'Zoho Classes as an online teaching system'),
           (2.21, 4.13, "is a boon for today's generation,"),
           (4.21, 7.38, 'which is proved by the students of Vidya Mandir.'),
           (7.46, 8.88, 'Zoho Classes provided us'),
           (8.96, 10.38, 'with new skills'),
           (10.46, 12.63, 'and new methods of working'),
           (12.71, 15.13, 'and create a new way of teaching.'),
           (15.21, 19.63, 'During the COVID period, houses became schools,'),
           (19.71, 22.13, 'rooms became classrooms'),
           (22.21, 25.13, 'and teachers taught from home.'),
           (25.21, 27.78, 'Zoho Classes helped us to do that.')],
    headline='A chemistry teacher calls **Zoho Classes** a boon for today\'s generation'))

# ---------------------------------------------------------------- words
def load_words():
    j = json.load(open(f'{S}/sources/vidya-mandir.en.json3'))
    words = []
    for e in j['events']:
        for s in e.get('segs', []):
            t = s['utf8'].strip()
            if not t: continue
            st = (e['tStartMs'] + s.get('tOffsetMs', 0)) / 1000
            if t in ('.', ',', '"') and words:
                words[-1][1] += t; continue
            words.append([st, t])
    return words
WORDS = load_words()

def caption_chunks(segs, tail=0.0):
    """-> list of (out_start, out_end, text) in output-timeline seconds"""
    chunks, off = [], 0.0
    for si, (a, b) in enumerate(segs):
        bt = b + tail if si == len(segs) - 1 else b
        ws = [w for w in WORDS if a - 0.05 <= w[0] < bt - 0.15]
        cur = []
        def flush():
            if cur: chunks.append([cur[0][0] - a + off, None, ' '.join(x[1] for x in cur)])
        for i, w in enumerate(ws):
            cur.append(w)
            txt = ' '.join(x[1] for x in cur)
            nxt = ws[i + 1] if i + 1 < len(ws) else None
            brk = (re.search(r'[.,!?:;"]$', w[1]) and len(txt) > 4) or len(txt) > 26 or \
                  (nxt and nxt[0] - w[0] > 1.1 and len(txt) > 8)
            if brk: flush(); cur = []
        flush()
        segend = b - a + off
        off += b - a
        # set ends inside this segment
        segchunks = [c for c in chunks if c[1] is None]
        for k, c in enumerate(segchunks):
            nx = segchunks[k + 1][0] if k + 1 < len(segchunks) else segend
            c[1] = min(nx, c[0] + 3.2, segend)
    for c in chunks:
        c[2] = c[2].replace('"', '').replace(' -', '').replace('—', ', ')
        c[2] = re.sub(r'\s+([.,])', r'\1', c[2]).strip()
    return [tuple(c) for c in chunks if c[2]]

# ---------------------------------------------------------------- drawing helpers
def text_layer(lines, fnt, fill=(255, 255, 255), stroke=0, shadow=True, spacing=1.12, align='left',
               maxw=None, tracking=0):
    """lines: list of list[(word, color)] ; returns RGBA PIL image"""
    asc, desc = fnt.getmetrics(); lh = int((asc + desc) * spacing)
    space = fnt.getlength(' ')
    widths = [sum(fnt.getlength(w) for w, _ in ln) + space * (len(ln) - 1) for ln in lines]
    pad = 30
    iw = int(max(widths) + 2 * pad) if maxw is None else maxw + 2 * pad
    ih = lh * len(lines) + 2 * pad
    img = Image.new('RGBA', (iw, ih), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, ln in enumerate(lines):
        x = pad if align == 'left' else pad + ((iw - 2 * pad) - widths[i]) / 2
        y = pad + i * lh
        for w, col in ln:
            d.text((x, y), w, font=fnt, fill=col or fill, stroke_width=stroke, stroke_fill=(0, 0, 0, 255))
            x += fnt.getlength(w) + space
    if shadow:
        a = img.split()[3].filter(ImageFilter.GaussianBlur(10))
        sh = Image.new('RGBA', img.size, (0, 0, 0, 0)); sh.putalpha(a.point(lambda v: int(v * 0.65)))
        sh = Image.alpha_composite(sh, img); img = sh
    return img

def wrap_rich(text, fnt, maxw):
    lines = _wrap(text, fnt, maxw); n = len(lines); w = maxw
    while w > 240 and len(_wrap(text, fnt, w - 10)) == n: w -= 10
    return _wrap(text, fnt, w)

def _wrap(text, fnt, maxw):
    toks = []
    hl = False
    for part in re.split(r'(\*\*)', text):
        if part == '**': hl = not hl; continue
        for w in part.split():
            toks.append((w, YELLOW if hl else None))
    lines, cur = [], []
    for t in toks:
        trial = cur + [t]
        if cur and sum(fnt.getlength(w) for w, _ in trial) + fnt.getlength(' ') * (len(trial) - 1) > maxw:
            lines.append(cur); cur = [t]
        else: cur = trial
    if cur: lines.append(cur)
    return lines

def to_np(img): return np.asarray(img).astype(np.float32)

def blend(dst, layer, x, y, opacity=1.0):
    """dst float32 HxWx3, layer float32 hxwx4 (0..255)"""
    h, w = layer.shape[:2]
    x0, y0 = max(x, 0), max(y, 0); x1, y1 = min(x + w, dst.shape[1]), min(y + h, dst.shape[0])
    if x1 <= x0 or y1 <= y0: return
    l = layer[y0 - y:y1 - y, x0 - x:x1 - x]
    a = l[..., 3:4] * (opacity / 255.0)
    region = dst[y0:y1, x0:x1]
    region *= (1 - a); region += l[..., :3] * a

LOGO_SRC = Image.open(f'{S}/assets/zoho-logo-color.png')
def logo_card(card=150, radius=None):
    """official Zoho logo on a white rounded card (as supplied by brand)."""
    ss = 4; C = card * ss; r = int((radius or card * 0.16) * ss)
    img = Image.new('RGBA', (C, C), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle((0, 0, C - 1, C - 1), radius=r, fill=(255, 255, 255, 255),
                                          outline=(228, 230, 236, 255), width=2 * ss)
    lw = int(C * 0.76); lg = LOGO_SRC.resize((lw, int(LOGO_SRC.height * lw / LOGO_SRC.width)), Image.LANCZOS)
    img.alpha_composite(lg, ((C - lg.width) // 2, (C - lg.height) // 2 + int(C * 0.02)))
    return img.resize((card, card), Image.LANCZOS)

def logo_lockup(card=150, size=60, gap=22, text=True):
    cd = logo_card(card)
    f = font('Semibold', size); bbox = f.getbbox('Classes'); tw = int(f.getlength('Classes'))
    pad = 24
    img = Image.new('RGBA', (card + (gap + tw if text else 0) + 2 * pad, card + 2 * pad), (0, 0, 0, 0))
    img.alpha_composite(cd, (pad, pad))
    sh = Image.new('RGBA', img.size, (0, 0, 0, 0))
    if text:
        ImageDraw.Draw(img).text((pad + card + gap, pad + card / 2 - (bbox[1] + bbox[3]) / 2), 'Classes',
                                 font=f, fill=(255, 255, 255, 255))
    sh.putalpha(img.split()[3].filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.45)))
    return Image.alpha_composite(sh, img)

def chip(text):
    f = font('Bold', 40)
    tw = f.getlength(text); bb = f.getbbox(text)
    w, h = int(tw + 56), 72
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=36, fill=YELLOW + (255,))
    d.text((28, (h - (bb[3] + bb[1])) / 2), text, font=f, fill=(20, 20, 20, 255))
    return img

# static layers ------------------------------------------------------------
def gradient_layer():
    g = np.zeros((H, W, 4), np.float32)
    g[..., :3] = BG
    # top shade for logo legibility
    top = np.linspace(0.55, 0, 300)[:, None]
    g[:300, :, 3] = top * 255
    # bottom of video fades into background
    ys = np.arange(VID_H - 380, VID_H)
    t = ((ys - ys[0]) / (len(ys) - 1)) ** 1.6
    g[VID_H - 380:VID_H, :, 3] = t[:, None] * 255
    g[VID_H:, :, 3] = 255
    return g
GRAD = gradient_layer()
yy, xx = np.mgrid[0:VID_H, 0:W].astype(np.float32)
r = np.sqrt(((xx - W / 2) / (W * 0.72)) ** 2 + ((yy - VID_H * 0.45) / (VID_H * 0.75)) ** 2)
VIGNETTE = np.clip(1 - 0.32 * np.clip(r - 0.35, 0, 1) ** 1.5 * 1.6, 0.6, 1)[..., None]
del yy, xx, r

def _soft_shadow(img, blur=8, k=0.5, pad=24):
    out = Image.new('RGBA', (img.width + 2 * pad, img.height + 2 * pad), (0, 0, 0, 0))
    out.alpha_composite(img, (pad, pad))
    sh = Image.new('RGBA', out.size, (0, 0, 0, 0))
    sh.putalpha(out.split()[3].filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * k)))
    return Image.alpha_composite(sh, out), pad

def _trim(im):
    bb = im.getbbox(); return im.crop(bb)

def brand_left(h):
    """Zoho Classes lockup, top-left (white version straight on video, like the CRM reference)."""
    if LOGOS == 'cards':
        return _pill(_trim(Image.open(f'{S}/assets/classes-color.webp').convert('RGBA')), h)
    im = _trim(Image.open(f'{S}/assets/classes-white.webp').convert('RGBA'))
    im = im.resize((int(im.width * h / im.height), h), Image.LANCZOS)
    return _soft_shadow(im, 10, 0.55)

def zoho_mark(white_text=True):
    im = Image.open(f'{S}/assets/zoho-logo-new.webp').convert('RGBA')
    a = np.array(im)
    if white_text:   # wordmark sits below the tiles: recolour black -> white so it reads on video
        rows = np.where(a[..., 3].max(1) > 0)[0]
        tiles_bottom = int(a.shape[0] * 0.82)
        a[tiles_bottom:, :, :3] = 255
    return _trim(Image.fromarray(a))

def _pill(im, h, padx=0.30, pady=0.17):
    ss = 3; ih = int(h * ss * (1 - 2 * pady)); iw = int(im.width * ih / im.height)
    px = int(h * ss * padx * 0.6); Hc = h * ss; Wc = iw + 2 * px
    card = Image.new('RGBA', (Wc, Hc), (0, 0, 0, 0))
    ImageDraw.Draw(card).rounded_rectangle((0, 0, Wc - 1, Hc - 1), radius=int(Hc * 0.24), fill=(255, 255, 255, 255))
    card.alpha_composite(im.resize((iw, ih), Image.LANCZOS), (px, (Hc - ih) // 2))
    return _soft_shadow(card.resize((Wc // ss, h), Image.LANCZOS), 14, 0.45)

def brand_right(h):
    if LOGOS == 'cards':
        return _pill(zoho_mark(False), h)
    im = zoho_mark(True)
    im = im.resize((int(im.width * h / im.height), h), Image.LANCZOS)
    return _soft_shadow(im, 10, 0.55)

_bl, _pl = brand_left(70 if LOGOS != 'cards' else 116)
_br, _pr = brand_right(64 if LOGOS != 'cards' else 116)
LOGO_L = to_np(_bl); LOGO_R = to_np(_br)
LOGO_L_XY = (48 - _pl, 84 - _pl)
LOGO_R_XY = (W - 48 - _br.width + _pr, 84 - _pr + (70 - 64) // 2 if LOGOS != 'cards' else 84 - _pr)
KICK = to_np(text_layer([[(KICKER, (255, 255, 255, 190))]], font('Semibold', 40), shadow=False))

# ---------------------------------------------------------------- analysis
FACE = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
PROF = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_profileface.xml')

def read_frames(a, b, vf, w, h, src=None):
    cmd = [FF, '-v', 'error', '-ss', f'{a:.3f}', '-i', src or SRC, '-t', f'{b - a:.3f}', '-vf', vf,
           '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    n = w * h * 3
    while True:
        buf = p.stdout.read(n)
        if len(buf) < n: break
        yield np.frombuffer(buf, np.uint8).reshape(h, w, 3)
    p.wait()

def analyse(a, b):
    """per-frame source crop centre x (in 1920 px) + shot index, constant per shot."""
    sw, sh = 640, int(round(640 * 770 / 1920 / 2) * 2)
    prev, shot, shots, faces = None, 0, [], {}
    for i, f in enumerate(read_frames(a, b, f'crop=1920:770:0:0,scale={sw}:{sh}', sw, sh)):
        g = cv2.cvtColor(f, cv2.COLOR_RGB2GRAY)
        small = cv2.resize(g, (48, 20), interpolation=cv2.INTER_AREA).astype(np.float32)
        if prev is not None and np.abs(small - prev).mean() > 22: shot += 1
        prev = small
        shots.append(shot)
        if i % 3 == 0:
            det = list(FACE.detectMultiScale(g, 1.1, 6, minSize=(36, 36)))
            if not det:
                det = list(PROF.detectMultiScale(g, 1.1, 6, minSize=(36, 36)))
                det += [(sw - x - w, y, w, h) for (x, y, w, h) in PROF.detectMultiScale(cv2.flip(g, 1), 1.1, 6, minSize=(36, 36))]
            if det:
                x, y, w, h = max(det, key=lambda d: d[2] * d[3])
                faces.setdefault(shot, []).append((x + w / 2) * 1920 / sw)
    centres = {}
    for s in set(shots):
        fx = faces.get(s, [])
        hits = len(fx) / max(1, shots.count(s) / 3)
        centres[s] = float(np.median(fx)) if fx and hits > 0.3 else 960.0
    return shots, centres

# ---------------------------------------------------------------- render
def render(reel):
    rid = reel['id']; segs = reel['segs']
    print('==', rid, flush=True)
    caps = reel['beats'] if 'beats' in reel else caption_chunks(segs, reel.get('tail', 0.0))
    cap_imgs = []
    cf = font('Bold', 64)
    for (s0, s1, t) in caps:
        lines = wrap_rich(t, cf, 880)
        cap_imgs.append((s0, s1, to_np(text_layer(lines, cf, stroke=4, align='center', maxw=900))))
    for hs in (76, 72, 68, 64):
        hf = font('Extrabold', hs)
        if len(wrap_rich(reel['headline'], hf, 940)) <= 3: break
    head = to_np(text_layer(wrap_rich(reel['headline'], hf, 940), hf, spacing=1.08, shadow=False))
    chp = to_np(chip(reel['chip']))

    # analysis
    plan = []
    if reel.get('vertical'):
        for k, (a, b, cxv, cyv, zv) in enumerate(segs):
            n = int(round((b - a) * FPS)) + 2
            plan.append((a, b, [k] * n, {k: (cxv, cyv, zv)}))
    else:
        for (a, b) in segs:
            shots, centres = analyse(a, b)
            plan.append((a, b, shots, centres))

    total_v = sum(len(p[2]) for p in plan)
    end_n = int(round(END_SEC * FPS))
    os.makedirs(OUT, exist_ok=True)
    tmpv = f'{S}/work/{rid}.video.mp4'; os.makedirs(f'{S}/work', exist_ok=True)
    enc = subprocess.Popen([FF, '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                            '-r', '30000/1001', '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-crf', '17',
                            '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-tune', 'film', tmpv], stdin=subprocess.PIPE)
    frame_no = 0
    last_frame = None
    cw0, ch0 = SRC_CROP_H * W / VID_H, SRC_CROP_H     # source crop at zoom 1 (≈645 x 770)
    previews = []
    for (a, b, shots, centres) in plan:
        # shot lengths for ken-burns progress
        shot_len = {s: shots.count(s) for s in set(shots)}
        shot_pos = {}
        vert = reel.get('vertical')
        frames = read_frames(a, b, VGRADE, 1080, 1920, reel['src']) if vert else read_frames(a, b, GRADE, SRC_W, SRC_CROP_H)
        sw_, sh_ = (1080, 1920) if vert else (SRC_W, SRC_CROP_H)
        for i, f in enumerate(frames):
            s = shots[min(i, len(shots) - 1)]
            k = shot_pos.get(s, 0); shot_pos[s] = k + 1
            prog = k / max(1, shot_len[s] - 1)
            kb = 1.0 + 0.045 * prog * (1 if s % 2 == 0 else -1) + (0.045 if s % 2 else 0)
            if vert:
                cxv, cyv, zv = centres[s]
                zoom = zv * kb
                cw = 1080 / zoom; ch = cw * VID_H / W
                cx = min(max(cxv, cw / 2), sw_ - cw / 2)
                cy = min(max(cyv, ch / 2), sh_ - ch / 2)
            else:
                zoom = kb
                cw, ch = cw0 / zoom, ch0 / zoom
                cx = min(max(centres[s], cw / 2), SRC_W - cw / 2)
                cy = min(max(SRC_CROP_H * 0.46, ch / 2), SRC_CROP_H - ch / 2)
            sc = W / cw
            M = np.float32([[sc, 0, -(cx - cw / 2) * sc], [0, sc, -(cy - ch / 2) * sc]])
            v = cv2.warpAffine(f, M, (W, VID_H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
            bl = cv2.GaussianBlur(v, (0, 0), 1.6)
            v = cv2.addWeighted(v, 1.35, bl, -0.35, 0)
            vf = v.astype(np.float32) * VIGNETTE
            last_frame = vf
            canvas = compose(vf, frame_no, caps, cap_imgs, head, chp)
            last_canvas = canvas
            if STILL:
                if frame_no == int(total_v * 0.3):
                    Image.fromarray(canvas.astype(np.uint8)).save(f'{OUT}/{rid}_{LOGOS}_still.jpg', quality=92)
                    frames.close(); enc.stdin.close(); enc.wait(); return
                frame_no += 1; continue
            enc.stdin.write(canvas.astype(np.uint8).tobytes())
            if PREVIEW and frame_no in (12, int(total_v * 0.45), total_v - 12):
                previews.append(canvas.astype(np.uint8))
            frame_no += 1
    # end card
    # closing: animated Zoho Classes logo, then "Out now on YouTube"
    for j, ef in enumerate(read_frames(0, 60, 'null', 1080, 1920, END_CLIP)):
        if j >= end_n: break
        t = j / FPS
        mix = ease(t / 0.4)
        out = last_canvas * (1 - mix) + ef.astype(np.float32) * mix if mix < 1 else ef
        enc.stdin.write(np.clip(out, 0, 255).astype(np.uint8).tobytes())
        if PREVIEW and j in (int(end_n * 0.5), end_n - 5): previews.append(np.clip(out, 0, 255).astype(np.uint8))
        frame_no += 1
    enc.stdin.close(); enc.wait()
    if PREVIEW:
        strip = np.concatenate([cv2.resize(p, (360, 640), interpolation=cv2.INTER_AREA) for p in previews], 1)
        Image.fromarray(strip).save(f'{OUT}/{rid}_preview.jpg', quality=90)
    if 'music' in reel: mux_music(rid, reel['music'], tmpv, frame_no / FPS)
    else: mux_audio(rid, segs, tmpv, frame_no / FPS, reel.get('tail', 0.0))

def ease(t): t = min(max(t, 0), 1); return 1 - (1 - t) ** 3

def compose(vf, n, caps, cap_imgs, head, chp):
    t = n / FPS
    c = np.empty((H, W, 3), np.float32); c[:] = BG
    c[:VID_H] = vf
    blend(c, GRAD, 0, 0)
    blend(c, LOGO_L, *LOGO_L_XY)
    blend(c, LOGO_R, *LOGO_R_XY)
    e = ease((t - 0.25) / 0.5)
    blend(c, chp, 48 + int((1 - e) * -40), 270, e)
    # captions
    for (s0, s1, img) in cap_imgs:
        if s0 - 0.02 <= t < s1:
            op = min(1, (t - s0 + 0.02) / 0.12, (s1 - t) / 0.1)
            blend(c, img, (W - img.shape[1]) // 2, 1135 - img.shape[0] // 2, max(0, op))
    # kicker + headline (slide up)
    e = ease(t / 0.6)
    blend(c, KICK, 42, 1262, e)
    blend(c, head, 42, 1316 + int((1 - e) * 50), e)
    return c

def end_card_bg(vf):
    bg = np.empty((H, W, 3), np.float32); bg[:] = BG
    small = cv2.resize(vf, (W // 4, VID_H // 4))
    big = cv2.resize(cv2.GaussianBlur(small, (0, 0), 8), (W, H))
    return big * 0.38 + np.array(BG, np.float32) * 0.62

def classes_card(width=820):
    src = Image.open(f'{S}/assets/classes-logo.png').convert('RGB')
    a = np.asarray(src).astype(np.int16)
    ys, xs = np.where((255 - a).max(2) > 12)
    lg = src.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    ss = 3; Wc = width * ss; padx = int(Wc * 0.12)
    lw = Wc - 2 * padx; lh = int(lg.height * lw / lg.width); Hc = lh + 2 * int(Wc * 0.1)
    img = Image.new('RGBA', (Wc, Hc), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle((0, 0, Wc - 1, Hc - 1), radius=int(48 * ss), fill=(255, 255, 255, 255))
    img.alpha_composite(lg.resize((lw, lh), Image.LANCZOS).convert('RGBA'), (padx, (Hc - lh) // 2))
    img = img.resize((width, Hc // ss), Image.LANCZOS)
    pad = 40; out = Image.new('RGBA', (img.width + 2 * pad, img.height + 2 * pad), (0, 0, 0, 0))
    out.alpha_composite(img, (pad, pad))
    sh = Image.new('RGBA', out.size, (0, 0, 0, 0))
    sh.putalpha(out.split()[3].filter(ImageFilter.GaussianBlur(18)).point(lambda v: int(v * 0.5)))
    return Image.alpha_composite(sh, out)
END_LOGO = to_np(classes_card())
END_TAG = to_np(text_layer([[(w, None) for w in 'AI-powered student engagement'.split()],
                            [(w, None) for w in 'platform for schools'.split()]], font('Medium', 56), align='center', shadow=False))
END_URL = to_np(chip('zoho.com/classes'))

def end_card(bg, t):
    c = bg.copy()
    e1, e2, e3 = ease((t - 0.15) / 0.5), ease((t - 0.35) / 0.5), ease((t - 0.55) / 0.5)
    ly = 560
    blend(c, END_LOGO, (W - END_LOGO.shape[1]) // 2, ly + int((1 - e1) * 30), e1)
    ty = ly + END_LOGO.shape[0] + 10
    blend(c, END_TAG, (W - END_TAG.shape[1]) // 2, ty + int((1 - e2) * 30), e2)
    u = cv2.resize(END_URL, (END_URL.shape[1] * 5 // 4, END_URL.shape[0] * 5 // 4), interpolation=cv2.INTER_CUBIC)
    blend(c, u, (W - u.shape[1]) // 2, ty + END_TAG.shape[0] + 10 + int((1 - e3) * 30), e3)
    return c

def out_path(rid):
    """file name: reel['name'] if set (e.g. 'Basker Chem'), else ZohoClasses_<id>."""
    r = next(r for r in REELS if r['id'] == rid)
    return f"{OUT}/{r.get('name') or 'ZohoClasses_' + rid}.mp4"

def mux_audio(rid, segs, tmpv, dur, tail=0.0):
    ins, fl, labels = [], [], []
    segs = list(segs); segs[-1] = (segs[-1][0], segs[-1][1] + tail)
    for i, (a, b) in enumerate(segs):
        ins += ['-ss', f'{a:.3f}', '-t', f'{b - a:.3f}', '-i', SRC]
        fo = max(0.05, min(0.25, (b - a) * 0.02)) if i < len(segs) - 1 else 0.45
        fl.append(f'[{i + 1}:a]aresample=48000,afade=t=in:d=0.06,afade=t=out:st={b - a - fo:.3f}:d={fo:.3f}[s{i}]')
        labels.append(f'[s{i}]')
    # end-card music bed from the intro (music only, no speech)
    m = len(segs)
    ins += ['-ss', '4.0', '-t', f'{END_SEC - tail + 0.2:.2f}', '-i', SRC]
    fl.append(f'[{m + 1}:a]aresample=48000,volume=0.8,afade=t=in:d=0.4,afade=t=out:st={END_SEC - tail - 0.9:.2f}:d=0.9[mus]')
    fl.append(f"{''.join(labels)}[mus]concat=n={m + 1}:v=0:a=1,loudnorm=I=-14:TP=-1.5:LRA=11[aout]")
    out = out_path(rid)
    cmd = [FF, '-v', 'error', '-y', '-i', tmpv] + ins + ['-filter_complex', ';'.join(fl), '-map', '0:v', '-map', '[aout]',
           '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-t', f'{dur:.3f}', '-movflags', '+faststart', out]
    subprocess.run(cmd, check=True)
    print('   ->', out, flush=True)

def mux_music(rid, music, tmpv, dur):
    a, b = music
    vid = dur - END_SEC
    out = out_path(rid)
    fl = (f'[1:a]aresample=48000,afade=t=in:d=0.3[m];'
          f'[2:a]aresample=48000,volume=0.85[e];'
          f'[m][e]acrossfade=d=0.8:c1=tri:c2=tri,afade=t=out:st={dur - 1.0:.2f}:d=1.0,loudnorm=I=-14:TP=-1.5:LRA=11[aout]')
    subprocess.run([FF, '-v', 'error', '-y', '-i', tmpv, '-ss', f'{a}', '-t', f'{min(b - a, vid + 0.8):.3f}', '-i', SRC,
                    '-ss', '4.0', '-t', f'{END_SEC + 0.3:.3f}', '-i', SRC,
                    '-filter_complex', fl, '-map', '0:v', '-map', '[aout]',
                    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-t', f'{dur:.3f}',
                    '-movflags', '+faststart', out], check=True)
    print('   ->', out, flush=True)

if __name__ == '__main__':
    for rl in REELS:
        if rl.get('src') and not os.path.exists(rl['src']):
            if ONLY and any(rl['id'].startswith(o) for o in ONLY):
                print(f"!! skipping {rl['id']}: source {rl['src']} missing", flush=True)
            continue
        if ONLY and not any(rl['id'].startswith(o) for o in ONLY): continue
        render(rl)
