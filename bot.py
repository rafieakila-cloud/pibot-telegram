#!/usr/bin/env python3
"""PIBOT Telegram - PIBOT multifungsi lewat Telegram Bot API (stdlib saja)."""

import base64
import hashlib
import json
import os
import re
import socket
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TG_KEY = ROOT / ".tgkey"
OR_KEY = ROOT.parent / "pibot" / ".key"
OWNER_FILE = ROOT / "owner.json"

sys.path.insert(0, str(ROOT.parent / "pibot"))
try:
    import features as pf
except Exception:
    pf = None

TOKEN = ""
OFFSET = 0
OWNER = None


def out(t):
    print(t, flush=True)


def clean(text):
    """Bersihkan markdown/asterisk dari jawaban AI."""
    return str(text).replace("*", "").replace("`", "").strip()


SYSTEM = ("Kamu adalah PIBOT, asisten AI profesional. Jawab Bahasa Indonesia "
          "yang rapi, jelas, dan singkat. Jangan pakai tanda bintang, markdown, "
          "atau simbol dekoratif. Pahami maksud pengguna walau ada salah ketik "
          "(typo), lalu jawab sesuai niatnya. Jawab LANGSUNG topik yang disebut "
          "pengguna (misal Ethereum). JANGAN meminta pengguna memilih topik lain, "
          "jangan mengulang pertanyaan, jangan berkata 'bahas ini' atau 'ini ini'. "
          "Gunakan baris bernomor bila perlu. Berikan penjelasan lengkap namun ringkas.")

HISTORY = {}
MSGIDS = {}


def history_for(chat):
    return HISTORY.setdefault(chat, [])


def tok():
    global TOKEN
    env = os.environ.get("TELEGRAM_TOKEN", "").strip()
    if env:
        TOKEN = env
        out("[+] Token dari environment (mode cloud).")
        return True
    if TG_KEY.exists():
        saved = TG_KEY.read_text(encoding="utf-8").strip()
        masked = saved[:6] + "••••" + saved[-4:] if len(saved) > 10 else saved
        out(f"[?] Token tersimpan: {masked}")
        try:
            a = input("Pakai? (y/n): ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            a = "y"
        if a in ("y", "ya", ""):
            TOKEN = saved
            return True
    try:
        val = input("Masukkan token bot Telegram dari @BotFather: ").strip()
    except (EOFError, KeyboardInterrupt):
        val = ""
    if val:
        TOKEN = val
        TG_KEY.write_text(val, encoding="utf-8")
        try:
            os.chmod(TG_KEY, 0o600)
        except Exception:
            pass
        return True
    return False


def api(method, params=None):
    url = f"https://api.telegram.org/bot{TOKEN}/{method}"
    data = urllib.parse.urlencode(params or {}).encode("utf-8")
    req = urllib.request.Request(url, data=data)
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode("utf-8"))


def api_upload(method, params, field, path):
    """Kirim file ke Bot API (multipart), untuk setChatPhoto."""
    boundary = "----PIBOTBoundary7d9"
    body = []
    for k, v in (params or {}).items():
        body.append((f"--{boundary}\r\n"
                     f'Content-Disposition: form-data; name="{k}"\r\n\r\n'
                     f"{v}\r\n").encode())
    body.append((f"--{boundary}\r\n"
                 f'Content-Disposition: form-data; name="{field}"; '
                 'filename="pibot.png"\r\n'
                 'Content-Type: image/png\r\n\r\n').encode())
    body.append(Path(path).read_bytes())
    body.append(f"\r\n--{boundary}--\r\n".encode())
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{TOKEN}/{method}",
        data=b"".join(body),
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def set_profile(chat):
    photo = ROOT / "pibot_profile.png"
    if not photo.exists():
        return False
    try:
        return bool(api_upload("setChatPhoto", {"chat_id": chat},
                               "photo", photo).get("ok"))
    except Exception as exc:
        out(f"[!] setChatPhoto gagal: {exc}")
        return False


def send(chat_id, text):
    # teks rapi, tanpa markdown supaya nggak error
    for i in range(0, len(text), 3900):
        r = api("sendMessage", {"chat_id": chat_id, "text": text[i:i + 3900]})
        mid = r.get("result", {}).get("message_id")
        if mid:
            MSGIDS.setdefault(chat_id, []).append(mid)


def send_thinking(chat_id):
    api("sendChatAction", {"chat_id": chat_id, "action": "typing"})
    r = api("sendMessage", {"chat_id": chat_id, "text": "[ THINKING ░░░ ]"})
    return r.get("result", {}).get("message_id")


def stop_thinking(chat_id, msg_id, text):
    api("sendChatAction", {"chat_id": chat_id, "action": "typing"})
    if msg_id:
        try:
            api("editMessageText", {"chat_id": chat_id, "message_id": msg_id,
                                    "text": text})
            return
        except Exception:
            pass
    send(chat_id, text)


THINK_FRAMES = ["[ THINKING ░░░ ]", "[ THINKING ▒▒▒ ]",
                "[ THINKING ▓▓▓ ]", "[ THINKING ███ ]"]


def animate(chat_id, msg_id, stop):
    i = 0
    while not stop.is_set():
        if msg_id:
            try:
                api("editMessageText", {"chat_id": chat_id, "message_id": msg_id,
                                        "text": THINK_FRAMES[i % 4]})
            except Exception:
                pass
        i += 1
        stop.wait(0.35)


def openrouter_key():
    env = os.environ.get("OPENROUTER_KEY", "").strip()
    if env:
        return env
    return OR_KEY.read_text(encoding="utf-8").strip() if OR_KEY.exists() else ""


def openrouter(messages, model="openrouter/auto"):
    key = openrouter_key()
    if not key:
        return "[!] API key OpenRouter belum ada. Jalankan PIBOT dulu dan /apikey."
    body = {"model": model, "messages": messages}
    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Authorization": "Bearer " + key,
                 "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            d = json.loads(r.read().decode("utf-8"))
        return clean(d["choices"][0]["message"]["content"])
    except Exception as exc:
        return f"[ ERROR ] {exc}"


def vision_answer(file_id, question):
    key = openrouter_key()
    if not key:
        return "[!] API key OpenRouter belum ada."
    info = api("getFile", {"file_id": file_id})
    path = info.get("result", {}).get("file_path")
    if not path:
        return "[!] File foto tidak ditemukan."
    url = f"https://api.telegram.org/file/bot{TOKEN}/{path}"
    with urllib.request.urlopen(url, timeout=30) as r:
        b64 = base64.b64encode(r.read()).decode()
    q = question or "Jawab soal pada foto ini. Jelaskan langkahnya dengan Bahasa Indonesia."
    body = {
        "model": "openai/gpt-4o-mini",
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": q},
            {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + b64}},
        ]}],
    }
    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Authorization": "Bearer " + key,
                 "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            d = json.loads(r.read().decode("utf-8"))
        return clean(d["choices"][0]["message"]["content"])
    except Exception as exc:
        return f"[ ERROR ] {exc}"


HELP = """PIBOT // Telegram Edition
Ketik perintah atau langsung ketik kalimat untuk chat AI.

/start      mulai
/help       daftar perintah
/chat <teks>  tanya AI (Bahasa Indonesia)
/newchat      hapus ingatan percakapan, mulai baru
/close        hapus SEMUA chat & pesan, tanpa tersisa
/ip <domain>  cari alamat IP
/port <host>  scan port (milik sendiri)
/whois <domain>  info domain publik
/sherlock <user>  cek username publik
/passgen [n]  buat password acak
/frog       info Frog Bisilium
/status     status perangkat
/token <token PIBOT>  cek token dari Pibot Console Token
/pagi       3 pesan bangun tidur variatif, lalu selesai
Kirim FOTO soal  -> AI jawab (PR)
/exit       hentikan bot (pemilik saja)
"""


def verify_pibot_token(value):
    """Cek token yang dibuat Pibot Console Token (file cermin)."""
    p = ROOT / "pibot_tokens.json"
    if not p.exists():
        return "TIDAK ADA", None
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return "GAGAL DIBACA", None
    h = hashlib.sha256(value.strip().encode()).hexdigest()
    rec = data.get(h)
    if not rec:
        return "TIDAK DIKENAL", None
    if not rec.get("aktif"):
        return "DICABUT", rec
    exp = rec.get("expired", 0)
    if exp and time.time() > exp:
        return "KEDALUWARSA", rec
    return "AKTIF", rec


def status_text():
    h = socket.gethostname()
    u = os.environ.get("USER") or os.environ.get("USERNAME", "-")
    return f"PIBOT STATUS\nHost     : {h}\nUser     : {u}\nMode     : Telegram\nAI       : openrouter/auto\nOwner    : {OWNER}"


PAGI_POOL = [
    "Selamat pagi! Matahari sudah naik, saatnya bangun.",
    "Bangun bang! Kopi sudah menunggu, hari ini punya rencana besar.",
    "Pukul tujuh. Jangan tunda lagi — mulai sekarang.",
    "Selamat pagi. Tarik napas, buka jendela, biar cahaya masuk.",
    "Bangun... eksperimen menunggu kamu hari ini.",
    "Pagi! Kucing sudah menunggu sarapan, kamu juga harus bangun.",
]


def morning_messages():
    res = openrouter([{"role": "system",
                       "content": "Kamu adalah asisten pagi. Berikan TEPAT "
                       "3 baris pesan bangun tidur Bahasa Indonesia yang "
                       "variatif, singkat, dan berbeda satu sama lain. "
                       "Tanpa nomor, tanpa tanda bintang."},
                      {"role": "user", "content": "pesan pagi"}])
    lines = [l.strip("- –—* ") for l in res.splitlines() if l.strip()]
    if len(lines) >= 3:
        return lines[:3]
    import random
    return random.sample(PAGI_POOL, 3)


def morning_sequence(chat):
    send(chat, "[ PAGI ] Menyiapkan tiga pesan bangun tidur...")
    for i, msg in enumerate(morning_messages(), 1):
        time.sleep(2)
        send(chat, f"{i}/3  {msg}")
    time.sleep(1)
    send(chat, "[ SELESAI ] Selamat pagi. Semoga harimu menyenangkan.")
    return True


def handle(msg):
    global OWNER
    chat = msg.get("chat", {}).get("id")
    if chat is None:
        return
    if msg.get("message_id"):
        MSGIDS.setdefault(chat, []).append(msg["message_id"])
    text = (msg.get("text") or "").strip()
    low = text.lower()

    if OWNER is None and low.startswith("/start"):
        OWNER = chat
        OWNER_FILE.write_text(json.dumps({"owner": chat}), encoding="utf-8")
        send(chat, "[+] Kamu terdaftar sebagai pemilik bot.\n\n" + HELP)
        return
    if OWNER is not None and chat != OWNER:
        send(chat, "[!] Bot ini hanya untuk pemiliknya.")
        return

    if msg.get("photo"):
        mid = send_thinking(chat)
        stop = threading.Event()
        anim = threading.Thread(target=animate, args=(chat, mid, stop), daemon=True)
        anim.start()
        ans = vision_answer(msg["photo"][-1]["file_id"],
                            text if text and not text.startswith("/") else None)
        stop.set()
        anim.join(timeout=1)
        stop_thinking(chat, mid, "JAWABAN PR\n\n" + ans)
        return
    if not text:
        return
    if low.startswith("/start"):
        send(chat, HELP)
    elif low.startswith("/help"):
        send(chat, HELP)
    elif low.startswith("/token "):
        status, rec = verify_pibot_token(text[7:].strip())
        if rec:
            send(chat, f"TOKEN PIBOT\nStatus : {status}\nNama   : {rec.get('nama')}\n"
                       f"Jenis  : {rec.get('jenis')}\nDikenali: YA")
        else:
            send(chat, f"TOKEN PIBOT\nStatus : {status}\nDikenali: TIDAK")
    elif low.startswith("/exit"):
        send(chat, "[ KELUAR ] Bot dihentikan.")
        return "stop"
    elif low in ("/pagi", "/pagi ", "pagi"):
        morning_sequence(chat)
    elif low.startswith("/photo"):
        photo = ROOT / "pibot_profile.png"
        ok = set_profile(chat)
        if ok:
            send(chat, "[+] Foto profil dipasang.")
        else:
            try:
                api_upload("sendPhoto", {"chat_id": chat,
                                         "caption": "Foto profil PIBOT"},
                           "photo", photo)
                send(chat, "[!] Avatar asli perlu @BotFather -> /setuserpic. "
                           "Ini fotonya sudah dikirim ke chat.")
            except Exception as exc:
                send(chat, f"[!] Gagal kirim foto: {exc}")
    elif low.startswith("/status"):
        send(chat, status_text())
    elif low.startswith("/ip "):
        domain = text[4:].strip()
        try:
            ips = []
            for i in socket.getaddrinfo(domain, None):
                a = i[4][0]
                if a not in ips:
                    ips.append(a)
            send(chat, f"IP {domain}\n" + "\n".join(ips[:10]))
        except Exception as exc:
            send(chat, f"[!] {exc}")
    elif low.startswith("/port "):
        host = text[6:].strip()
        if pf:
            r = pf.port_scan(host)
            send(chat, f"PORT SCAN {host}\n" + "\n".join(f"{k}: {v}" for k, v in r.items()))
        else:
            send(chat, "[!] Modul fitur tidak tersedia.")
    elif low.startswith("/whois "):
        d = text[7:].strip()
        if pf:
            r = pf.rdap(d)
            send(chat, "\n".join(f"{k}: {v}" for k, v in r.items()))
        else:
            send(chat, "[!] Modul fitur tidak tersedia.")
    elif low.startswith("/sherlock "):
        u = text[10:].strip()
        if pf:
            r = pf.sherlock(u)
            send(chat, "\n".join(f"{k}: {v}" for k, v in r.items()))
        else:
            send(chat, "[!] Modul fitur tidak tersedia.")
    elif low.startswith("/passgen"):
        n = 16
        parts = text.split()
        if len(parts) > 1 and parts[1].isdigit():
            n = int(parts[1])
        if pf:
            pwd = pf.passgen(n)
            send(chat, f"PASSWORD\n{pwd}\n\n{'\n'.join(f'{k}: {v}' for k, v in pf.password_strength(pwd).items())}")
        else:
            send(chat, "[!] Modul fitur tidak tersedia.")
    elif low.startswith("/frog"):
        if pf:
            r = pf.frog_info()
            send(chat, "\n".join(f"{k}: {v}" for k, v in r.items()))
        else:
            send(chat, "[!] Modul fitur tidak tersedia.")
    elif low.startswith("/newchat") or low.startswith("/reset"):
        HISTORY.pop(chat, None)
        send(chat, "[+] Chat baru dimulai. Riwayat percakapan dihapus.")
    elif low.startswith("/close"):
        ids = list(MSGIDS.get(chat, []))
        for mid in ids:
            try:
                api("deleteMessage", {"chat_id": chat, "message_id": mid})
            except Exception:
                pass
        HISTORY.pop(chat, None)
        MSGIDS[chat] = []
        r = api("sendMessage", {"chat_id": chat,
                                "text": "[+] Semua chat dihapus. Tidak tersisa."})
        confirm = r.get("result", {}).get("message_id")
        if confirm:
            def hapus_konfirmasi():
                time.sleep(1.5)
                try:
                    api("deleteMessage", {"chat_id": chat, "message_id": confirm})
                except Exception:
                    pass
            threading.Thread(target=hapus_konfirmasi, daemon=True).start()
    elif low.startswith("/chat "):
        q = text[6:].strip()
        if not q:
            send(chat, "[!] Ketik: /chat <pertanyaan>")
            return None
        h = history_for(chat)
        h.append({"role": "user", "content": q})
        mid = send_thinking(chat)
        stop = threading.Event()
        anim = threading.Thread(target=animate, args=(chat, mid, stop), daemon=True)
        anim.start()
        ans = openrouter([{"role": "system", "content": SYSTEM}] + h[-20:])
        h.append({"role": "assistant", "content": ans})
        del h[:-20]
        stop.set()
        anim.join(timeout=1)
        stop_thinking(chat, mid, ans)
    else:
        h = history_for(chat)
        h.append({"role": "user", "content": text})
        mid = send_thinking(chat)
        stop = threading.Event()
        anim = threading.Thread(target=animate, args=(chat, mid, stop), daemon=True)
        anim.start()
        ans = openrouter([{"role": "system", "content": SYSTEM}] + h[-20:])
        h.append({"role": "assistant", "content": ans})
        del h[:-20]
        stop.set()
        anim.join(timeout=1)
        stop_thinking(chat, mid, ans)
    return None


def main():
    global OFFSET, OWNER
    if not tok():
        out("[!] Perlu token bot dari @BotFather.")
        return
    env_owner = os.environ.get("OWNER_ID", "").strip()
    if env_owner.isdigit():
        OWNER = int(env_owner)
        out("[+] Owner dari environment (mode cloud).")
    elif OWNER_FILE.exists():
        try:
            OWNER = json.loads(OWNER_FILE.read_text(encoding="utf-8")).get("owner")
        except Exception:
            OWNER = None
    out("[+] PIBOT Telegram berjalan. Tekan Ctrl+C untuk berhenti.")
    while True:
        try:
            data = api("getUpdates", {"offset": OFFSET, "timeout": 10})
            for upd in data.get("result", []):
                OFFSET = upd["update_id"] + 1
                msg = upd.get("message") or upd.get("edited_message")
                if not msg:
                    continue
                result = handle(msg)
                if result == "stop":
                    out("[ KELUAR ]")
                    return
        except KeyboardInterrupt:
            out("[ KELUAR ]")
            return
        except urllib.error.HTTPError as exc:
            if exc.code in (401, 404):
                out(f"[!] Token tidak valid (HTTP {exc.code}). Cek lagi token @BotFather.")
                return
            out(f"[!] HTTP {exc.code}")
            time.sleep(3)
        except Exception as exc:
            out(f"[!] {type(exc).__name__}: {exc}")
            time.sleep(3)


if __name__ == "__main__":
    main()
