#!/usr/bin/env bash
DIR="$(cd "$(dirname "$0")" && pwd)"
if [ -f "$DIR/bot.pid" ]; then
    PID=$(cat "$DIR/bot.pid")
    if kill -0 "$PID" 2>/dev/null; then
        kill "$PID"
        echo "[+] Bot dihentikan (PID $PID)"
    else
        echo "[!] Bot tidak jalan"
    fi
    rm -f "$DIR/bot.pid"
else
    echo "[!] Tidak ada file bot.pid"
fi
