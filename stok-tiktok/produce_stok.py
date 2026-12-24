#!/usr/bin/env python3
"""Render batch stok TikTok @mulaiedan0 di GitHub Actions.
Visual orisinal PIL, VO Gemini 3.8 Flash TTS voice Charon (dipilih Disa 20 Des 2026
19.02 WIB sesudah mendengar contoh AI Studio; edge-tts/gTTS/VoxCPM2/Kokoro/Supertonic
dinilai robotic atau pengucapannya meleset, jadi tidak dipakai).
Format riset referensi 20 Des 2026 (persetujuan Disa 18.06 WIB): TANPA musik latar
(voice-first, hanya klik UI halus + jeda hening sebelum pertanyaan kunci), gerbang
kata kunci komentar besar di frame pertama + kartu akhir ditukar tautan template
gratis blog Mulaie, A/B berdampingan sejak frame 1 dengan taruhan hasil usaha.
Pakai: python3 produce_stok.py --start 0 --count 6 --out out
Indeks global 0..89: hari = idx//3, slot = idx%3 (0 demo 11.00, 1 A/B 18.00, 2 showcase 20.00).
Periode stok 24 Des 2026 + hari.
"""
import argparse, base64, datetime, json, math, os, re, shutil, subprocess, sys, time, urllib.error, urllib.request, wave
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
def center_at(d, text, cx, y, f, fill, maxw=940, lh=1.12):
    for ln in wrap(d, text, f, maxw):
        d.text((cx - d.textlength(ln, font=f) / 2, y), ln, font=f, fill=fill)
        y += f.size * lh
    return y
def fit_font(d, text, maxw, size, bold=True, min_size=30):
    """Font terbesar <= size agar teks muat SATU baris dalam maxw.
    Perbaikan QC 24 Des 2026: "KOMEN 'KALENDER'" font 92 lebarnya 1016 > 860
    sehingga membungkus 2 baris, baris kedua keluar kotak banner dan menimpa
    subtitle (batch 60 idx61/64/65, stok04). Banner/kartu akhir tidak boleh
    membungkus: kecilkan font, bukan biarkan meluber."""
    while size > min_size and d.textlength(text, font=font(size, bold)) > maxw:
        size -= 2
    return font(size, bold)
def keyword_banner(d, pal, keyword, y0=1420, y1=1590):
    """Banner kata kunci satu baris di zona aman bawah; subtitle mulai >=1610."""
    d.rounded_rectangle([90, y0, 990, y1], 60, fill=pal[0], outline=(255,255,255), width=8)
    teks = f"KOMEN '{keyword}'"
    f = fit_font(d, teks, 840, 92)
    d.text(((W - d.textlength(teks, font=f)) / 2, (y0 + y1 - f.size) / 2 - 4),
           teks, font=f, fill=(255,255,255))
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
    t = slot_label; f = fit_font(d, t, 360, 38)
    d.text(((640+1032-d.textlength(t, font=f))/2, 81 - f.size/2), t, font=f, fill=pal[0])
    d.text((54, H-112), "mulaie | Template UMKM", font=font(42), fill=(255,255,255))
def visual(d, pal, subject, kind, cx=540, cy=900, scale=1.0, accent=None):
    accent = accent or pal[1]; w, h = int(680*scale), int(820*scale)
    x0, y0, x1, y1 = cx-w//2, cy-h//2, cx+w//2, cy+h//2
    d.rounded_rectangle([x0+18, y0+24, x1+18, y1+24], 48, fill=(0,0,0,60))
    if kind == 0:  # poster
        d.rounded_rectangle([x0, y0, x1, y1], 36, fill=(255,255,255), outline=pal[0], width=10)
        d.rectangle([x0, y0, x1, y0+int(190*scale)], fill=accent)
        center_at(d, subject, cx, y0+int(300*scale), font(int(76*scale)), pal[0], w-90)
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
        center_at(d, subject, cx, ly0+34, font(int(58*scale)), (255,255,255), w-230)
    elif kind == 2:  # kartu
        d.rounded_rectangle([x0-40, cy-int(300*scale), x1+40, cy+int(300*scale)], 44, fill=(255,255,255), outline=pal[0], width=10)
        d.ellipse([cx-90, cy-int(240*scale), cx+90, cy-int(60*scale)], fill=accent)
        d.text((cx-34, cy-int(205*scale)), "✓", font=font(110), fill=(255,255,255))
        center_at(d, subject, cx, cy-int(10*scale), font(int(64*scale)), pal[0], w-40)
        d.rounded_rectangle([cx-190, cy+int(190*scale), cx+190, cy+int(252*scale)], 31, fill=pal[1])
    else:  # stiker bintang
        pts = []
        for i in range(24):
            ang = math.pi*i/12; r = (400 if i % 2 == 0 else 315) * scale
            pts.append((cx + r*math.cos(ang), cy + r*math.sin(ang)))
        d.polygon(pts, fill=accent, outline=(255,255,255))
        center_at(d, subject, cx, cy-int(120*scale), font(int(66*scale)), (255,255,255), int(560*scale))
def scene(pal, variant, seri, slot_label, big, sub, kind, subject, badge=None, keyword=None, progress=None):
    img, d = bg(pal, variant); header(d, pal, seri, slot_label)
    if progress:  # bar kemajuan adegan: penonton tahu video berjalan ke mana
        cur, tot = progress; bw = (W - 96 - (tot - 1) * 10) / tot
        for i in range(tot):
            x0 = 48 + i * (bw + 10)
            d.rounded_rectangle([x0, 134, x0 + bw, 150], 8,
                                fill=pal[0] if i < cur else (255, 255, 255, 170))
    y = center(d, big.upper(), 170, font(84), pal[0])
    visual(d, pal, subject, kind, cy=1010)
    if badge and not keyword:
        d.rounded_rectangle([240, 1460, 840, 1560], 50, fill=pal[0])
        center(d, badge, 1484, font(52), (255,255,255), 560)
    if keyword:  # gerbang kata kunci BESAR (riset: ajakan kecil = 2 komentar, besar = 151)
        keyword_banner(d, pal, keyword)
    center(d, sub, 1620, font(52, False), (31,41,55), 920)
    return img

BLOG_URL = "https://www.lupan.web.id/"
# Artikel pasangan ada di katalog.py per topik (nama + URL terverifikasi/None).
def keyword_for(kw, day):
    k = kw.lower()
    if "kalender" in k: return "KALENDER"
    if "imsakiyah" in k or "ramadan" in k or "berbuka" in k: return "RAMADAN"
    if "mockup" in k: return "MOCKUP"
    if "amplop" in k: return "AMPLOP"
    if "lebaran" in k or "hampers" in k: return "LEBARAN"
    return ["MAU", "TEMPLATE", "UMKM"][day % 3]
def chip(d, cx, y, text, pal, fill=None):
    f = font(36); lines = wrap(d, text, f, 430)
    pw = min(500, max(d.textlength(ln, font=f) for ln in lines) + 52)
    ph = 30 + len(lines) * 44
    d.rounded_rectangle([cx-pw/2, y, cx+pw/2, y+ph], 36, fill=fill or (255,255,255), outline=pal[0], width=5)
    center_at(d, text, cx, y+14, f, pal[0], 430)
def scene_ab_split(pal, variant, seri, label, kw, p1, p2, kind, subject, keyword, progress):
    """Frame 1 A/B: dua pilihan BERDAMPINGAN berlabel sifat + taruhan + kata kunci besar."""
    img, d = bg(pal, variant); header(d, pal, seri, label)
    cur, tot = progress; bw = (W - 96 - (tot - 1) * 10) / tot
    for i in range(tot):
        x0 = 48 + i * (bw + 10)
        d.rounded_rectangle([x0, 134, x0 + bw, 150], 8, fill=pal[0] if i < cur else (255,255,255,170))
    # Judul panjang membungkus >3 baris dan dulu menimpa subjudul tetap di 420
    # (idx61). Kecilkan judul sampai <=3 baris, subjudul mengikuti akhir judul.
    judul = (kw + ": A ATAU B?").upper(); fjudul = font(80)
    while fjudul.size > 52 and len(wrap(d, judul, fjudul, 940)) > 3:
        fjudul = font(fjudul.size - 4)
    y = center(d, judul, 170, fjudul, pal[0])
    center(d, "yang mana bikin pembeli berhenti scroll?", max(420, y + 8), font(50, False), (31,41,55), 940)
    visual(d, pal, subject, kind, cx=272, cy=960, scale=0.62)
    visual(d, pal, subject, kind, cx=808, cy=960, scale=0.62, accent=pal[0])
    for cx, lab in [(272, "A"), (808, "B")]:
        d.ellipse([cx-62, 560, cx+62, 684], fill=pal[0], outline=(255,255,255), width=6)
        d.text((cx-d.textlength(lab, font=font(76))/2, 580), lab, font=font(76), fill=(255,255,255))
    chip(d, 272, 1280, p1, pal); chip(d, 808, 1280, p2, pal)
    keyword_banner(d, pal, keyword)
    center(d, "tebak dulu, jawabannya dibuka di video ini", 1620, font(48, False), (31,41,55), 920)
    return img
def endcard(pal, variant, seri, label, keyword, progress, extra=None):
    img, d = bg(pal, variant); header(d, pal, seri, label)
    cur, tot = progress; bw = (W - 96 - (tot - 1) * 10) / tot
    for i in range(tot):
        x0 = 48 + i * (bw + 10)
        d.rounded_rectangle([x0, 134, x0 + bw, 150], 8, fill=pal[0] if i < cur else (255,255,255,170))
    center(d, "MAU TEMPLATENYA?", 300, font(88), pal[0])
    # Kata kunci panjang ('KALENDER' font 150 = 990px) dulu meluber keluar
    # kotak 560-860 dan menimpa teks di bawahnya. Font menyesuaikan lebar
    # kotak dan kotak ditinggikan; teks berikut mulai di bawah kotak.
    d.rounded_rectangle([60, 540, 1020, 900], 70, fill=pal[0], outline=(255,255,255), width=10)
    center(d, "KOMEN", 585, font(72), (255,255,255), 900)
    teks = f"'{keyword}'"; fkw = fit_font(d, teks, 880, 150)
    d.text(((W - d.textlength(teks, font=fkw)) / 2, 720 - fkw.size / 2),
           teks, font=fkw, fill=(255,255,255))
    y = center(d, "kukirim tautan template gratisnya", 950, font(58), (31,41,55), 940)
    y = center(d, "tautannya kupin di komentar", y + 16, font(50, False), (31,41,55), 940)
    if extra: center(d, extra, y + 44, font(56), pal[0], 940)
    center(d, "simpan + bagikan ke teman UMKM", 1420, font(52), pal[0], 940)
    return img
def scenes_for(idx):
    day, slot = idx // 3, idx % 3
    entry = [DEMO, AB, SHOW][slot][day]
    kw, subject, p1, p2, p3, q, artikel_nama, artikel_url_entry = entry
    pal = PALETTES[(day + slot*3) % len(PALETTES)]
    seri = f"STOK #{idx+1:02d}"; kind = (day + slot) % 4
    date = START_DATE + datetime.timedelta(days=day)
    keyword = keyword_for(kw, day)
    artikel_url = artikel_url_entry or BLOG_URL
    pin = (f"Komen '{keyword}' dan unduh template gratisnya di sini: {artikel_url} "
           f"({artikel_nama} di web Mulaie)")
    if slot == 0:
        label = "11.00 \u2022 DEMO"
        specs = [(kw + "?", "sudah rapi belum? jawabannya di akhir", "?", True),
                 ("sebelum: polos", "pelanggan harus menebak sendiri", "SEBELUM", False),
                 ("sesudah: jelas", p1, "SESUDAH", False),
                 ("detail yang bekerja", p2, None, False),
                 ("jangan lupa ini", p3, None, False),
                 ("jadi, sudah rapi belum?", "kalau belum, mulai dari contoh ini", None, False)]
        vo_main = (f"{kw.capitalize()}, sudah rapi belum? Pastikan {p1}, "
                   f"tambahkan {p2}, jangan lupa {p3}.")
        caption = (f"{kw} \u2014 {p1}, {p2}, dan {p3}. {q} Komen '{keyword}' atau langsung unduh gratis "
                   f"di web Mulaie: {artikel_url} #umkm #templatecanva #idekonten")
        extra_end = None
    elif slot == 1:
        label = "18.00 \u2022 PILIH A/B"
        specs = [None,  # frame 1 = A/B berdampingan (scene_ab_split)
                 ("3... 2... 1...", "sudah pilih? tahan jawabanmu", "?", False),
                 ("jawabannya: B", p3, "\u2713 B", False),
                 ("skor tebakanmu?", "benar = 1 dari 1. tulis skormu!", "SKOR", False)]
        # A/B wajib 12-18 dtk (riset): naskah pendek, skor ditanya di layar/kaption
        vo_main = (f"{kw.capitalize()}, A atau B? A {p1}. B {p2}. "
                   f"Tebak dulu! Jawabannya B, karena {p3}.")
        caption = (f"{kw} \u2014 A {p1}, B {p2}. Hasilnya {p3}. {q} Komen '{keyword}' atau langsung unduh "
                   f"gratis di web Mulaie: {artikel_url} #umkm #canva #idekonten")
        extra_end = "tulis skormu di komentar"
    else:
        label = "20.00 \u2022 SHOWCASE"
        specs = [(kw, "tiga contoh, pilih favoritmu", None, True),
                 ("nomor 1", p1, "1", False), ("nomor 2", p2, "2", False), ("nomor 3", p3, "3", False),
                 ("nomor berapa pilihanmu?", "yang paling dekat dengan jualanmu", None, False)]
        vo_main = (f"Tiga contoh {kw}. Satu, {p1}. Dua, {p2}. Tiga, {p3}. "
                   f"Nomor berapa pilihanmu?")
        caption = (f"{kw}: 1) {p1}, 2) {p2}, 3) {p3}. {q} Komen '{keyword}' atau langsung unduh gratis "
                   f"di web Mulaie: {artikel_url} #umkm #templatecanva #mockupkaos")
        extra_end = "tulis nomor favoritmu"
    # Penutup wajib aturan Disa 21 Des 2026: ajakan kunjungi web + unduh.
    # Domain ditulis fonetis agar Charon membacanya jelas.
    # Ringkas (21 Des): penutup lama membuat 2/6 video >25 dtk. Target total
    # naskah <=44 kata agar durasi <=24 dtk pada laju Charon ~2,2 kata/dtk.
    vo_close = f"Komen {keyword}, atau unduh gratis di lupan titik web titik id."
    total_scenes = len(specs) + 1  # + kartu akhir kata kunci
    imgs = []
    for i, spec in enumerate(specs):
        if spec is None:
            imgs.append(scene_ab_split(pal, idx + i, seri, label, kw, p1, p2, kind, subject,
                                       keyword, (i + 1, total_scenes)))
            continue
        big, sub, badge, show_kw = spec
        k = kind if i not in (1, 2, 3) or slot != 2 else (kind + i) % 4
        subj = subject if slot != 2 or i == 0 else [p1, p2, p3][i-1].upper() if i in (1,2,3) else subject
        imgs.append(scene(pal, idx + i, seri, label, big, sub, k, subj, badge,
                          keyword=keyword if show_kw else None, progress=(i + 1, total_scenes)))
    imgs.append(endcard(pal, idx + len(specs), seri, label, keyword,
                        (total_scenes, total_scenes), extra=extra_end))
    return dict(idx=idx, day=day, slot=slot, date=date.isoformat(), keyword=kw,
                keyword_komentar=keyword, pin_komentar=pin, tautan_hadiah=artikel_url,
                artikel_url=artikel_url, artikel_nama=artikel_nama,
                title=kw.capitalize(), vo=vo_main + " " + vo_close,
                vo_main=vo_main, vo_close=vo_close, caption=caption, imgs=imgs)
VOICE = "gemini-3.8-flash-tts-Charon"
_TTS_CALLS = 0
# Rotasi multi-akun (keputusan Disa 21 Des 2026): kuota free tier terbukti
# 10 request/hari/akun (429 run 50713259597). Key dibaca dari env berurutan;
# manifest hanya mencatat label key-1/key-2/..., tidak pernah nilainya.
_KEY_ENV = ["GEMINI_API_KEY"] + [f"GEMINI_API_KEY_{i}" for i in range(2, 11)]
_KEYS = None        # [(label, nilai)] yang terisi, nilai duplikat dibuang
_KEY_IDX = 0        # pointer key aktif, bertahan antar-video dalam satu run
_KEYS_HABIS = set() # label yang kena 429 kuota harian pada run ini
def _daftar_key():
    global _KEYS
    if _KEYS is None:
        _KEYS, terlihat = [], set()
        for i, nama in enumerate(_KEY_ENV, 1):
            nilai = os.environ.get(nama, "").strip()
            if nilai and nilai not in terlihat:
                terlihat.add(nilai); _KEYS.append((f"key-{i}", nilai))
    return _KEYS
def fonetis(text):
    """Naskah ditulis cara bacanya agar pengucapan tidak meleset (penilaian Disa
    20 Des 2026): simbol jadi kata, singkatan dieja, jeda tanda baca jelas."""
    t = text.replace(" + ", " dan ").replace("+", " dan ").replace(" & ", " dan ")
    for abbr, baca in [("QR", "kiu ar"), ("HP", "ha pe"), ("UMKM", "u em ka em"),
                       ("WA", "we a"), ("COD", "ce o de")]:
        t = re.sub(rf"\b{abbr}\b", baca, t)
    angka = {"0":"nol","1":"satu","2":"dua","3":"tiga","4":"empat","5":"lima",
             "6":"enam","7":"tujuh","8":"delapan","9":"sembilan","10":"sepuluh"}
    t = re.sub(r"\b(10|[0-9])\b", lambda m: angka[m.group(1)], t)
    t = re.sub(r"\s+", " ", t).strip()
    return t
def _bungkus_pcm(pcm, path, rate=24000):
    """PCM mentah 16-bit mono dari Gemini dibungkus header WAV."""
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(rate)
        wf.writeframes(pcm)
def _simpan_audio(data_b64, path):
    raw = base64.b64decode(data_b64)
    if raw[:4] == b"RIFF":  # unary default: WAV lengkap berheader RIFF
        open(path, "wb").write(raw)
    else:  # PCM mentah audio/l16 24 kHz mono 16-bit
        _bungkus_pcm(raw, path)
def _kuota_harian(detail):
    """429 kuota harian (bukan laju per menit): pesan menyebut per day/daily
    atau retry dalam hitungan jam. Key seperti itu langsung ditinggalkan."""
    d = detail.lower()
    return "per day" in d or "daily" in d or bool(re.search(r"retry in \d+h", d))
def tts(text, path):
    """VO WAJIB Gemini 3.8 Flash TTS voice Charon (pilihan Disa 20 Des 2026).
    REST resmi v1beta interactions (bentuk 3.8 beda dari 2.5: speech_config
    berupa [{"voice": ...}], audio di steps[].content[].data, unary = WAV RIFF).
    Satu request per video demi kuota free tier (10/hari/akun). Rotasi
    multi-akun: 429 kuota harian = pindah key berikutnya SEKETIKA tanpa
    retry panjang di key habis; 429 laju/5xx dicoba ulang singkat di key sama.
    Tanpa cadangan VO lain: semua key habis = run gagal jelas.
    Mengembalikan label key yang berhasil (key-1/key-2/...), bukan nilainya."""
    global _TTS_CALLS, _KEY_IDX
    keys = _daftar_key()
    if not keys:
        raise RuntimeError("GEMINI_API_KEY kosong: secret repo belum terpasang, VO Charon tidak bisa dibuat")
    if _TTS_CALLS:  # jaga laju free tier (perkiraan 3 request/menit)
        time.sleep(22)
    body = json.dumps({
        "model": "gemini-3.8-flash-tts",
        "input": [{"type": "user_input", "content": [{
            "type": "text", "text": fonetis(text),
            "annotations": [{"type": "speech_metadata",
                             "style": "warm, friendly and energetic Indonesian narration, natural pace"}]}]}],
        "response_format": {"type": "audio"},
        "generation_config": {"speech_config": [{"voice": "Charon"}]},
    }).encode()
    resp, label_ok = None, None
    while _KEY_IDX < len(keys):
        label, key = keys[_KEY_IDX]
        if label in _KEYS_HABIS:
            _KEY_IDX += 1; continue
        for coba in range(3):  # awal + maks 2x ulang singkat, khusus 429 laju/5xx
            _TTS_CALLS += 1
            req = urllib.request.Request(
                "https://generativelanguage.googleapis.com/v1beta/interactions", data=body,
                headers={"x-goog-api-key": key, "Content-Type": "application/json"}, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=180) as r:
                    resp = json.load(r)
                label_ok = label; break
            except urllib.error.HTTPError as e:
                detail = e.read().decode(errors="replace")[:300]
                if e.code == 429 and _kuota_harian(detail):
                    _KEYS_HABIS.add(label); _KEY_IDX += 1
                    print(f"Gemini 429 kuota harian di {label}, pindah key berikutnya", flush=True)
                    break  # keluar loop coba, lanjut key berikutnya tanpa jeda
                if e.code == 429 and coba < 2:
                    jeda = 25 * (coba + 1)
                    print(f"Gemini 429 laju di {label}, tunggu {jeda} dtk lalu coba lagi ({coba+1}/2)", flush=True)
                    time.sleep(jeda); continue
                if e.code >= 500 and coba < 2:
                    time.sleep(30 * (coba + 1)); continue
                raise RuntimeError(f"Gemini TTS gagal HTTP {e.code} di {label}: {detail}") from e
        if label_ok: break
    if resp is None:
        raise RuntimeError(f"Gemini TTS: kuota harian semua key habis ({', '.join(sorted(_KEYS_HABIS))}); "
                           "tambah secret GEMINI_API_KEY_2..GEMINI_API_KEY_10 atau tunggu reset kuota")
    data = None
    for step in resp.get("steps", []):
        for c in step.get("content", []):
            if c.get("type") == "audio" and c.get("data"):
                data = c["data"]  # ambil blok audio terakhir
    if not data:  # bentuk generateContent lama, bila API menjawab begitu
        try:
            data = resp["candidates"][0]["content"]["parts"][0]["inlineData"]["data"]
        except (KeyError, IndexError, TypeError):
            raise RuntimeError(f"Gemini TTS: audio tidak ditemukan di respons: {str(resp)[:300]}")
    _simpan_audio(data, path)
    if not os.path.exists(path) or os.path.getsize(path) < 10000:
        raise RuntimeError("VO Gemini Charon menghasilkan berkas kosong/kecil")
    print(f"VO Gemini Charon ok via {label_ok} (request ke-{_TTS_CALLS})", flush=True)
    return label_ok
def run_ffmpeg(args, label, timeout=240):
    """ffmpeg selalu -nostdin + stdin tertutup + timeout keras per tahap.
    Run 50629652303 timeout 55 menit sesudah 6 VO Gemini ok; tahap visual/final
    tidak boleh menggantung tanpa batas. Timing tiap tahap dicetak ke log."""
    t0 = time.time()
    try:
        subprocess.run(["ffmpeg","-nostdin"] + args, check=True,
                       stdin=subprocess.DEVNULL, timeout=timeout)
    except subprocess.TimeoutExpired as e:
        raise RuntimeError(f"ffmpeg tahap {label} timeout {timeout} dtk") from e
    print(f"  ffmpeg {label}: {time.time()-t0:.1f} dtk", flush=True)
def dur_of(path):
    r = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",path],
                       capture_output=True, text=True); return float(r.stdout.strip())
def clicks(path, seconds, times):
    """Klik UI halus orisinal pada transisi/reveal (riset 20 Des 2026: TANPA musik
    latar, voice-first). Ledakan derau 45 ms ter-lowpass, sangat pelan (-30 dBFS),
    tidak menusuk. Di luar klik = hening, VO satu-satunya suara."""
    sr = 48000; n = int(sr * seconds); out = np.zeros(n)
    rng = np.random.default_rng(7)
    for t in times:
        s0 = int(t * sr); m = int(0.045 * sr); e0 = min(n, s0 + m)
        if s0 >= e0: continue
        tt = np.arange(e0 - s0) / sr
        burst = rng.standard_normal(e0 - s0) * np.exp(-tt * 90)
        # lowpass satu kutub ~1,8 kHz agar klik tumpul, bukan tajam
        alpha = 1 - math.exp(-2 * math.pi * 1800 / sr); acc = 0.0; y = np.empty_like(burst)
        for i in range(len(burst)):
            acc += alpha * (burst[i] - acc); y[i] = acc
        out[s0:e0] += y
    peak = np.max(np.abs(out)) or 1.0
    out *= 0.032 / peak  # puncak klik -30 dBFS, jauh di bawah VO
    stereo = np.stack([out, out], axis=1)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((stereo * 32767).astype(np.int16).tobytes())
def render_one(idx, outdir):
    meta = scenes_for(idx); os.makedirs(outdir, exist_ok=True)
    slug = meta["keyword"].replace(" ", "-")
    name = f"{meta['date']}-stok{idx+1:02d}-{['demo','ab','showcase'][meta['slot']]}-{slug}.mp4"
    work = os.path.join(outdir, f"work{idx}"); os.makedirs(work, exist_ok=True)
    voice = VOICE
    # Satu request Gemini per video (kuota free tier): jeda hening sebelum ajakan
    # kata kunci ditulis sebagai elipsis di naskah, bukan dua berkas terpisah.
    vo_file = os.path.join(work, "vo.wav")
    naskah_vo = fonetis(meta["vo_main"] + " ... " + meta["vo_close"])
    key_label = tts(naskah_vo, vo_file)
    # Berkas VO ikut artifact agar masuk bank database audio Charon lokal
    # sesudah unduh, tanpa generate ulang (keputusan Disa 20 Des 2026).
    vo_name = name[:-4] + "-vo.wav"
    shutil.copyfile(vo_file, os.path.join(outdir, vo_name))
    awal = 0.4 if meta["slot"] == 1 else 0.6
    vo_dur = dur_of(vo_file)
    lo, hi = (12.0, 18.0) if meta["slot"] == 1 else (15.0, 25.0)  # A/B 12-18 dtk (riset)
    total = max(lo, min(hi, vo_dur + 2.2))
    if vo_dur + 1.2 > total: total = vo_dur + 1.2  # VO tidak pernah terpotong
    n = len(meta["imgs"]); seg = total/n
    clips = []
    for i, img in enumerate(meta["imgs"]):
        p = os.path.join(work, f"s{i}.png"); img.save(p)
        c = os.path.join(work, f"c{i}.mp4"); clips.append(c)
        zoom = "min(zoom+0.0012,1.09)" if i % 2 == 0 else "max(1.09-0.0012*on,1.0)"
        # preset medium 1080x1920 = ~5 dtk/adegan lokal; veryfast crf20 ~2x
        # lebih cepat ukuran mirip. Scale 1350 cukup untuk zoom maks 1.09.
        # x/y terpusat: tanpa itu zoompan memotong dari kiri-atas sehingga
        # header/footer bergeser keluar frame pada zoom maksimum.
        run_ffmpeg(["-y","-v","error","-loop","1","-i",p,
            "-vf",(f"scale=1350:2400,zoompan=z='{zoom}'"
                   f":x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
                   f":d={int(seg*30)}:s=1080x1920:fps=30"),
            "-t",str(seg),"-c:v","libx264","-preset","veryfast","-crf","20",
            "-pix_fmt","yuv420p","-r","30",c], f"adegan {i}")
    lst = os.path.join(work, "list.txt")
    open(lst, "w").write("".join(f"file '{os.path.abspath(c)}'\n" for c in clips))
    silent = os.path.join(work, "silent.mp4")
    run_ffmpeg(["-y","-v","error","-f","concat","-safe","0","-i",lst,"-c","copy",silent], "concat")
    # klik pada tiap transisi adegan + awal kartu akhir; tanpa musik latar sama sekali
    klik = os.path.join(work, "clicks.wav")
    clicks(klik, total, [seg * i for i in range(1, n)])
    final = os.path.join(outdir, name)
    # TANPA apad: apad = stream silence tak berujung di depan loudnorm,
    # tersangka macet final. Klik berdurasi persis total jadi acuan amix.
    filt = (f"[1:a]adelay={int(awal*1000)}|{int(awal*1000)}[vo];"
            f"[2:a][vo]amix=inputs=2:duration=first:dropout_transition=0,"
            f"atrim=0:{total},asetpts=PTS-STARTPTS,loudnorm=I=-14.5:TP=-1.5:LRA=11[a]")
    run_ffmpeg(["-y","-v","error","-i",silent,"-i",vo_file,"-i",klik,
        "-filter_complex",filt,"-map","0:v","-map","[a]","-t",str(total),
        "-c:v","copy","-c:a","aac","-b:a","160k","-ar","48000",final], "final")
    meta_out = {k: meta[k] for k in ("idx","day","slot","date","keyword","keyword_komentar",
                                     "pin_komentar","tautan_hadiah","artikel_url","artikel_nama",
                                     "title","vo","caption")}
    meta_out.update(file=name, vo_file=vo_name, naskah_vo=naskah_vo,
                    vo_duration=round(vo_dur,2), gemini_key_label=key_label,
                    duration=round(dur_of(final),2), voice=voice,
                    music="tanpa musik latar (voice-first, riset referensi 20 Des 2026); "
                          "klik UI halus orisinal + jeda sebelum ajakan kata kunci")
    return meta_out
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--count", type=int, default=6); ap.add_argument("--out", default="out")
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True); results = []
    for idx in range(a.start, min(90, a.start+a.count)):
        print(f"render {idx+1}/90", flush=True); results.append(render_one(idx, a.out))
    json.dump(results, open(os.path.join(a.out, "manifest.json"), "w"), ensure_ascii=False, indent=2)
    with open(os.path.join(a.out, "caption.md"), "w") as f:
        for r in results:
            f.write(f"## {r['date']} slot {['11.00','18.00','20.00'][r['slot']]} — {r['title']}\n"
                    f"Caption: {r['caption']}\n"
                    f"Kata kunci komentar: {r['keyword_komentar']}\n"
                    f"Artikel pasangan (unduh gratis di web Mulaie): {r['artikel_nama']} — {r['artikel_url']}\n"
                    f"Pin komentar siap pakai: {r['pin_komentar']}\n\n")
    print(json.dumps(results, ensure_ascii=False))
if __name__ == "__main__": main()
