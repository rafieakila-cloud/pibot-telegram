# PIBOT Telegram Edition

PIBOT multifungsi yang jalan di **Telegram** — bisa dipanggil dari mana saja lewat HP.
Memakai **Telegram Bot API** lewat `urllib` (stdlib), tanpa pip install.

## Persiapan (sekali)
1. Di Telegram, cari **@BotFather**
2. Ketik `/newbot`, ikuti instruksi
3. Simpan token seperti `123456:ABCdef...`

## Jalankan
Windows PowerShell:
```powershell
cd C:\Users\rafie\OneDrive\Documents\opendode\pibot_tg
python bot.py
```
WSL:
```bash
cd /mnt/c/Users/rafie/OneDrive/Documents/opendode/pibot_tg
python3 bot.py
```
Saat pertama kali, masukkan token. Token disimpan di `.tgkey` (masked, chmod 600).

## Biar tetap jalan walau terminal ditutup
Pertama kali (simpan token):
```bash
python3 bot.py   # masukkan token, lalu Ctrl+C
```
Selanjutnya jalankan background:
```bash
bash start.sh    # bot jalan terus di background
bash stop.sh     # hentikan
```
Log ada di `bot.log`. Bot tetap hidup walau terminal WSL ditutup — sampai kamu
`bash stop.sh`, `wsl --shutdown`, atau Windows restart. Untuk **24/7 beneran**,
bot harus dipasang di server/cloud (bisa saya bantu nanti).

## Perintah Telegram
| Perintah | Fungsi |
|---|---|
| `/start` | Daftar sebagai pemilik + bantuan |
| `/help` | Daftar perintah |
| `/chat <teks>` | Tanya AI (Bahasa Indonesia, rapi) |
| `/newchat` | Hapus ingatan, mulai percakapan baru |
| `/close` | Hapus SEMUA chat & pesan, tanpa tersisa |
| `/ip <domain>` | Cari alamat IP |
| `/port <host>` | Scan port milik sendiri |
| `/whois <domain>` | Info domain publik |
| `/sherlock <user>` | Cek username publik |
| `/passgen [n]` | Password acak |
| `/frog` | Info Frog Bisilium |
| `/status` | Status perangkat |
| `/photo` | Kirim foto profil PIBOT ke chat |
| `/pagi` | 3 pesan bangun tidur variatif, lalu selesai |
| **Kirim foto soal** | AI vision jawab PR |
| `/exit` | Hentikan bot (pemilik saja) |

## Keamanan
- Hanya **pemilik** (userId pertama yang `/start`) yang dilayani
- Token disimpan lokal, tidak pernah ditampilkan penuh
- AI memakai key OpenRouter dari `pibot/.key`

## Thinking animation
Saat AI memproses, Telegram menampilkan:
```
[ THINKING ░░░ ] → [ THINKING ▒▒▒ ] → [ THINKING ▓▓▓ ] → [ THINKING ███ ]
```
Cepat (0,35 detik/frame), lalu diganti jawaban akhir. Ada juga status "typing" bawaan Telegram.

## Format rapi & profesional
- Tanpa `***`, markdown, atau simbol dekoratif
- Paham maksud walau kamu **typo**
- Jawaban lengkap (tanpa limit buatan), ringkas, Bahasa Indonesia

## Deploy cloud GRATIS (biar bisa dibawa ke sekolah)
1. Pastikan repo sudah di GitHub
2. Buka https://dashboard.render.com → **New → Background Worker**
3. Pilih repo → branch → setting diisi otomatis dari `render.yaml`
4. Di **Environment**, tambahkan 3 variable:

| Key | Value |
|---|---|
| `TELEGRAM_TOKEN` | token dari @BotFather |
| `OWNER_ID` | angka userID kamu (lihat di `owner.json`) |
| `OPENROUTER_KEY` | key OpenRouter kamu (dari `pibot/.key`) |

5. Klik **Create Background Worker**
6. Setelah `Live`, buka Telegram HP → `/start` ke bot → langsung jalan 24/7

Bot jalan di cloud, nggak perlu laptop nyala. Free tier Render bisa tidur saat idle,
tapi bot bangun lagi saat ada pesan masuk. Catatan: free tier bisa spin-down —
kalau mau selalu aktif, bisa pakai upgrade paid atau host lain.

File `.tgkey`, `owner.json`, `bot.log` sudah ada di `.gitignore` (nggak ikut ke GitHub).
