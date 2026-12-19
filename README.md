# Mulaie Render

Repository uji render video memakai GitHub Actions (ffmpeg di runner Ubuntu).

Workflow `Render Video Uji` membuat video vertikal 1080x1920 berdurasi 6 detik
dan mengunggahnya sebagai artifact `render-uji-github`.

Repository ini publik agar runner standar GitHub Actions tidak terbatas menit.
Hasil render tidak disimpan di sini: setelah selesai, hasil diunduh dan
dicadangkan ke Drive, lalu artifact dihapus. Artifact juga kedaluwarsa
otomatis dalam 1 hari sebagai pengaman.
