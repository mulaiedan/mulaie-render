# Pilot Warung 3D

Video pilot 30-45 detik untuk QC Disa (persetujuan 25 Des 2026): adegan warung
UMKM low-poly three.js render headless frame-by-frame, label benda zona aman
tengah, subtitle kata per kata, hook pertanyaan 3 detik pertama, pil bukti,
VO Gemini Charon, banner kata kunci + kartu akhir, teks overlay ASS sesudah
upscale 1080x1920, tanpa musik latar.

Render lewat GitHub Actions (workflow `render-pilot-warung-3d.yml`, terpicu
push ke folder ini). Hasil diunduh Muse sebagai artifact/release, diverifikasi,
lalu artifact dan release dihapus sendiri. Aset generik aman publik; tidak ada
kredensial di repo (VO memakai secret GEMINI_API_KEY yang sudah ada).
