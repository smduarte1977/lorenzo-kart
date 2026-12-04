"""Renderiza um resumão em capítulos MP4 verticais (1080x1920) com narração mista pt/en.
Uso: python3 render_resumao.py roteiro_modulo saida_dir [titulo] [cap_ini cap_fim]
"""
import asyncio, importlib, json, os, re, subprocess, sys, unicodedata
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__))
from tts import synth

W, H = 1080, 1920
IM = [None]
SR = 24000
FB = '/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
FM = '/usr/share/fonts/truetype/google-fonts/Poppins-Medium.ttf'
FE = '/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf'
EMO = ImageFont.truetype(FE, 109)
from fontTools.ttLib import TTFont
FD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
_CM = set(TTFont(FB).getBestCmap())
def is_emo(ch):
    o = ord(ch)
    return o >= 0x1F000 or 0x2600 <= o <= 0x27BF or 0x2300 <= o <= 0x23FF or 0x2B00 <= o <= 0x2BFF or o in (0x2122, 0x2139, 0x3030)
def runs(text):
    out = []
    for ch in text:
        if ch in '\ufe0f\u200d' or 0x1F3FB <= ord(ch) <= 0x1F3FF or (out and out[-1][0] == 'e' and out[-1][1].endswith('\u200d')):
            if out and out[-1][0] == 'e': out[-1][1] += ch; continue
        if ord(ch) in (0x2192, 0x2260, 0x2212) or (not is_emo(ch) and ord(ch) not in _CM and not ch.isspace()): k = 'd'
        elif is_emo(ch) and ord(ch) not in (0x2192,): k = 'e'
        else: k = 't'
        if out and out[-1][0] == k and k != 'e': out[-1][1] += ch
        else: out.append([k, ch])
    return out
_ec = {}
def _emo(ch, size):
    k = (ch, size)
    if k not in _ec: _ec[k] = emoji_img(ch, size)
    return _ec[k]
def tlen(d, text, f):
    w = 0
    for k, r in runs(text):
        if k == 't': w += d.textlength(r, font=f)
        elif k == 'd': w += d.textlength(r, font=font(FD, int(f.size * 0.92)))
        else:
            e = _emo(r, int(f.size * 0.95)); w += (e.width + 6) if e is not None else 0
    return w
def dtext(d, xy, text, f, fill, im=None):
    x, y = xy
    for k, r in runs(text):
        if k == 't': d.text((x, y), r, font=f, fill=fill); x += d.textlength(r, font=f)
        elif k == 'd':
            fd = font(FD, int(f.size * 0.92)); d.text((x, y + f.size * 0.08), r, font=fd, fill=fill); x += d.textlength(r, font=fd)
        else:
            e = _emo(r, int(f.size * 0.95))
            if e is not None:
                if im is not None: im.paste(e, (int(x + 3), int(y + f.size * 0.12)), e)
                x += e.width + 6
    return x
_fc = {}
def font(p, s):
    k = (p, s)
    if k not in _fc: _fc[k] = ImageFont.truetype(p, s)
    return _fc[k]

def segs(text):
    """'pt {en} pt' -> [('pt',..),('en',..)]"""
    out = []
    for i, part in enumerate(re.split(r'[{}]', text)):
        part = part.strip()
        if not part: continue
        if not any(c.isalnum() for c in part):
            if out: out[-1] = (out[-1][0], out[-1][1] + part)
            continue
        out.append(('en' if i % 2 else 'pt', part))
    return out

def norm(s):
    s = unicodedata.normalize('NFD', s.lower())
    return ''.join(c for c in s if c.isalnum())

def mp3_to_np(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32)

async def speak(text):
    """Retorna (audio np, tokens[(t_ini, palavra, lang)])"""
    audio = []; toks = []; t = 0.0
    parts = segs(text)
    for j, (lang, s) in enumerate(parts):
        mp3, words = await synth(lang, s)
        a = mp3_to_np(mp3)
        # alinhar palavras do texto original com os tempos
        orig = s.split()
        k = 0
        times = [None] * len(orig)
        for (w0, w1, wt) in words:
            nw = norm(wt)
            if not nw: continue
            for kk in range(k, min(k + 4, len(orig))):
                if nw in norm(orig[kk]) or norm(orig[kk]) in nw and norm(orig[kk]):
                    if times[kk] is None: times[kk] = w0
                    k = kk + 1; break
        last = 0.0
        for i, w in enumerate(orig):
            tt = times[i] if times[i] is not None else last
            last = tt
            if not any(c.isalnum() for c in w) and toks:
                pt, pw, pl = toks[-1]; toks[-1] = (pt, pw + w, pl); continue
            toks.append((t + tt, w, lang))
        audio.append(a); t += len(a) / SR
        gap = np.zeros(int(SR * 0.12), np.float32); audio.append(gap); t += 0.12
    return (np.concatenate(audio) if audio else np.zeros(0, np.float32)), toks

def hexrgb(h): return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))

_bg = {}
def background(c1, c2):
    k = (c1, c2)
    if k not in _bg:
        a, b = np.array(hexrgb(c1), float), np.array(hexrgb(c2), float)
        y = np.linspace(0, 1, H)[:, None, None]
        arr = (a * (1 - y) + b * y).repeat(W, axis=1).astype(np.uint8)
        im = Image.fromarray(arr, 'RGB')
        d = ImageDraw.Draw(im, 'RGBA')
        for (x, yy, r) in [(140, 260, 220), (980, 820, 300), (90, 1500, 260), (1000, 1800, 200)]:
            d.ellipse([x - r, yy - r, x + r, yy + r], fill=(255, 255, 255, 18))
        _bg[k] = im
    return _bg[k].copy()

def emoji_img(s, size):
    im = Image.new('RGBA', (140 * max(1, len(s)) + 40, 150), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((10, 10), s, font=EMO, embedded_color=True)
    bb = im.getbbox()
    if not bb: return None
    im = im.crop(bb)
    sc = size / im.height
    return im.resize((max(1, int(im.width * sc)), size), Image.LANCZOS)

def wrap(d, text, f, maxw):
    lines = []; cur = ''
    for w in text.split():
        t = (cur + ' ' + w).strip()
        if tlen(d, t, f) <= maxw: cur = t
        else:
            if cur: lines.append(cur)
            cur = w
    if cur: lines.append(cur)
    return lines

def fit_lines(d, text, path, start, maxw, maxlines):
    s = start
    while s > 30:
        f = font(path, s); L = wrap(d, text, f, maxw)
        if len(L) <= maxlines: return f, L
        s -= 4
    f = font(path, 30); return f, wrap(d, text, f, maxw)

def center_text(d, y, lines, f, fill, lh):
    for ln in lines:
        w = tlen(d, ln, f); dtext(d, ((W - w) / 2, y), ln, f, fill, IM[0]); y += lh
    return y

def base_frame(cap, ci, ncap, sc, si, nsc, titulo):
    im = background(*cap['bg']); d = ImageDraw.Draw(im, 'RGBA'); IM[0] = im
    f = font(FB, 34)
    if os.environ.get('AULAS'): top = f'{titulo.upper()} {ci + 1} DE {ncap}'
    else: top = f'{titulo.upper()}  ·  {ci}/{ncap - 1}' if ci else titulo.upper()
    d.text((60, 70), top, font=f, fill=(255, 255, 255, 230))
    ic = emoji_img(cap['ic'], 52)
    if ic is not None: im.paste(ic, (60, 122), ic)
    dtext(d, (60 + (ic.width + 18 if ic is not None else 0), 118), cap['nm'], font(FB, 46), (255, 255, 255), im)
    # barra de progresso das cenas
    x0, x1, yb = 60, W - 60, 196
    d.rounded_rectangle([x0, yb, x1, yb + 12], 6, fill=(255, 255, 255, 60))
    p = (si + 1) / nsc
    d.rounded_rectangle([x0, yb, x0 + (x1 - x0) * p, yb + 12], 6, fill=(255, 214, 70))
    return im, d

def draw_card(im, d, sc, answer=None, think_n=None, rep_n=None):
    em = sc.get('em', '')
    ei = emoji_img(em, 250) if em else None
    if ei is not None:
        if ei.width > W - 120: ei = ei.resize((W - 120, int(ei.height * (W - 120) / ei.width)), Image.LANCZOS)
        im.paste(ei, ((W - ei.width) // 2, 290 + (250 - ei.height) // 2), ei)
    # cartão
    cx0, cy0, cx1 = 70, 600, W - 70
    fb, Lb = fit_lines(d, sc.get('big', ''), FB, 84, cx1 - cx0 - 80, 3)
    sub = sc.get('sub', '')
    fs, Ls = fit_lines(d, sub, FM, 50, cx1 - cx0 - 80, 2) if sub else (font(FM, 50), [])
    hb = len(Lb) * int(fb.size * 1.22); hs = len(Ls) * int(fs.size * 1.3)
    ch = 70 + hb + (24 + hs if Ls else 0) + 60
    d.rounded_rectangle([cx0 + 8, cy0 + 12, cx1 + 8, cy0 + ch + 12], 48, fill=(0, 0, 0, 50))
    d.rounded_rectangle([cx0, cy0, cx1, cy0 + ch], 48, fill=(255, 255, 255))
    y = center_text(d, cy0 + 60, Lb, fb, (27, 32, 60), int(fb.size * 1.22))
    if Ls: center_text(d, y + 24, Ls, fs, (95, 105, 130), int(fs.size * 1.3))
    yend = cy0 + ch
    if think_n is not None:
        f = font(FB, 64); t = f'🤔 Pense…'
        d.text(((W - d.textlength('Pense…', font=f)) / 2 + 30, yend + 50), 'Pense…', font=f, fill=(255, 255, 255))
        e = emoji_img('🤔', 70); im.paste(e, (int((W - d.textlength('Pense…', font=f)) / 2 - 70), yend + 52), e)
        r = 110; cxx, cyy = W // 2, yend + 290
        d.ellipse([cxx - r, cyy - r, cxx + r, cyy + r], fill=(255, 214, 70))
        f2 = font(FB, 140); s = str(think_n)
        d.text((cxx - d.textlength(s, font=f2) / 2, cyy - 105), s, font=f2, fill=(40, 30, 10))
    if rep_n is not None:
        f = font(FB, 60); t = 'Agora você! Repita'
        e = emoji_img('🗣️', 80); tw = d.textlength(t, font=f)
        x = int((W - tw - 100) / 2)
        d.rounded_rectangle([x - 40, yend + 40, x + tw + 140, yend + 170], 40, fill=(255, 214, 70))
        im.paste(e, (x, yend + 65), e); d.text((x + 100, yend + 68), t, font=f, fill=(40, 30, 10))
    if answer:
        fa, La = fit_lines(d, answer, FB, 76, W - 260, 2)
        ha = len(La) * int(fa.size * 1.25) + 80
        y0 = yend + 50
        d.rounded_rectangle([110, y0, W - 110, y0 + ha], 40, fill=(46, 170, 90))
        center_text(d, y0 + 40, La, fa, (255, 255, 255), int(fa.size * 1.25))
    return yend

def draw_caption(d, toks, cur):
    """Legenda palavra por palavra na parte de baixo."""
    if not toks: return
    f = font(FB, 58); fcur = font(FB, 58)
    maxw = W - 150; lh = 82
    # quebrar tokens em linhas
    lines = []; line = []; wcur = 0
    for i, (t, w, lang) in enumerate(toks):
        ww = tlen(d, w + ' ', f)
        if line and wcur + ww > maxw:
            lines.append(line); line = []; wcur = 0
        line.append(i); wcur += ww
    if line: lines.append(line)
    li = next((k for k, L in enumerate(lines) if cur in L), 0)
    st = max(0, min(li - 1, len(lines) - 4)); show = lines[st: st + 4]
    y0 = 1360
    d.rounded_rectangle([40, y0 - 40, W - 40, y0 + 4 * lh + 30], 40, fill=(0, 0, 0, 95))
    y = y0
    for L in show:
        tw = sum(tlen(d, toks[i][1] + ' ', f) for i in L)
        x = (W - tw) / 2
        for i in L:
            w, lang = toks[i][1], toks[i][2]
            if i == cur: col = (255, 214, 70)
            elif i < cur: col = (170, 225, 255) if lang == 'en' else (255, 255, 255)
            else: col = (255, 255, 255, 110) if lang == 'pt' else (170, 225, 255, 120)
            dtext(d, (x, y), w, fcur if i == cur else f, col, IM[0])
            x += tlen(d, w + ' ', f)
        y += lh

async def render_cap(cap, ci, ncap, outdir, titulo):
    work = f'{outdir}/_w{ci}'; os.makedirs(work, exist_ok=True)
    frames = []  # (png, dur)
    audio = []
    nsc = len(cap['sc']); fn = 0
    def emit(img, dur):
        nonlocal fn
        p = f'{work}/f{fn:05d}.png'; img.save(p, optimize=False, compress_level=1); fn += 1
        frames.append((p, dur))
    for si, sc in enumerate(cap['sc']):
        a, toks = await speak(sc['say'])
        dur_say = len(a) / SR
        lead = 0.35
        audio.append(np.zeros(int(SR * lead), np.float32)); audio.append(a)
        # estados por palavra
        times = [lead] + [lead + t for t, _, _ in toks]
        cuts = [0.0] + times[1:] + [lead + dur_say]
        # frame inicial sem palavra destacada
        im, d = base_frame(cap, ci, ncap, sc, si, nsc, titulo); draw_card(im, d, sc); draw_caption(d, toks, -1)
        emit(im, max(0.04, (toks[0][0] + lead) if toks else lead + dur_say))
        for k in range(len(toks)):
            t0 = lead + toks[k][0]; t1 = lead + toks[k + 1][0] if k + 1 < len(toks) else lead + dur_say
            if t1 - t0 < 0.02: continue
            im, d = base_frame(cap, ci, ncap, sc, si, nsc, titulo); draw_card(im, d, sc); draw_caption(d, toks, k)
            emit(im, t1 - t0)
        tail = 0.6
        if sc.get('rep'):
            im, d = base_frame(cap, ci, ncap, sc, si, nsc, titulo); draw_card(im, d, sc, rep_n=sc['rep'])
            emit(im, float(sc['rep'])); audio.append(np.zeros(int(SR * sc['rep']), np.float32))
        if sc.get('think'):
            for n in range(sc['think'], 0, -1):
                im, d = base_frame(cap, ci, ncap, sc, si, nsc, titulo); draw_card(im, d, sc, think_n=n)
                emit(im, 1.0)
            audio.append(np.zeros(int(SR * sc['think']), np.float32))
            a2, t2 = await speak(sc['asay'])
            d2 = len(a2) / SR
            audio.append(a2)
            im, d = base_frame(cap, ci, ncap, sc, si, nsc, titulo); draw_card(im, d, sc, answer=sc['ans']); draw_caption(d, t2, -1)
            emit(im, max(0.04, t2[0][0] if t2 else d2))
            for k in range(len(t2)):
                t0 = t2[k][0]; t1 = t2[k + 1][0] if k + 1 < len(t2) else d2
                if t1 - t0 < 0.02: continue
                im, d = base_frame(cap, ci, ncap, sc, si, nsc, titulo); draw_card(im, d, sc, answer=sc['ans']); draw_caption(d, t2, k)
                emit(im, t1 - t0)
            tail = 1.0
        # pausa final mostrando a cena completa
        im, d = base_frame(cap, ci, ncap, sc, si, nsc, titulo)
        draw_card(im, d, sc, answer=sc.get('ans') if sc.get('think') else None)
        emit(im, tail); audio.append(np.zeros(int(SR * tail), np.float32))
    # ajustar soma das durações dos frames ao áudio
    A = np.concatenate(audio)
    total_a = len(A) / SR; total_f = sum(dd for _, dd in frames)
    p, dd = frames[-1]; frames[-1] = (p, max(0.05, dd + (total_a - total_f)))
    wav = f'{work}/a.wav'
    pcm = np.clip(A, -32768, 32767).astype(np.int16)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', '-', wav], input=pcm.tobytes(), check=True)
    lst = f'{work}/list.txt'
    with open(lst, 'w') as f:
        for p, dd in frames: f.write(f"file '{p}'\nduration {dd:.4f}\n")
        f.write(f"file '{frames[-1][0]}'\n")
    out = f"{outdir}/{os.environ.get('PREFIX', 'p')}{ci}.mp4"
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-i', wav,
                    '-vf', 'fps=25,format=yuv420p', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '24', '-tune', 'stillimage',
                    '-c:a', 'aac', '-b:a', '96k', '-ar', '44100', '-movflags', '+faststart', '-shortest', out], check=True)
    for p, _ in frames: os.remove(p)
    return out, total_a

async def main():
    mod = importlib.import_module(sys.argv[1]); outdir = sys.argv[2]
    titulo = sys.argv[3] if len(sys.argv) > 3 else 'Resumão'
    caps = mod.CAPS
    a = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    b = int(sys.argv[5]) if len(sys.argv) > 5 else len(caps) - 1
    os.makedirs(outdir, exist_ok=True)
    for ci in range(a, b + 1):
        out, dur = await render_cap(caps[ci], ci, len(caps), outdir, titulo)
        print(f'{out}  {int(dur // 60)}:{int(dur % 60):02d}  {os.path.getsize(out) / 1e6:.1f} MB', flush=True)

asyncio.run(main())
