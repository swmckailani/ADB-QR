# ADB QR

Pair HP Android ke ADB wireless lewat **scan QR** — tanpa install Python, tanpa install platform-tools. IP dan port terdeteksi otomatis bila tersedia; kalau tidak, cukup ketik sekali lalu aplikasi menyimpannya untuk sesi berikutnya.

![Windows 64-bit](https://img.shields.io/badge/Windows-64--bit-blue)
![License: MIT](https://img.shields.io/badge/License-MIT-green)

## Untuk Pengguna

1. Download **`ADB QR Setup.exe`** dari [rilis terbaru v1.0.2](../../releases/latest), lalu jalankan (next → next → install). Kalau ikon di desktop masih buram, install ulang dari v1.0.2 untuk mengganti shortcut lama.
2. Di HP: **Settings → Developer options → Wireless debugging = ON**.
   (Belum ada Developer options? Tap **Build number** 7× di About phone.)
3. Biarkan menu Wireless debugging tetap terbuka.
4. Buka **ADB QR** dari Start Menu / desktop shortcut.
5. Di jendela, **pilih IP HP** dari dropdown (auto-detect; klik *Refresh IP* kalau belum muncul), lalu klik **Buat QR & Tunggu Scan**.
6. Di HP: **Pair device with QR code** → scan QR di jendela.
7. Kalau diminta, ketik **port pairing** / **port koneksi** yang tertera di layar HP (cukup sekali; disimpan otomatis).

Selesai — jendela akan menampilkan `adb devices` dengan status `device`.

### Catatan penting
- PC dan HP **harus satu WiFi** (hindari hotspot yang mengisolasi perangkat).
- `adb.exe` sudah ikut terpasang — **tidak perlu install platform-tools**.
- IP & port disimpan otomatis di `%APPDATA%\ADB QR\config.json`. **Pemakaian pertama** (atau kalau mDNS HP mati / config belum ada) aplikasi akan meminta port pairing & port koneksi — cukup sekali. Kalau HP ganti IP / port berubah setelah restart, pilih IP baru atau klik *Refresh IP*.
- Port **pairing** (dari QR) beda dengan port **koneksi** (baris *IP address & Port*). Jangan tertukar.

### Troubleshooting

| Gejala | Solusi |
|---|---|
| Dropdown IP kosong | HP belum satu WiFi, atau Wireless debugging mati → klik *Refresh IP* |
| `adb pair` gagal | Port pairing salah / QR kedaluwarsa → buka ulang menu pairing di HP |
| `adb devices` kosong / offline | Port koneksi berubah (HP restart) → klik *Refresh IP* + ulangi |
| Jendela tidak muncul | Pastikan Windows 64-bit; coba reinstall dari Setup.exe |

## Untuk Pengembang

Struktur:

```
.
├── ADB QR/             <- isi aplikasi: exe + adb.exe + DLL
├── Output/             <- hasil installer (di-release ke GitHub)
├── src/                <- source Python
├── app.ico             <- logo aplikasi & installer
├── installer.iss       <- script Inno Setup
└── README.md
```

Build ulang (butuh Python 3.10+, `qrcode`, `Pillow`, `pyinstaller`, Inno Setup 7):

```bash
pip install qrcode pillow pyinstaller
pyinstaller --onefile --noconsole --name "ADB QR" --icon app.ico src/adb-qr-pair-gui.py
# salin hasil dist/ADB QR.exe ke folder ADB QR/ bersama adb.exe + DLL
ISCC installer.iss      # hasil: Output/ADB QR Setup.exe
```

## Lisensi

MIT — lihat [LICENSE](LICENSE).
