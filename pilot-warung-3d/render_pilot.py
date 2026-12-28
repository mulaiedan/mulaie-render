#!/usr/bin/env python3
"""Pilot warung 3D Mulaie: VO Charon per baris -> timeline -> render three.js
headless frame-by-frame (540x960) -> upscale 1080x1920 -> teks overlay ASS
(banner kata kunci, label benda zona aman tengah, pil bukti, subtitle kata
per kata, kartu akhir) -> loudnorm -15 LUFS. Tanpa musik latar.
Pakai: python3 render_pilot.py --out out [--skip-tts]
"""
import argparse, base64, json, os, re, subprocess, time, urllib.error, urllib.request, wave

HERE = os.path.dirname(os.path.abspath(__file__))
EP = json.load(open(os.path.join(HERE, "episode.json")))

# --- TTS Gemini Charon: pola rotasi secret sama dengan stok TikTok ---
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
    for abbr, baca in [("QR", "kiu ar"), ("HP", "ha pe"), ("UMKM", "u em ka em"), ("WA", "we a")]:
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
    body = json.dumps({"model": "gemini-3.8-flash-tts",
        "input": [{"type": "user_input", "content": [{"type": "text", "text": fonetis(text),
            "annotations": [{"type": "speech_metadata",
                "style": "warm Indonesian narrator, natural pace, clear diction, friendly small-business coach"}]}]}],
        "response_format": {"type": "audio"},
        "generation_config": {"speech_config": [{"voice": "Charon"}]}}).encode()
    resp, label_ok = None, None
    while _KEY_IDX < len(keys):
        label, key = keys[_KEY_IDX]
        if label in _KEYS_HABIS:
            _KEY_IDX += 1; continue
        for coba in range(3):
            _TTS_CALLS += 1
            req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/interactions",
                data=body, headers={"x-goog-api-key": key, "Content-Type": "application/json"}, method="POST")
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
        if label_ok:
            break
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
    if not os.path.exists(path) or os.path.getsize(path) < 5000:
        raise RuntimeError("VO Gemini Charon menghasilkan berkas kosong/kecil")
    print(f"VO ok via {label_ok} (request ke-{_TTS_CALLS}): {text[:50]}", flush=True)
    return label_ok

def durasi(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", path], capture_output=True, text=True, check=True)
    return float(out.stdout.strip())

def run(cmd, timeout=1800):
    print("+", " ".join(cmd[:8]), "...", flush=True)
    subprocess.run(cmd, check=True, stdin=subprocess.DEVNULL, timeout=timeout)

# --- ASS overlay (dibakar sesudah upscale di 1080x1920) ---
def ts(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"
def buat_ass(segmen, total, kartu_mulai, path):
    kepala = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Banner,DejaVu Sans,66,&H00FFFFFF,&H00FFFFFF,&H00325D14,&H00325D14,-1,0,0,0,100,100,0,0,3,18,0,8,40,40,60,1
Style: Label,DejaVu Sans,44,&H00325D14,&H00325D14,&H00FFFFFF,&H00FFFFFF,-1,0,0,0,100,100,0,0,3,14,0,5,40,40,40,1
Style: Pil,DejaVu Sans,42,&H0029411F,&H0029411F,&H000B9EF5,&H000B9EF5,-1,0,0,0,100,100,0,0,3,14,0,5,40,40,40,1
Style: Sub,DejaVu Sans,58,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,5,2,5,50,50,40,1
Style: Kartu,DejaVu Sans,96,&H00325D14,&H00325D14,&H000B9EF5,&H000B9EF5,-1,0,0,0,100,100,0,0,3,26,0,5,40,40,40,1
Style: KartuSub,DejaVu Sans,48,&H00FFFFFF,&H00FFFFFF,&H00325D14,&H00325D14,-1,0,0,0,100,100,0,0,3,16,0,5,40,40,40,1
Style: Brand,DejaVu Sans,36,&H000B9EF5,&H000B9EF5,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,4,1,5,40,40,40,1
Style: Progress,DejaVu Sans,10,&H000B9EF5,&H000B9EF5,&H000B9EF5,&H000B9EF5,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    def add(mulai, selesai, style, text, layer=0):
        ev.append(f"Dialogue: {layer},{ts(mulai)},{ts(selesai)},{style},,0,0,0,,{text}")
    # Banner kata kunci frame pertama (3,2 detik pertama, zona atas)
    add(0, 3.2, "Banner", "{\\pos(540,90)}KOMEN: TEMPLATE\\N{\\fs40\\c&H000B9EF5&}template gratis", 3)
    for s in segmen:
        # Label + pil di area langit atas (y 215/310): tidak menutup penjual,
        # papan daftar harga (tengah), maupun subtitle (y 1640).
        # Label/pil mulai sesudah banner kata kunci (3,2 dtk) agar tidak tertimpa
        label_mulai = max(s["mulai"], 3.25)
        if s.get("label") and label_mulai < s["selesai"]:
            add(label_mulai, s["selesai"], "Label", "{\\pos(540,215)}" + s["label"], 2)
        if s.get("pil") and label_mulai < s["selesai"]:
            add(label_mulai, s["selesai"], "Pil", "{\\pos(540,312)}" + s["pil"], 2)
        # Subtitle kata per kata: kata aktif berwarna amber
        kata = s["vo"].split()
        bobot = [len(k) + 2 for k in kata]
        rentang = s["vo_selesai"] - s["mulai"]
        t = s["mulai"]
        # bungkus 2 baris seimbang
        tengah = min(range(1, len(kata)), key=lambda i: abs(sum(bobot[:i]) - sum(bobot) / 2)) if len(kata) > 4 else len(kata)
        for i, k in enumerate(kata):
            d = rentang * bobot[i] / sum(bobot)
            bagian = []
            for j, w in enumerate(kata):
                if j == tengah:
                    bagian.append("\\N")
                bagian.append("{\\c&H000B9EF5&}" + w + "{\\c&H00FFFFFF&}" if j == i else w)
            teks = " ".join(bagian).replace(" \\N ", "\\N")
            add(t, min(t + d, s["vo_selesai"]), "Sub", "{\\pos(540,1640)}" + teks, 4)
            t += d
    # Kartu akhir
    add(kartu_mulai, total, "Kartu", "{\\pos(540,820)}Komen: TEMPLATE", 5)
    add(kartu_mulai, total, "KartuSub", "{\\pos(540,980)}Template gratis di lupan.web.id", 5)
    add(0, total, "Brand", "{\\pos(540,1852)}mulaie | Template UMKM", 1)
    # Progress bar bawah: persegi ASS bertambah tiap 0,25 detik
    langkah = 0.25
    t = 0.0
    while t < total:
        lebar = max(4, int(1080 * min(1.0, (t + langkah) / total)))
        add(t, min(t + langkah, total), "Progress",
            "{\\pos(0,1898)\\p1}m 0 0 l %d 0 l %d 16 l 0 16{\\p0}" % (lebar, lebar), 6)
        t += langkah
    open(path, "w").write(kepala + "\n".join(ev) + "\n")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="out")
    ap.add_argument("--skip-tts", action="store_true", help="pakai VO yang sudah ada di out/")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    t_awal = time.time()

    segmen, t, manifest_baris = [], 0.0, []
    jeda = EP["jeda_antar_baris"]
    for i, b in enumerate(EP["baris"], 1):
        vo = os.path.join(args.out, f"pilot-baris{i:02d}-vo.wav")
        vo_bank = os.path.join(HERE, "vo", f"pilot-baris{i:02d}-vo.wav.b64")
        if os.path.exists(vo_bank) and os.path.getsize(vo_bank) > 5000:
            # VO Charon baris sama dari bank (base64 di repo): pakai ulang,
            # tanpa kuota TTS baru
            open(vo, "wb").write(base64.b64decode(open(vo_bank).read()))
            label = "bank-charon"
        elif args.skip_tts:
            label = "bank/lokal"
        else:
            label = tts(b["vo"], vo)
        d = durasi(vo)
        seg = {"id": i, "vo": b["vo"], "label": b.get("label"), "pil": b.get("pil"),
               "kamera": b["kamera"], "mulai": round(t, 3), "vo_selesai": round(t + d, 3),
               "selesai": round(t + d + jeda, 3), "vo_file": os.path.basename(vo),
               "vo_duration": round(d, 2), "gemini_key_label": label}
        segmen.append(seg); manifest_baris.append(seg)
        t += d + jeda
    kartu_mulai = t - jeda + 0.35
    total = kartu_mulai + EP["kartu_akhir_detik"]
    # segmen kartu akhir: kamera lebar tetap
    segmen.append({"id": len(segmen) + 1, "vo": "", "label": None, "pil": None,
                   "kamera": [0, 2.9, 15.4, 0, 1.6, 0],
                   "mulai": round(kartu_mulai, 3), "vo_selesai": round(kartu_mulai, 3),
                   "selesai": round(total, 3)})
    timeline = {"total": round(total, 3), "fps": EP["fps"],
                "lebar_tangkap": EP["lebar_tangkap"], "tinggi_tangkap": EP["tinggi_tangkap"],
                "segmen": segmen}
    tl_path = os.path.join(args.out, "timeline.json")
    json.dump(timeline, open(tl_path, "w"), ensure_ascii=False, indent=2)
    print(f"timeline total {total:.2f} detik, {len(segmen)} segmen", flush=True)

    frames = os.path.join(args.out, "frames")
    t_render = time.time()
    run(["node", os.path.join(HERE, "render.mjs"), "--timeline", os.path.abspath(tl_path),
         "--out", os.path.abspath(frames)])
    render_detik = time.time() - t_render

    ass = os.path.join(args.out, "overlay.ass")
    buat_ass([s for s in segmen if s["vo"]], total, kartu_mulai, ass)

    # Audio: VO per segmen dipad ke durasi segmen, kartu akhir senyap
    audio_seg = []
    for s in segmen:
        seg_dur = s["selesai"] - s["mulai"]
        a = os.path.join(args.out, f"audio{s['id']:02d}.wav")
        if s["vo"]:
            run(["ffmpeg", "-nostdin", "-y", "-i", os.path.join(args.out, s["vo_file"]),
                 "-af", f"apad=whole_dur={seg_dur:.3f}", "-t", f"{seg_dur:.3f}",
                 "-ar", "48000", "-ac", "2", a], timeout=300)
        else:
            run(["ffmpeg", "-nostdin", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
                 "-t", f"{seg_dur:.3f}", a], timeout=300)
        audio_seg.append(a)
    daftar = os.path.join(args.out, "audio.txt")
    open(daftar, "w").write("".join(f"file '{os.path.basename(x)}'\n" for x in audio_seg))
    audio = os.path.join(args.out, "audio-gabung.wav")
    run(["ffmpeg", "-nostdin", "-y", "-f", "concat", "-safe", "0", "-i", daftar, "-c", "copy", audio], timeout=300)

    final = os.path.join(args.out, "pilot-warung-3d.mp4")
    vf = f"scale=1080:1920:flags=lanczos,ass={os.path.abspath(ass)}"
    run(["ffmpeg", "-nostdin", "-y", "-framerate", str(EP["fps"]),
         "-i", os.path.join(frames, "frame-%05d.png"), "-i", audio,
         "-vf", vf, "-t", f"{total:.3f}", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-r", "30", "-af", "loudnorm=I=-15:TP=-1.5:LRA=11",
         "-c:a", "aac", "-ar", "48000", "-ac", "2", final])

    # VO tambahan di luar pilot (mis. contoh naskah non-A/B, vonis Disa
    # 28 Des 2026): item di vo-tambahan.json digenerate Charon ke out/
    # agar ikut artifact+release workflow ini; video pilot tidak berubah.
    vo_tambahan = []
    vt_path = os.path.join(HERE, "vo-tambahan.json")
    if os.path.exists(vt_path):
        for item in json.load(open(vt_path)).get("items", []):
            vo = os.path.join(args.out, item["id"] + "-vo.wav")
            label = tts(item["text"], vo)
            vo_tambahan.append({"id": item["id"], "text": item["text"],
                                "vo_file": os.path.basename(vo),
                                "vo_duration": round(durasi(vo), 2),
                                "gemini_key_label": label})
            print("VO tambahan selesai:", item["id"], flush=True)

    manifest = {"judul": EP["judul"], "voice": "gemini-3.8-flash-tts-Charon",
                "vo_tambahan": vo_tambahan,
                "durasi_detik": round(durasi(final), 2), "fps_tangkap": EP["fps"],
                "resolusi_tangkap": f"{EP['lebar_tangkap']}x{EP['tinggi_tangkap']}",
                "resolusi_final": "1080x1920", "render_frame_detik": round(render_detik, 1),
                "total_pipeline_detik": round(time.time() - t_awal, 1),
                "baris": manifest_baris}
    json.dump(manifest, open(os.path.join(args.out, "manifest.json"), "w"),
              ensure_ascii=False, indent=2)
    print("render selesai:", final, manifest["durasi_detik"], "detik;",
          "frame render", manifest["render_frame_detik"], "detik", flush=True)

if __name__ == "__main__":
    main()
