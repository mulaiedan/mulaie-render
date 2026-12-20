#!/usr/bin/env python3
"""Render batch stok TikTok @mulaiedan0 di GitHub Actions.
Visual orisinal PIL, VO Supertonic F2 lang=id (persis ritme 20 produksi muse-chat-3;
edge-tts/gTTS dinilai Disa robotic dan tidak lulus, jadi tidak dipakai), musik orisinal disintesis skrip ini
(bukan stok pihak ketiga) sehingga aman di repo publik.
Pakai: python3 produce_stok.py --start 0 --count 6 --out out
Indeks global 0..89: hari = idx//3, slot = idx%3 (0 demo 11.00, 1 A/B 18.00, 2 showcase 20.00).
Periode stok 24 Des 2026 + hari.
"""
import argparse, datetime, json, math, os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from katalog import DEMO, AB, SHOW

W, H = 1080, 1920
START_DATE = datetime.date(2026, 12, 24)
PALETTES = [((16,83,45),(245,158,11),(254,243,199)),((12,74,110),(56,189,248),(224,242,254)),
((127,29,29),(248,113,113),(254,226,226)),((76,29,149),(167,139,250),(237,233,254)),
((19,78,74),(45,212,191),(204,251,241)),((124,45,18),(251,146,60),(255,237,213)),
((30,58,138),(96,165,250),(219,234,254)),((80,7,36),(244,114,182),(252,231,243))]
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
def font(sz, bold=True): return ImageFont.truetype(FONT_B if bold else FONT_R, sz)
def wrap(d, text, f, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines
def center(d, text, y, f, fill, maxw=940, lh=1.12):
    for ln in wrap(d, text, f, maxw):
        d.text(((W - d.textlength(ln, font=f)) / 2, y), ln, font=f, fill=fill)
        y += f.size * lh
    return y
def bg(pal, variant):
    img = Image.new("RGB", (W, H), pal[2]); d = ImageDraw.Draw(img, "RGBA")
    for i in range(H):
        t = i / H
        c = tuple(int(pal[2][k] + (pal[1][k] - pal[2][k]) * t * 0.35) for k in range(3))
        d.line([(0, i), (W, i)], fill=c)
    for i in range(7):
        x = (variant * 173 + i * 211) % W; y = (variant * 97 + i * 337) % H; r = 60 + (i * 37) % 130
        d.ellipse([x-r, y-r, x+r, y+r], fill=pal[1] + (36,))
    d.rectangle([0, H-150, W, H], fill=pal[0])
    return img, d
def header(d, pal, seri, slot_label):
    d.rounded_rectangle([48, 44, 560, 118], 36, fill=pal[0])
    d.text((78, 60), seri, font=font(38), fill=(255,255,255))
    d.rounded_rectangle([640, 44, 1032, 118], 36, fill=(255,255,255))
    t = slot_label; d.text(((640+1032-d.textlength(t, font=font(38)))/2, 60), t, font=font(38), fill=pal[0])
    d.text((54, H-112), "mulaie | Template UMKM", font=font(42), fill=(255,255,255))
def visual(d, pal, subject, kind, cx=540, cy=900, scale=1.0, accent=None):
    accent = accent or pal[1]; w, h = int(680*scale), int(820*scale)
    x0, y0, x1, y1 = cx-w//2, cy-h//2, cx+w//2, cy+h//2
    d.rounded_rectangle([x0+18, y0+24, x1+18, y1+24], 48, fill=(0,0,0,60))
    if kind == 0:  # poster
        d.rounded_rectangle([x0, y0, x1, y1], 36, fill=(255,255,255), outline=pal[0], width=10)
        d.rectangle([x0, y0, x1, y0+int(190*scale)], fill=accent)
        center(d, subject, y0+int(300*scale), font(int(76*scale)), pal[0], w-90)
        for i in range(3):
            yy = y0+int((560+i*80)*scale); d.rounded_rectangle([x0+70, yy, x1-70-(i*60), yy+34], 17, fill=pal[1])
    elif kind == 1:  # toples/botol berlabel
        d.rounded_rectangle([cx-int(240*scale), y0, cx+int(240*scale), y0+int(110*scale)], 28, fill=pal[0])
        d.rounded_rectangle([x0+40, y0+int(110*scale), x1-40, y1], 70, fill=(255,251,235), outline=pal[0], width=10)
        for i in range(14):
            xx = x0+110+(i*97) % (w-220); yy = y0+int(190*scale)+(i*131) % int(520*scale)
            d.ellipse([xx, yy, xx+72, yy+56], fill=(217,164,65))
        ly0, ly1 = cy-int(120*scale), cy+int(190*scale)
        d.rounded_rectangle([x0+90, ly0, x1-90, ly1], 30, fill=accent)
        center(d, subject, ly0+34, font(int(58*scale)), (255,255,255), w-230)
    elif kind == 2:  # kartu
        d.rounded_rectangle([x0-40, cy-int(300*scale), x1+40, cy+int(300*scale)], 44, fill=(255,255,255), outline=pal[0], width=10)
        d.ellipse([cx-90, cy-int(240*scale), cx+90, cy-int(60*scale)], fill=accent)
        d.text((cx-34, cy-int(205*scale)), "✓", font=font(110), fill=(255,255,255))
        center(d, subject, cy-int(10*scale), font(int(64*scale)), pal[0], w-40)
        d.rounded_rectangle([cx-190, cy+int(190*scale), cx+190, cy+int(252*scale)], 31, fill=pal[1])
    else:  # stiker bintang
        pts = []
        for i in range(24):
            ang = math.pi*i/12; r = (400 if i % 2 == 0 else 315) * scale
            pts.append((cx + r*math.cos(ang), cy + r*math.sin(ang)))
        d.polygon(pts, fill=accent, outline=(255,255,255))
        center(d, subject, cy-int(120*scale), font(int(66*scale)), (255,255,255), int(560*scale))
def scene(pal, variant, seri, slot_label, big, sub, kind, subject, badge=None, sticker=None, progress=None):
    img, d = bg(pal, variant); header(d, pal, seri, slot_label)
    if progress:  # bar kemajuan adegan: penonton tahu video berjalan ke mana
        cur, tot = progress; bw = (W - 96 - (tot - 1) * 10) / tot
        for i in range(tot):
            x0 = 48 + i * (bw + 10)
            d.rounded_rectangle([x0, 134, x0 + bw, 150], 8,
                                fill=pal[0] if i < cur else (255, 255, 255, 170))
    y = center(d, big.upper(), 170, font(84), pal[0])
    visual(d, pal, subject, kind, cy=1010)
    if badge and not sticker:  # stiker menggantikan badge agar tidak bertumpuk
        d.rounded_rectangle([240, 1460, 840, 1560], 50, fill=pal[0])
        center(d, badge, 1484, font(52), (255,255,255), 560)
    if sticker:  # stiker gaya polling/ajakan, miring sedikit seperti stiker TikTok
        lay = Image.new("RGBA", (760, 120), (0,0,0,0)); ld = ImageDraw.Draw(lay)
        tw = ld.textlength(sticker, font=font(46)); pw = min(740, tw + 90)
        ld.rounded_rectangle([(760-pw)/2, 14, (760+pw)/2, 106], 46, fill=(255,255,255,245), outline=pal[0], width=6)
        ld.text(((760-tw)/2, 32), sticker, font=font(46), fill=pal[0])
        img.paste(lay.rotate(3, expand=True, resample=Image.BICUBIC), (160, 1400),
                  lay.rotate(3, expand=True, resample=Image.BICUBIC))
    center(d, sub, 1610, font(52, False), (31,41,55), 920)
    return img
def scenes_for(idx):
    day, slot = idx // 3, idx % 3
    entry = [DEMO, AB, SHOW][slot][day]
    kw, subject, p1, p2, p3, q = entry
    pal = PALETTES[(day + slot*3) % len(PALETTES)]
    seri = f"STOK #{idx+1:02d}"; kind = (day + slot) % 4
    date = START_DATE + datetime.timedelta(days=day)
    if slot == 0:
        label = "11.00 • DEMO"
        specs = [(kw + "?", "sudah rapi belum? jawabannya di akhir", "?", "CEK PUNYAMU"),
                 ("sebelum: polos", "pelanggan harus menebak sendiri", "SEBELUM", None),
                 ("sesudah: jelas", p1, "SESUDAH", "BEDA BANGET KAN?"),
                 ("detail yang bekerja", p2, None, None),
                 ("jangan lupa ini", p3, None, "KETUK SIMPAN"),
                 ("jadi, sudah rapi belum?", "kalau belum, mulai dari contoh ini", None, "TULIS DI KOMENTAR"),
                 ("simpan contoh ini", q, "SIMPAN", "SIMPAN BUAT NANTI")]
        vo = (f"Coba cek {kw} jualanmu, sudah rapi belum? Tunggu sampai akhir, lalu bandingkan. "
              f"Pastikan {p1}, tambahkan {p2}, dan jangan lupa {p3}. "
              f"Menurutmu bagian mana yang paling penting? Tulis di komentar, lalu simpan contoh ini.")
        caption = f"{kw} — {p1}, {p2}, dan {p3}. {q} Simpan contoh ini buat jualan berikutnya. #umkm #templatecanva #idekonten"
    elif slot == 1:
        label = "18.00 • PILIH A/B"
        specs = [(kw + ": A atau B?", "pilih dulu sebelum jawabannya dibuka", "A  vs  B", "PILIH A ATAU B?"),
                 ("pilihan A", p1, "A", None),
                 ("pilihan B", p2, "B", None),
                 ("3... 2... 1...", "sudah pilih? tahan jawabanmu", "?", "TEBAK DULU"),
                 ("jawabannya: B", p3, "✓ B", "TEBAKANMU BENAR?"),
                 ("kamu tim A atau B?", q, "SIMPAN", "TULIS DI KOMENTAR")]
        vo = (f"{kw.capitalize()}, pilih A atau B? Pilihan A {p1}. Pilihan B {p2}. "
              f"Tahan dulu, tebak mana yang lebih cepat dipahami pelanggan. Sudah? Jawabannya B, karena {p3}. "
              f"Kamu tim A atau tim B? Tulis di komentar ya.")
        caption = f"{kw} — A {p1}, B {p2}. Hasilnya {p3}. {q} Bagikan ke teman yang lagi bikin desain jualan. #umkm #canva #idekonten"
    else:
        label = "20.00 • SHOWCASE"
        specs = [(kw, "tiga contoh, pilih favoritmu", None, "PILIH FAVORITMU"),
                 ("nomor 1", p1, "1", None), ("nomor 2", p2, "2", None), ("nomor 3", p3, "3", "SUDAH PILIH?"),
                 ("satu gaya, tiga kebutuhan", "warna konsisten, isi berbeda", None, None),
                 ("nomor berapa pilihanmu?", "yang paling dekat dengan jualanmu", None, "TULIS NOMORNYA"),
                 ("simpan buat nanti", q, "SIMPAN", "SIMPAN + BAGIKAN")]
        vo = (f"Tiga contoh {kw}, pilih favoritmu. Nomor satu {p1}. Nomor dua {p2}. Nomor tiga {p3}. "
              f"Pakai satu gaya yang konsisten supaya tokomu mudah dikenali. "
              f"Nomor berapa yang paling kepakai buat tokomu? Tulis nomornya di komentar, lalu simpan video ini.")
        caption = f"{kw}: 1) {p1}, 2) {p2}, 3) {p3}. {q} Simpan buat persiapan jualan berikutnya. #umkm #templatecanva #mockupkaos"
    imgs = []
    for i, (big, sub, badge, sticker) in enumerate(specs):
        k = kind if i not in (1, 2, 3) or slot != 2 else (kind + i) % 4
        subj = subject if slot != 2 or i == 0 else [p1, p2, p3][i-1].upper() if i in (1,2,3) else subject
        imgs.append(scene(pal, idx + i, seri, label, big, sub, k, subj, badge,
                          sticker=sticker, progress=(i + 1, len(specs))))
    return dict(idx=idx, day=day, slot=slot, date=date.isoformat(), keyword=kw,
                title=kw.capitalize(), vo=vo, caption=caption, imgs=imgs)
_TTS = None
def tts(text, path):
    """VO WAJIB Supertonic F2 persis ritme 20 video 3 (penilaian Disa 20 Des 2026:
    edge-tts/gTTS robotic, tidak lulus). Tanpa cadangan robotic: gagal = run gagal jelas."""
    global _TTS
    from supertonic import TTS
    if _TTS is None:
        _TTS = TTS(auto_download=True)
    style = _TTS.get_voice_style(voice_name="F2")
    wav, duration = _TTS.synthesize(text, voice_style=style, lang="id",
                                    speed=0.95, silence_duration=0.15)
    _TTS.save_audio(wav, path)
    if not os.path.exists(path) or os.path.getsize(path) < 10000:
        raise RuntimeError("VO Supertonic F2 menghasilkan berkas kosong/kecil")
    dur = float(duration[0]) if hasattr(duration, "__len__") else float(duration)
    print(f"VO Supertonic F2 ok, durasi sintesis {dur:.2f} dtk", flush=True)
def dur_of(path):
    r = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",path],
                       capture_output=True, text=True); return float(r.stdout.strip())
def music(path, seconds, seed):
    """Musik latar orisinal lembut (penilaian Disa 20 Des 2026: musik lama akor sine
    berkelanjutan mengganggu). Nada petik piano-like: harmonik meluruh eksponensial,
    melodi pentatonik jarang, akor petik sangat pelan tiap 4 detik, lowpass satu kutub.
    Tidak ada nada sine murni berkelanjutan; level rendah agar VO selalu di depan."""
    import random
    rng = random.Random(1000 + seed)
    sr = 48000; n = int(sr * seconds); out = np.zeros(n)
    roots = [196.0, 220.0, 174.61, 164.81]  # G3 A3 F3 E3, bergeser per video
    root = roots[seed % 4]
    scale = [1.0, 9/8, 5/4, 3/2, 5/3, 2.0, 9/4]  # pentatonik mayor
    def pluck(freq, start, amp, decay=2.4, dur=2.2):
        s0 = int(start * sr); e0 = min(n, s0 + int(dur * sr))
        if s0 >= e0: return
        tt = np.arange(e0 - s0) / sr
        tone = (np.sin(2*np.pi*freq*tt) * np.exp(-tt*decay)
                + 0.32*np.sin(4*np.pi*freq*tt) * np.exp(-tt*decay*1.9)
                + 0.10*np.sin(6*np.pi*freq*tt) * np.exp(-tt*decay*3.1))
        attack = np.minimum(1.0, tt * 90)  # serangan 11 ms, tidak menusuk
        out[s0:e0] += amp * tone * attack
    # akor petik hangat sangat pelan tiap 4 detik (root + kwint + oktaf, meluruh)
    t = 0.4
    while t < seconds:
        for m, a in [(0.5, 0.16), (0.75, 0.10), (1.0, 0.08)]:
            pluck(root * m, t, a, decay=1.15, dur=3.6)
        t += 4.0
    # melodi jarang: ketuk 0,8 dtk, peluang bunyi 55%, langkah kecil di tangga nada
    step = rng.randrange(len(scale)); t = 0.8
    while t < seconds - 0.6:
        if rng.random() < 0.55:
            step = max(0, min(len(scale) - 1, step + rng.choice([-2, -1, -1, 0, 1, 1, 2])))
            pluck(root * 2 * scale[step], t, 0.20, decay=2.6)
        t += 0.8
    # lowpass satu kutub ~2,8 kHz: buang kesan tajam/digital
    alpha = 1 - math.exp(-2 * math.pi * 2800 / sr)
    y = np.empty_like(out); acc = 0.0
    for i in range(n):
        acc += alpha * (out[i] - acc); y[i] = acc
    peak = np.max(np.abs(y)) or 1.0
    y *= 0.20 / peak  # puncak musik -14 dBFS sebelum ducking; jauh di bawah VO
    fade = int(0.8 * sr)
    y[:fade] *= np.linspace(0, 1, fade); y[-fade:] *= np.linspace(1, 0, fade)
    stereo = np.stack([y, y * 0.97], axis=1)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((stereo * 32767).astype(np.int16).tobytes())
def render_one(idx, outdir):
    meta = scenes_for(idx); os.makedirs(outdir, exist_ok=True)
    slug = meta["keyword"].replace(" ", "-")
    name = f"{meta['date']}-stok{idx+1:02d}-{['demo','ab','showcase'][meta['slot']]}-{slug}.mp4"
    work = os.path.join(outdir, f"work{idx}"); os.makedirs(work, exist_ok=True)
    voice = "supertonic-F2-id-speed0.95"
    vo_mp3 = os.path.join(work, "vo.wav"); tts(meta["vo"], vo_mp3)
    vo_dur = dur_of(vo_mp3); total = max(15.0, min(25.0, vo_dur + 2.2))
    n = len(meta["imgs"]); seg = total/n
    clips = []
    for i, img in enumerate(meta["imgs"]):
        p = os.path.join(work, f"s{i}.png"); img.save(p)
        c = os.path.join(work, f"c{i}.mp4"); clips.append(c)
        zoom = "min(zoom+0.0012,1.09)" if i % 2 == 0 else "max(1.09-0.0012*on,1.0)"
        subprocess.run(["ffmpeg","-y","-v","error","-loop","1","-i",p,
            "-vf",f"scale=1620:2880,zoompan=z='{zoom}':d={int(seg*30)}:s=1080x1920:fps=30",
            "-t",str(seg),"-c:v","libx264","-pix_fmt","yuv420p","-r","30",c], check=True)
    lst = os.path.join(work, "list.txt")
    open(lst, "w").write("".join(f"file '{os.path.abspath(c)}'\n" for c in clips))
    silent = os.path.join(work, "silent.mp4")
    subprocess.run(["ffmpeg","-y","-v","error","-f","concat","-safe","0","-i",lst,"-c","copy",silent], check=True)
    mus = os.path.join(work, "music.wav"); music(mus, total, idx)
    final = os.path.join(outdir, name)
    filt = (f"[1:a]adelay=600|600,apad,atrim=0:{total},asplit=2[vo][vosc];"
            f"[2:a]volume=0.55,afade=t=in:d=0.8,afade=t=out:st={total-1.4}:d=1.4[mus0];"
            f"[mus0][vosc]sidechaincompress=threshold=0.015:ratio=9:attack=8:release=320[mus];"
            f"[vo][mus]amix=inputs=2:duration=first:dropout_transition=0,"
            f"loudnorm=I=-14.5:TP=-1.5:LRA=11[a]")
    subprocess.run(["ffmpeg","-y","-v","error","-i",silent,"-i",vo_mp3,"-i",mus,
        "-filter_complex",filt,"-map","0:v","-map","[a]","-t",str(total),
        "-c:v","copy","-c:a","aac","-b:a","160k","-ar","48000",final], check=True)
    meta_out = {k: meta[k] for k in ("idx","day","slot","date","keyword","title","vo","caption")}
    meta_out.update(file=name, duration=round(dur_of(final),2), voice=voice,
                    music="petik piano-like orisinal lembut + ducking VO, disintesis produce_stok.py (milik kantor, aman publik)")
    return meta_out
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--count", type=int, default=6); ap.add_argument("--out", default="out")
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True); results = []
    for idx in range(a.start, min(90, a.start+a.count)):
        print(f"render {idx+1}/90", flush=True); results.append(render_one(idx, a.out))
    json.dump(results, open(os.path.join(a.out, "manifest.json"), "w"), ensure_ascii=False, indent=2)
    with open(os.path.join(a.out, "caption.md"), "w") as f:
        for r in results: f.write(f"## {r['date']} slot {['11.00','18.00','20.00'][r['slot']]} — {r['title']}\n{r['caption']}\n\n")
    print(json.dumps(results, ensure_ascii=False))
if __name__ == "__main__": main()
