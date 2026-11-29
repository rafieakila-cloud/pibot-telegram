#!/usr/bin/env bash
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"

if [ ! -f "$DIR/.tgkey" ]; then
    echo "[!] Token belum ada. Jalankan dulu: python3 $DIR/bot.py"
    echo "    Masukkan token @BotFather sekali, lalu simpan otomatis."
    exit 1
fi

if [ -f "$DIR/bot.pid" ] && kill -0 "$(cat "$DIR/bot.pid")" 2>/dev/null; then
    echo "[!] Bot sudah jalan (PID $(cat "$DIR/bot.pid"))"
    exit 0
fi

nohup python3 "$DIR/bot.py" > "$DIR/bot.log" 2>&1 &
echo $! > "$DIR/bot.pid"
echo "[+] PIBOT Telegram jalan background (PID $(cat "$DIR/bot.pid"))"
echo "    Log: $DIR/bot.log"
sleep 2
tail -5 "$DIR/bot.log" 2>/dev/null || true
