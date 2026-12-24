#!/usr/bin/env python3
"""Render video panjang tutorial YouTube Mulaie ep1 (16:9) di GitHub Actions.
Visual slide PIL orisinal, VO Gemini 3.8 Flash TTS voice Charon per adegan
(pilihan Disa 20 Des 2026), tanpa musik latar. Satu request TTS per adegan
(14 adegan); rotasi key GEMINI_API_KEY.._10 sama seperti stok TikTok.
Pakai: python3 render_ep1.py --out out            (render penuh)
       python3 render_ep1.py --slides-only --out slide-contoh  (slide saja, tanpa TTS)
Hasil: ep1-kalender-konten.mp4, thumbnail.png, vo per adegan (*-vo.wav), manifest.json.
Artifact retensi 1 hari; Muse mengunduh, QC, mendaftarkan VO ke bank-vo-charon,
lalu menghapus artifact sendiri.
"""
import argparse, base64, json, os, re, subprocess, sys, time, urllib.error, urllib.request, wave
from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
HIJAU, AMBER, KREM, PUTIH = (16, 83, 45), (245, 158, 11), (254, 243, 199), (255, 255, 255)
PILAR = [("EDUKASI", (12, 74, 110)), ("PRODUK", (180, 83, 9)), ("BUKTI", (76, 29, 149)), ("PROMO", (127, 29, 29))]
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
def font(sz, bold=True): return ImageFont.truetype(FONT_B if bold else FONT_R, sz)
def wrap(d, text, f, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines
def center(d, text, cx, y, f, fill, maxw=1700, lh=1.15):
    for ln in wrap(d, text, f, maxw):
        d.text((cx - d.textlength(ln, font=f) / 2, y), ln, font=f, fill=fill)
        y += f.size * lh
    return y

def bg():
    img = Image.new("RGB", (W, H), KREM); d = ImageDraw.Draw(img, "RGBA")
    for i in range(H):
        t = i / H
        d.line([(0, i), (W, i)], fill=tuple(int(KREM[k] + (AMBER[k] - KREM[k]) * t * 0.30) for k in range(3)))
    d.rectangle([0, H - 92, W, H], fill=HIJAU)
    d.text((56, H - 72), "mulaie | Template UMKM", font=font(40), fill=PUTIH)
    d.text((W - 56 - d.textlength("Ilustrasi", font=font(30, False)), H - 66), "Ilustrasi", font=font(30, False), fill=PUTIH)
    return img, d

def tabel_31(d, x0, y0, cw, ch, terisi=True):
    pola = [0, 1, 2, 0, 2, 3, 2]  # Sen..Min: edukasi produk bukti edukasi bukti promo bukti
    for hari in range(1, 32):
        r, c = divmod(hari - 1, 7)
        x, y = x0 + c * cw, y0 + r * ch
        warna = PILAR[pola[c]][1] if terisi else (255, 255, 255)
        d.rounded_rectangle([x + 4, y + 4, x + cw - 4, y + ch - 4], 14, fill=warna, outline=HIJAU, width=3)
        d.text((x + 16, y + 10), str(hari), font=font(34), fill=PUTIH if terisi else HIJAU)
        if terisi:
            d.text((x + 16, y + ch - 44), PILAR[pola[c]][0], font=font(24), fill=PUTIH)

def slide(scene):
    img, d = bg()
    d.rounded_rectangle([56, 44, 660, 118], 36, fill=HIJAU)
    d.text((86, 60), f"EPISODE 1 • ADEGAN {scene['id']:02d}", font=font(36), fill=PUTIH)
    y = center(d, scene["teks_layar"], W // 2, 150, font(72), HIJAU, maxw=1760)
    sid = scene["id"]
    if sid in (2, 9, 14):
        tabel_31(d, 360, max(y + 30, 330), 172, 118, terisi=True)
    elif sid == 1:
        tabel_31(d, 360, max(y + 30, 330), 172, 118, terisi=False)
    elif sid == 8:
        hari = ["SENIN", "SELASA", "RABU", "KAMIS", "JUMAT", "SABTU", "MINGGU"]
        isi = ["Edukasi", "Produk", "Proses", "Edukasi", "Testimoni", "Promo", "Cerita"]
        for i in range(7):
            x = 110 + i * 246
            d.rounded_rectangle([x, 430, x + 226, 760], 24, fill=PILAR[[0,1,2,0,2,3,2][i]][1])
            center(d, hari[i], x + 113, 470, font(34), PUTIH, maxw=210)
            center(d, isi[i], x + 113, 580, font(40), PUTIH, maxw=210)
        center(d, "Satu pola diulang 4x = 31 hari terisi", W // 2, 820, font(48), HIJAU)
    elif sid in (4, 5):
        kartu = [("EDUKASI", "Tips yang membantu pembeli"), ("PRODUK", "Foto + harga jelas"), ("BUKTI", "Testimoni & proses")] if sid == 4 else \
                [("EDUKASI", "Tips kopi & roti"), ("PRODUK", "Menu hari ini + harga"), ("BUKTI", "Testimoni pelanggan")]
        for i, (t, s) in enumerate(kartu):
            x = 160 + i * 560
            d.rounded_rectangle([x, 430, x + 500, 800], 28, fill=PUTIH, outline=PILAR[i][1], width=8)
            center(d, t, x + 250, 500, font(54), PILAR[i][1], maxw=460)
            center(d, s, x + 250, 620, font(40, False), HIJAU, maxw=440)
    elif sid == 14:
        pass
    else:
        # kartu ringkasan generik dari judul adegan
        d.rounded_rectangle([360, 440, 1560, 780], 32, fill=PUTIH, outline=HIJAU, width=8)
        center(d, scene["judul"], W // 2, 560, font(60), HIJAU, maxw=1100)
    if sid == 14:
        d.rounded_rectangle([460, 930, 1460, 1010], 40, fill=AMBER)
        center(d, "Gratis di lupan.web.id", W // 2, 945, font(44), HIJAU)
    return img

def thumbnail(path):
    img, d = bg()
    center(d, "31 HARI KONTEN TOKO", W // 2, 120, font(130), HIJAU, maxw=1800)
    center(d, "Kalender Januari 2027 • Isi dalam 10 Menit", W // 2, 300, font(64), (180, 83, 9), maxw=1800)
    tabel_31(d, 460, 440, 144, 92, terisi=True)
    img.resize((1280, 720)).save(path)

# --- TTS Charon (pola sama dengan stok-tiktok/produce_stok.py) ---
_KEY_ENV = ["GEMINI_API_KEY"] + [f"GEMINI_API_KEY_{i}" for i in range(2, 11)]
_KEYS, _KEY_IDX, _KEYS_HABIS, _TTS_CALLS = None, 0, set(), 0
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
    t = text.replace(" + ", " dan ").replace("+", " dan ").replace(" & ", " dan ")
    for abbr, baca in [("QR", "kiu ar"), ("HP", "ha pe"), ("UMKM", "u em ka em"), ("WA", "we a"), ("COD", "ce o de")]:
        t = re.sub(rf"\b{abbr}\b", baca, t)
    return re.sub(r"\s+", " ", t).strip()
def _simpan_audio(data_b64, path):
    raw = base64.b64decode(data_b64)
    if raw[:4] == b"RIFF":
        open(path, "wb").write(raw)
    else:
        with wave.open(path, "wb") as wf:
            wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(24000); wf.writeframes(raw)
def _kuota_harian(detail):
    d = detail.lower()
    return "per day" in d or "daily" in d or bool(re.search(r"retry in \d+h", d))
def tts(text, path):
    global _TTS_CALLS, _KEY_IDX
    keys = _daftar_key()
    if not keys:
        raise RuntimeError("GEMINI_API_KEY kosong: secret repo belum terpasang")
    if _TTS_CALLS:
        time.sleep(22)
    body = json.dumps({
        "model": "gemini-3.8-flash-tts",
        "input": [{"type": "user_input", "content": [{"type": "text", "text": fonetis(text),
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
        for coba in range(3):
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
                    _KEYS_HABIS.add(label); _KEY_IDX += 1; break
                if e.code == 429 and coba < 2:
                    time.sleep(25 * (coba + 1)); continue
                if e.code >= 500 and coba < 2:
                    time.sleep(30 * (coba + 1)); continue
                raise RuntimeError(f"Gemini TTS gagal HTTP {e.code} di {label}: {detail}") from e
        if label_ok: break
    if resp is None:
        raise RuntimeError("Gemini TTS: kuota harian semua key habis; tunggu reset kuota")
    data = None
    for step in resp.get("steps", []):
        for c in step.get("content", []):
            if c.get("type") == "audio" and c.get("data"):
                data = c["data"]
    if not data:
        raise RuntimeError(f"Gemini TTS: audio tidak ditemukan: {str(resp)[:300]}")
    _simpan_audio(data, path)
    if not os.path.exists(path) or os.path.getsize(path) < 10000:
        raise RuntimeError("VO Gemini Charon menghasilkan berkas kosong/kecil")
    print(f"VO adegan ok via {label_ok} (request ke-{_TTS_CALLS})", flush=True)
    return label_ok

def durasi(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", path], capture_output=True, text=True, check=True)
    return float(out.stdout.strip())

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="out")
    ap.add_argument("--slides-only", action="store_true")
    ap.add_argument("--only", default="", help="id adegan dipisah koma, untuk slide contoh")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    scenes = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "scenes.json")))
    if args.only:
        pilih = {int(x) for x in args.only.split(",")}
        scenes = [s for s in scenes if s["id"] in pilih]
    for s in scenes:
        slide(s).save(os.path.join(args.out, f"{s['id']:02d}-slide.png"))
    thumbnail(os.path.join(args.out, "thumbnail.png"))
    if args.slides_only:
        print("slide saja selesai:", sorted(os.listdir(args.out))); return
    segmen, manifest = [], {"voice": "gemini-3.8-flash-tts-Charon", "adegan": []}
    for s in scenes:
        vo = os.path.join(args.out, f"ep1-adegan{s['id']:02d}-vo.wav")
        label = tts(s["vo"], vo)
        d = durasi(vo) + 0.6
        seg = os.path.join(args.out, f"seg{s['id']:02d}.mp4")
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-loop", "1", "-i", os.path.join(args.out, f"{s['id']:02d}-slide.png"),
                        "-i", vo, "-t", f"{d:.2f}", "-vf",
                        "scale=1920:1080,zoompan=z='min(zoom+0.0004,1.06)':d=1:s=1920x1080:fps=30",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30",
                        "-af", "apad=pad_dur=0.6", "-c:a", "aac", "-ar", "48000", "-ac", "2", seg],
                       check=True, stdin=subprocess.DEVNULL, timeout=600)
        segmen.append(seg)
        manifest["adegan"].append({"id": s["id"], "judul": s["judul"], "naskah_vo": fonetis(s["vo"]),
                                   "vo_file": os.path.basename(vo), "vo_duration": round(durasi(vo), 2),
                                   "gemini_key_label": label})
    daftar = os.path.join(args.out, "segmen.txt")
    open(daftar, "w").write("".join(f"file '{os.path.basename(x)}'\n" for x in segmen))
    gabung = os.path.join(args.out, "gabung.mp4")
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-f", "concat", "-safe", "0", "-i", daftar,
                    "-c", "copy", gabung], check=True, stdin=subprocess.DEVNULL, timeout=600)
    final = os.path.join(args.out, "ep1-kalender-konten.mp4")
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-i", gabung, "-c:v", "copy",
                    "-af", "loudnorm=I=-15:TP=-1.5:LRA=11", "-c:a", "aac", "-ar", "48000", "-ac", "2", final],
                   check=True, stdin=subprocess.DEVNULL, timeout=600)
    manifest["durasi_detik"] = round(durasi(final), 2)
    json.dump(manifest, open(os.path.join(args.out, "manifest.json"), "w"), ensure_ascii=False, indent=2)
    print("render selesai:", final, manifest["durasi_detik"], "detik")

if __name__ == "__main__":
    main()
