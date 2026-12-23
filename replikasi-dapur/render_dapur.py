#!/usr/bin/env python3
"""Render 'Hari Pertama di Dapur Kedai (Part 1)' vertikal 1080x1920.
Versi Mulaie orisinal: hanya struktur abstrak referensi yang ditiru
(intro-konflik-banter-reset-mentor-solusi-twist-CTA); karakter, dialog,
visual, dan naskah buatan sendiri. Ilustrasi PIL gaya Mulaie, caption besar
bawah, banner kata kunci DAPUR di frame pertama (zona atas, tidak tertimpa
subtitle di zona bawah), VO Gemini Charon, tanpa musik latar.
Pakai: python3 render_dapur.py --out out | --slides-only --out slide-contoh
"""
import argparse, base64, json, os, re, subprocess, time, urllib.error, urllib.request, wave
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
HIJAU, AMBER, KREM, PUTIH, GELAP = (16,83,45), (245,158,11), (254,243,199), (255,255,255), (31,41,55)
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
def center(d, text, cx, y, f, fill, maxw=960, lh=1.18):
    for ln in wrap(d, text, f, maxw):
        d.text((cx - d.textlength(ln, font=f)/2, y), ln, font=f, fill=fill); y += f.size*lh
    return y

TOKOH = {  # tokoh orisinal Mulaie: warna baju, celemek, rambut
 "raka": {"baju": (13,148,136), "celemek": PUTIH, "rambut": GELAP, "label": "RAKA"},
 "sari": {"baju": (217,119,6), "celemek": (254,243,199), "rambut": (120,53,15), "label": "BU SARI"},
 "dedi": {"baju": (30,64,175), "celemek": None, "rambut": (75,85,99), "label": "PAK DEDI"},
}
def tokoh(d, nama, cx, lantai=1420, skala=1.0, panik=False):
    t = TOKOH[nama]; s = skala
    # badan
    d.rounded_rectangle([cx-110*s, lantai-430*s, cx+110*s, lantai], 60*s, fill=t["baju"])
    if t["celemek"]:
        d.rounded_rectangle([cx-78*s, lantai-330*s, cx+78*s, lantai-20*s], 30*s, fill=t["celemek"])
    # lengan
    d.line([(cx-105*s, lantai-380*s), (cx-185*s, lantai-180*s if not panik else lantai-520*s)], fill=t["baju"], width=int(46*s))
    d.line([(cx+105*s, lantai-380*s), (cx+185*s, lantai-180*s if not panik else lantai-520*s)], fill=t["baju"], width=int(46*s))
    # kepala
    cy = lantai-560*s
    d.ellipse([cx-105*s, cy-105*s, cx+105*s, cy+105*s], fill=(251,213,176), outline=GELAP, width=int(5*s))
    d.pieslice([cx-108*s, cy-118*s, cx+108*s, cy+40*s], 180, 360, fill=t["rambut"])
    if nama == "sari":
        d.ellipse([cx-42*s, cy-165*s, cx+42*s, cy-95*s], fill=t["rambut"])
    # mata + mulut
    for dx in (-38, 38):
        d.ellipse([cx+dx*s-11*s, cy-12*s, cx+dx*s+11*s, cy+10*s], fill=GELAP)
    if panik:
        d.ellipse([cx-26*s, cy+42*s, cx+26*s, cy+82*s], outline=GELAP, width=int(6*s))
    else:
        d.arc([cx-42*s, cy+18*s, cx+42*s, cy+78*s], 15, 165, fill=GELAP, width=int(7*s))
    # label nama
    f = font(int(34*s)); tw = d.textlength(t["label"], font=f)
    d.rounded_rectangle([cx-tw/2-18*s, lantai+18*s, cx+tw/2+18*s, lantai+78*s], 28*s, fill=HIJAU)
    d.text((cx-tw/2, lantai+30*s), t["label"], font=f, fill=PUTIH)

def latar(d):
    for i in range(H):
        t = i/H
        d.line([(0,i),(W,i)], fill=tuple(int(KREM[k]+(AMBER[k]-KREM[k])*t*0.35) for k in range(3)))
    # dinding kedai: papan menu + jendela + meja
    d.rounded_rectangle([70,300,1010,640], 28, fill=(255,251,235), outline=HIJAU, width=8)
    center(d, "KEDAI KECIL", W//2, 330, font(58), HIJAU)
    for i, m in enumerate(["Nasi Ayam  15rb", "Mie Goreng  13rb", "Es Teh  5rb"]):
        center(d, m, W//2, 430+i*66, font(44, False), GELAP)
    d.rectangle([0,1420,W,1520], fill=(146,64,14))
    d.rectangle([0,1520,W,H], fill=(120,53,15))

def properti(d, visual):
    if visual in ("order_nyasar","katering"):
        for i in range(3):
            x, y = 120+i*300, 700+(i%2)*90
            d.rounded_rectangle([x,y,x+260,y+150], 24, fill=PUTIH, outline=(22,163,74), width=6)
            center(d, "ORDER!" if visual=="order_nyasar" else "200 PAX!", x+130, y+48, font(42), (22,163,74), maxw=240)
    elif visual == "harga_usang":
        d.rounded_rectangle([240,690,840,900], 24, fill=(254,226,226), outline=(185,28,28), width=8)
        center(d, "HARGA LAMA", W//2, 730, font(56), (185,28,28))
        center(d, "belum diganti!", W//2, 810, font(44, False), GELAP)
    elif visual == "caption_kosong":
        d.rounded_rectangle([190,690,890,920], 24, fill=PUTIH, outline=GELAP, width=6)
        center(d, "Caption promo:", W//2, 730, font(46), GELAP)
        center(d, "… … …", W//2, 820, font(64), (156,163,175))
    elif visual in ("template_menu","rekap_order","invoice","kalender_caption","sistem"):
        label = {"template_menu":"TEMPLATE MENU","rekap_order":"REKAP ORDER","invoice":"INVOICE",
                 "kalender_caption":"KALENDER 7 HARI","sistem":"SISTEM, BUKAN STAF"}[visual]
        d.rounded_rectangle([150,655,930,855], 28, fill=PUTIH, outline=HIJAU, width=8)
        center(d, label, W//2, 682, font(50), HIJAU, maxw=740)
        for r in range(3):
            y = 778+r*34
            d.line([(220,y),(860,y)], fill=(209,213,219), width=10)
            d.ellipse([180,y-14,208,y+14], fill=(22,163,74))
    elif visual == "kedai_rapi":
        center(d, "✓ order tercatat   ✓ harga jelas   ✓ caption siap", W//2, 760, font(42), HIJAU, maxw=980)

def slide(scene):
    img = Image.new("RGB", (W,H), KREM); d = ImageDraw.Draw(img, "RGBA")
    if scene["id"] == 14:
        d.rectangle([0,0,W,H], fill=HIJAU)
        center(d, "BERSAMBUNG", W//2, 520, font(110), PUTIH)
        center(d, "ke Part 2", W//2, 660, font(80), AMBER)
        d.rounded_rectangle([140,880,940,1080], 40, fill=AMBER)
        center(d, "Komen: DAPUR", W//2, 930, font(76), HIJAU)
        center(d, "Template gratis di lupan.web.id", W//2, 1160, font(48), PUTIH)
        center(d, "mulaie | Template UMKM", W//2, 1700, font(42), PUTIH)
        return img
    latar(d)
    if scene["id"] == 1:
        # banner kata kunci zona atas; subtitle zona bawah, tidak tumpang tindih
        d.rounded_rectangle([90,60,990,240], 44, fill=HIJAU)
        center(d, "Komen: DAPUR", W//2, 92, font(84), PUTIH)
        center(d, "template gratis", W//2, 182, font(40), AMBER)
    else:
        d.rounded_rectangle([60,60,1020,250], 36, fill=(255,255,255,235), outline=HIJAU, width=6)
        center(d, scene["teks_layar"], W//2, 92, font(58), HIJAU, maxw=900)
    properti(d, scene["visual"])
    nama = scene["tokoh"]; panik = scene["visual"] in ("panik","order_nyasar","katering")
    if len(nama) == 1: tokoh(d, nama[0], W//2, panik=panik)
    elif len(nama) == 2:
        tokoh(d, nama[0], 300, panik=panik); tokoh(d, nama[1], 780, panik=panik)
    elif len(nama) == 3:
        tokoh(d, nama[0], 220, skala=0.88); tokoh(d, nama[1], 540, skala=0.88, panik=panik); tokoh(d, nama[2], 860, skala=0.88)
    # caption besar zona bawah (di bawah meja, terpisah dari banner)
    d.rectangle([0,1560,W,H], fill=(17,24,39))
    center(d, scene["caption"], W//2, 1620, font(62), PUTIH, maxw=980)
    center(d, "mulaie | Template UMKM • Ilustrasi", W//2, 1820, font(34, False), AMBER)
    return img

# --- TTS Charon: pola sama dengan stok-tiktok/youtube-mulaie ---
_KEY_ENV = ["GEMINI_API_KEY"] + [f"GEMINI_API_KEY_{i}" for i in range(2,11)]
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
    for abbr, baca in [("QR","kiu ar"),("HP","ha pe"),("UMKM","u em ka em"),("WA","we a"),("COD","ce o de")]:
        t = re.sub(rf"\b{abbr}\b", baca, t)
    return re.sub(r"\s+", " ", t).strip()
def _simpan_audio(data_b64, path):
    raw = base64.b64decode(data_b64)
    if raw[:4] == b"RIFF": open(path,"wb").write(raw)
    else:
        with wave.open(path,"wb") as wf:
            wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(24000); wf.writeframes(raw)
def _kuota_harian(detail):
    d = detail.lower(); return "per day" in d or "daily" in d or bool(re.search(r"retry in \d+h", d))
def tts(text, path):
    global _TTS_CALLS, _KEY_IDX
    keys = _daftar_key()
    if not keys: raise RuntimeError("GEMINI_API_KEY kosong: secret repo belum terpasang")
    if _TTS_CALLS: time.sleep(22)
    body = json.dumps({"model":"gemini-3.8-flash-tts",
        "input":[{"type":"user_input","content":[{"type":"text","text":fonetis(text),
            "annotations":[{"type":"speech_metadata","style":"warm Indonesian storyteller narration with light character dialogue, natural pace, clear diction"}]}]}],
        "response_format":{"type":"audio"},
        "generation_config":{"speech_config":[{"voice":"Charon"}]}}).encode()
    resp, label_ok = None, None
    while _KEY_IDX < len(keys):
        label, key = keys[_KEY_IDX]
        if label in _KEYS_HABIS: _KEY_IDX += 1; continue
        for coba in range(3):
            _TTS_CALLS += 1
            req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/interactions",
                data=body, headers={"x-goog-api-key":key,"Content-Type":"application/json"}, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=180) as r: resp = json.load(r)
                label_ok = label; break
            except urllib.error.HTTPError as e:
                detail = e.read().decode(errors="replace")[:300]
                if e.code == 429 and _kuota_harian(detail):
                    _KEYS_HABIS.add(label); _KEY_IDX += 1; break
                if e.code == 429 and coba < 2: time.sleep(25*(coba+1)); continue
                if e.code >= 500 and coba < 2: time.sleep(30*(coba+1)); continue
                raise RuntimeError(f"Gemini TTS gagal HTTP {e.code} di {label}: {detail}") from e
        if label_ok: break
    if resp is None: raise RuntimeError("Gemini TTS: kuota harian semua key habis; tunggu reset kuota")
    data = None
    for step in resp.get("steps", []):
        for c in step.get("content", []):
            if c.get("type") == "audio" and c.get("data"): data = c["data"]
    if not data: raise RuntimeError(f"Gemini TTS: audio tidak ditemukan: {str(resp)[:300]}")
    _simpan_audio(data, path)
    if not os.path.exists(path) or os.path.getsize(path) < 10000:
        raise RuntimeError("VO Gemini Charon menghasilkan berkas kosong/kecil")
    print(f"VO adegan ok via {label_ok} (request ke-{_TTS_CALLS})", flush=True)
    return label_ok
def durasi(path):
    out = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",path],
                         capture_output=True, text=True, check=True)
    return float(out.stdout.strip())

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="out")
    ap.add_argument("--slides-only", action="store_true"); args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    scenes = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "scenes.json")))
    for s in scenes: slide(s).save(os.path.join(args.out, f"{s['id']:02d}-slide.png"))
    if args.slides_only:
        print("slide saja selesai:", sorted(os.listdir(args.out))); return
    segmen, manifest = [], {"voice":"gemini-3.8-flash-tts-Charon","judul":"Hari Pertama di Dapur Kedai (Part 1)","adegan":[]}
    for s in scenes:
        vo = os.path.join(args.out, f"dapur-adegan{s['id']:02d}-vo.wav")
        label = tts(s["vo"], vo); d = durasi(vo) + 0.5
        seg = os.path.join(args.out, f"seg{s['id']:02d}.mp4")
        subprocess.run(["ffmpeg","-nostdin","-y","-loop","1","-i",os.path.join(args.out,f"{s['id']:02d}-slide.png"),
            "-i",vo,"-t",f"{d:.2f}","-vf","scale=1080:1920,zoompan=z='min(zoom+0.0004,1.05)':d=1:s=1080x1920:fps=30",
            "-c:v","libx264","-pix_fmt","yuv420p","-r","30","-af","apad=pad_dur=0.5",
            "-c:a","aac","-ar","48000","-ac","2",seg], check=True, stdin=subprocess.DEVNULL, timeout=600)
        segmen.append(seg)
        manifest["adegan"].append({"id":s["id"],"peran":s["peran"],"naskah_vo":fonetis(s["vo"]),
            "vo_file":os.path.basename(vo),"vo_duration":round(durasi(vo),2),"gemini_key_label":label})
    daftar = os.path.join(args.out,"segmen.txt")
    open(daftar,"w").write("".join(f"file '{os.path.basename(x)}'\n" for x in segmen))
    gabung = os.path.join(args.out,"gabung.mp4")
    subprocess.run(["ffmpeg","-nostdin","-y","-f","concat","-safe","0","-i",daftar,"-c","copy",gabung],
                   check=True, stdin=subprocess.DEVNULL, timeout=600)
    final = os.path.join(args.out,"dapur-kedai-part1.mp4")
    subprocess.run(["ffmpeg","-nostdin","-y","-i",gabung,"-c:v","copy","-af","loudnorm=I=-15:TP=-1.5:LRA=11",
                    "-c:a","aac","-ar","48000","-ac","2",final], check=True, stdin=subprocess.DEVNULL, timeout=600)
    manifest["durasi_detik"] = round(durasi(final),2)
    json.dump(manifest, open(os.path.join(args.out,"manifest.json"),"w"), ensure_ascii=False, indent=2)
    print("render selesai:", final, manifest["durasi_detik"], "detik")
if __name__ == "__main__": main()
