#!/usr/bin/env python3
import os, re, html, json, time, shutil, threading, subprocess, urllib.request, urllib.parse
from datetime import datetime

TOKEN = os.environ.get("TELEGRAM_TOKEN", "")
OWNER_ID = str(os.environ.get("CHAT_ID", "")).strip()
GROUP_ID = str(os.environ.get("GROUP_CHAT_ID", "")).strip()
GROUP_THREAD_ID = str(os.environ.get("GROUP_THREAD_ID", "")).strip()
OR_KEY = os.environ.get("OPENROUTER_API_KEY", "")
OR_MODEL = os.environ.get("OPENROUTER_MODEL", "recursive/flint-latest:free")
HDD_PATHS = ["/mnt/hdd_35", "/mnt/hdd_25"]
WATCH_DIRS = {"HDD_35": "/mnt/hdd_35/cloud_data", "HDD_25": "/mnt/hdd_25/cloud_data"}

def allowed_chats():
    return {c for c in (OWNER_ID, GROUP_ID) if c}

def notify_targets():
    return [c for c in (OWNER_ID, GROUP_ID) if c]

def run(cmd):
    return subprocess.run(cmd, shell=True, text=True, capture_output=True).stdout.strip()

def bar(pct, width=10):
    pct = max(0.0, min(100.0, float(pct or 0)))
    filled = int(round((pct / 100.0) * width))
    return "█" * filled + "░" * (width - filled)

def fmt_size(num):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(num) < 1024.0:
            return f"{num:.1f} {unit}" if unit != "B" else f"{int(num)} B"
        num /= 1024.0
    return f"{num:.1f} PB"

def cpu_temp():
    raw = run("cat /sys/class/thermal/thermal_zone0/temp 2>/dev/null")
    return f"{int(raw) / 1000:.1f}°C" if raw.isdigit() else "N/A"

def tg_api(method, payload, timeout=15):
    url = f"https://api.telegram.org/bot{TOKEN}/{method}"
    data = urllib.parse.urlencode(payload).encode("utf-8")
    return urllib.request.urlopen(urllib.request.Request(url, data=data), timeout=timeout)

def setup_commands():
    cmds = [
        {"command": "menu", "description": "HUD Control Center"},
        {"command": "status", "description": "System Telemetry & Temp"},
        {"command": "hdd", "description": "Storage Array Matrix"},
        {"command": "files", "description": "Recent Uploaded Files"},
        {"command": "docker", "description": "Active Node Containers"},
        {"command": "soc", "description": "CrowdSec Threat Shield"},
        {"command": "logs", "description": "Live Container Log Stream"},
        {"command": "ask", "description": "Query D4xlenSEC AI"},
        {"command": "chatid", "description": "Get Current Chat/Group ID"},
    ]
    try:
        tg_api("setMyCommands", {"commands": json.dumps(cmds)})
    except Exception:
        pass

def main_menu_kb():
    return {
        "inline_keyboard": [
            [{"text": "⚡ TELEMETRY", "callback_data": "status"}, {"text": "▓▒ STORAGE", "callback_data": "hdd"}],
            [{"text": "▣ DOCKER", "callback_data": "docker"}, {"text": "▲ SOC SHIELD", "callback_data": "soc"}],
            [{"text": "▤ RECENT FILES", "callback_data": "files"}, {"text": "▤ LIVE LOGS", "callback_data": "logs_menu"}],
            [{"text": "⏏ EJECT 3.5\"", "callback_data": "ask_eject_hdd_35"}, {"text": "⏏ EJECT 2.5\"", "callback_data": "ask_eject_hdd_25"}],
        ]
    }

def md_to_tg_html(text):
    text = html.escape(text)
    text = re.sub(r'```[\w]*\n?(.*?)```', r'<pre>\1</pre>', text, flags=re.S)
    text = re.sub(r'^#{1,3}\s*(.+)$', r'<b>▸ \1</b>', text, flags=re.M)
    text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)
    text = re.sub(r'`([^`]+)`', r'<code>\1</code>', text)
    text = re.sub(r'^\s*[-*]\s+', '› ', text, flags=re.M)
    return text

def send_tg(chat_id, text, is_html=False, reply_markup=None, thread_id=None):
    if not TOKEN or not chat_id:
        return
    payload = {"chat_id": chat_id, "text": text[:3900]}
    if thread_id is not None:
        payload["message_thread_id"] = int(thread_id)
    elif GROUP_ID and str(chat_id) == GROUP_ID and GROUP_THREAD_ID.isdigit():
        payload["message_thread_id"] = int(GROUP_THREAD_ID)
    if is_html:
        payload["parse_mode"] = "HTML"
    if reply_markup:
        payload["reply_markup"] = json.dumps(reply_markup)
    try:
        tg_api("sendMessage", payload)
    except Exception:
        if is_html:
            payload.pop("parse_mode", None)
            payload["text"] = html.unescape(re.sub(r'<[^>]+>', '', payload["text"]))
            try:
                tg_api("sendMessage", payload)
            except Exception:
                pass

def broadcast(text, is_html=False, reply_markup=None):
    for cid in notify_targets():
        send_tg(cid, text, is_html=is_html, reply_markup=reply_markup)

def answer_cb(cb_id, text=""):
    try:
        p = {"callback_query_id": cb_id}
        if text:
            p["text"] = text
            p["show_alert"] = "true"
        tg_api("answerCallbackQuery", p)
    except Exception:
        pass

def ask_ai(prompt):
    if not OR_KEY:
        return "OPENROUTER_API_KEY belum diisi di /opt/ai-sentinel/.env"
    url = "https://openrouter.ai/api/v1/chat/completions"
    payload = json.dumps({
        "model": OR_MODEL,
        "messages": [
            {"role": "system", "content": "Kamu D4xlenSEC AI, operator sysadmin & cybersecurity defensif untuk server Debian (RAM 6GB, 2 HDD eksternal). Jawab tegas, ringkas, taktis, pakai poin pendek dalam bahasa Indonesia. Jangan gunakan tabel markdown."},
            {"role": "user", "content": prompt}
        ]
    }).encode("utf-8")
    headers = {
        "Authorization": f"Bearer {OR_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "http://debian-server",
        "X-Title": "D4xlenSEC Cyber Sentinel"
    }
    req = urllib.request.Request(url, data=payload, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data["choices"][0]["message"]["content"]
    except Exception as e:
        return f"UPLINK ERROR :: {e}"

def scan_cloud_files():
    snap = {}
    for label, root in WATCH_DIRS.items():
        if not os.path.isdir(root):
            continue
        if run(f"mountpoint -q {os.path.dirname(root)} && echo YES || echo NO") != "YES":
            continue
        try:
            for dirpath, dirnames, filenames in os.walk(root):
                dirnames[:] = [d for d in dirnames if d != "lost+found"]
                for fn in filenames:
                    fp = os.path.join(dirpath, fn)
                    try:
                        st = os.stat(fp)
                        rel = os.path.relpath(fp, root)
                        snap[f"{label}::/{rel}"] = (st.st_size, int(st.st_mtime))
                    except OSError:
                        pass
        except OSError:
            pass
    return snap

def file_watcher_loop():
    prev = scan_cloud_files()
    while True:
        time.sleep(60)
        curr = scan_cloud_files()
        added = [k for k in curr if k not in prev]
        modified = [k for k in curr if k in prev and curr[k] != prev[k]]
        deleted = [k for k in prev if k not in curr]

        events = []
        for k in added[:10]:
            disk, path = k.split("::", 1)
            sz, mt = curr[k]
            dt = datetime.fromtimestamp(mt).strftime("%Y-%m-%d %H:%M:%S")
            events.append(f"[NEW] {disk} {path}\n      SIZE: {fmt_size(sz)} | {dt}")
        for k in modified[:10]:
            disk, path = k.split("::", 1)
            sz, mt = curr[k]
            dt = datetime.fromtimestamp(mt).strftime("%Y-%m-%d %H:%M:%S")
            events.append(f"[MOD] {disk} {path}\n      SIZE: {fmt_size(sz)} | {dt}")
        for k in deleted[:10]:
            disk, path = k.split("::", 1)
            dt = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            events.append(f"[DEL] {disk} {path}\n      TIME: {dt}")

        if events:
            send_text = (
                "<b>◢ FILE // STORAGE ACTIVITY ◣</b>\n"
                f"<pre>{html.escape(chr(10).join(events))}</pre>"
            )
            broadcast(send_text, is_html=True, reply_markup=main_menu_kb())
        prev = curr

def recent_files_text(limit=10):
    snap = scan_cloud_files()
    if not snap:
        return "BELUM ADA FILE DI CLOUD_DATA"
    items = sorted(snap.items(), key=lambda x: x[1][1], reverse=True)[:limit]
    rows = []
    for k, (sz, mt) in items:
        disk, path = k.split("::", 1)
        dt = datetime.fromtimestamp(mt).strftime("%Y-%m-%d %H:%M")
        rows.append(f"{dt} | {disk} | {fmt_size(sz):>8}\n  {path}")
    return "\n".join(rows)

def collect_status():
    issues, raw_lines, hud_lines = [], [], []
    t, u, _ = shutil.disk_usage("/")
    pct_ssd = round((u / t) * 100, 1)
    raw_lines.append(f"SSD {pct_ssd}%")
    hud_lines.append(f"SSD    [{bar(pct_ssd)}] {pct_ssd:>5.1f}%")
    if pct_ssd > 85:
        issues.append(f"SSD kritis ({pct_ssd}%)")

    for p in HDD_PATHS:
        label = "HDD35 " if "35" in p else "HDD25 "
        if run(f"mountpoint -q {p} && echo YES || echo NO") == "YES":
            ht, hu, _ = shutil.disk_usage(p)
            hp = round((hu / ht) * 100, 1)
            raw_lines.append(f"{label.strip()} {hp}%")
            hud_lines.append(f"{label} [{bar(hp)}] {hp:>5.1f}%")
            if hp > 90:
                issues.append(f"{label.strip()} kritis ({hp}%)")
        else:
            raw_lines.append(f"{label.strip()} OFFLINE")
            hud_lines.append(f"{label} [░░░░░░░░░░] OFFLINE")

    mem = float(run("free -m | awk 'NR==2{printf \"%.1f\", $3*100/$2 }'") or 0)
    raw_lines.append(f"RAM {mem}%")
    hud_lines.append(f"RAM    [{bar(mem)}] {mem:>5.1f}%")
    if mem > 85:
        issues.append(f"RAM tinggi ({mem}%)")

    temp = cpu_temp()
    load = run("uptime | awk -F'load average:' '{print $2}'").strip().split(",")[0].strip()
    up = run("uptime -p").replace("up ", "")
    ssh_fails = int(run("journalctl -u ssh --since '10 min ago' 2>/dev/null | grep -i 'failed' | wc -l") or 0)
    if ssh_fails >= 5:
        issues.append(f"Brute-force SSH terdeteksi ({ssh_fails}x / 10m)")

    exited = run("docker ps -a --filter 'status=exited' --format '{{.Names}}'")
    if exited:
        issues.append(f"Container DOWN: {exited}")

    hud_lines.append("")
    hud_lines.append(f"TEMP   :: {temp:<10} LOAD :: {load}")
    hud_lines.append(f"UPTIME :: {up}")
    hud_lines.append(f"SSH 10m:: {ssh_fails} FAIL")
    if exited:
        hud_lines.append(f"DOWN   :: {exited}")

    raw_lines.append(f"TEMP {temp}, SSH_FAIL {ssh_fails}")
    return hud_lines, raw_lines, issues

def do_action(chat_id, user_id, action, arg="", thread_id=None):
    if not OWNER_ID or str(user_id) != OWNER_ID:
        return
    ts = datetime.now().strftime("%H:%M:%S")
    if action == "chatid":
        info = f"CHAT_ID   :: {chat_id}"
        if thread_id is not None:
            info += f"\nTHREAD_ID :: {thread_id}"
        send_tg(chat_id, f"<pre>{info}</pre>", is_html=True, thread_id=thread_id)
    elif action in ("menu", "start", "help"):
        cs = run("systemctl is-active crowdsec").upper()
        send_tg(chat_id,
            "<b>◢ D4xlenSEC // NEURAL SENTINEL ◣</b>\n"
            "<pre>"
            f"NODE   :: debian-server\n"
            f"SHIELD :: {cs}\n"
            f"WATCH  :: HDD35 + HDD25\n"
            f"TIME   :: {ts} WIB"
            "</pre>\n"
            "<i>Pilih modul kontrol di bawah. Di grup gunakan</i> <code>/ask &lt;pertanyaan&gt;</code>.",
            is_html=True, reply_markup=main_menu_kb(), thread_id=thread_id
        )
    elif action == "status":
        hud, _, issues = collect_status()
        state = "▲ WARN" if issues else "● NOMINAL"
        send_tg(chat_id, f"<b>◢ SYS // TELEMETRY ◣</b>  <code>{state}</code>\n<pre>{html.escape(chr(10).join(hud))}</pre>", is_html=True, reply_markup=main_menu_kb(), thread_id=thread_id)
    elif action == "hdd":
        out = html.escape(run("df -h / /mnt/hdd_35 /mnt/hdd_25 2>/dev/null"))
        send_tg(chat_id, f"<b>◢ DISK // STORAGE ARRAY ◣</b>\n<pre>{out}</pre>", is_html=True, reply_markup=main_menu_kb(), thread_id=thread_id)
    elif action == "files":
        out = html.escape(recent_files_text(10))
        send_tg(chat_id, f"<b>◢ FILE // RECENT UPLOADS ◣</b>\n<pre>{out}</pre>", is_html=True, reply_markup=main_menu_kb(), thread_id=thread_id)
    elif action == "docker":
        out = html.escape(run("docker ps -a --format 'table {{.Names}}\\t{{.Status}}'"))
        send_tg(chat_id, f"<b>◢ CORE // DOCKER NODES ◣</b>\n<pre>{out}</pre>", is_html=True, reply_markup=main_menu_kb(), thread_id=thread_id)
    elif action == "soc":
        cs = run("systemctl is-active crowdsec").upper()
        bouncer = run("systemctl is-active crowdsec-firewall-bouncer").upper()
        f2b = run("fail2ban-client status sshd 2>/dev/null | grep 'Currently banned' | awk '{print $NF}'") or "0"
        bans = html.escape(run("cscli decisions list 2>/dev/null | head -n 12") or "NO ACTIVE BANS")
        send_tg(chat_id,
            f"<b>◢ NET // D4xlenSEC SOC SHIELD ◣</b>\n"
            f"<pre>CROWDSEC :: {cs}\nBOUNCER  :: {bouncer}\nF2B BAN  :: {f2b} IP</pre>\n"
            f"<b>▸ ACTIVE DECISIONS</b>\n<pre>{bans}</pre>",
            is_html=True, reply_markup=main_menu_kb(), thread_id=thread_id
        )
    elif action == "logs_menu":
        names = [n for n in run("docker ps -a --format '{{.Names}}'").splitlines() if n.strip()]
        kb = []
        for i in range(0, len(names), 2):
            kb.append([{"text": f"▤ {n}", "callback_data": f"log_{n}"} for n in names[i:i+2]])
        kb.append([{"text": "◀ BACK TO HUD", "callback_data": "menu"}])
        send_tg(chat_id, "<b>◢ SELECT // LOG STREAM ◣</b>", is_html=True, reply_markup={"inline_keyboard": kb}, thread_id=thread_id)
    elif action == "logs":
        if not arg or not arg.replace("-", "").replace("_", "").isalnum():
            do_action(chat_id, user_id, "logs_menu", thread_id=thread_id)
            return
        out = html.escape(run(f"docker logs --tail 25 {arg} 2>&1") or "(EMPTY STREAM)")
        send_tg(chat_id, f"<b>◢ LOG // {html.escape(arg.upper())} ◣</b>\n<pre>{out}</pre>", is_html=True, reply_markup=main_menu_kb(), thread_id=thread_id)
    elif action in ("ask_eject_hdd_35", "ask_eject_hdd_25"):
        if str(user_id) != OWNER_ID:
            send_tg(chat_id, "⛔ <b>ACCESS DENIED</b> — Hanya Owner yang boleh eject HDD.", is_html=True, thread_id=thread_id)
            return
        target = action.replace("ask_eject_", "")
        kb = {"inline_keyboard": [[{"text": "✓ CONFIRM EJECT", "callback_data": f"eject_{target}"}, {"text": "✕ ABORT", "callback_data": "menu"}]]}
        send_tg(chat_id, f"<b>◢ WARN // SAFE DETACH ◣</b>\nTarget: <code>/mnt/{target}</code>\n<i>Container terkait akan dihentikan sementara sebelum unmount.</i>", is_html=True, reply_markup=kb, thread_id=thread_id)
    elif action in ("eject_hdd_35", "eject_hdd_25"):
        if str(user_id) != OWNER_ID:
            send_tg(chat_id, "⛔ <b>ACCESS DENIED</b> — Hanya Owner yang boleh eject HDD.", is_html=True, thread_id=thread_id)
            return
        target = action.replace("eject_", "")
        out = html.escape(run(f"/usr/local/bin/hdd-eject.sh /mnt/{target}"))
        send_tg(chat_id, f"<b>◢ DETACH // COMPLETE ◣</b>\n<pre>{out}</pre>", is_html=True, reply_markup=main_menu_kb(), thread_id=thread_id)
    elif action == "ask":
        if not arg:
            send_tg(chat_id, "Contoh: <code>/ask kondisi server sekarang?</code>", is_html=True, thread_id=thread_id)
            return
        _, raw, _ = collect_status()
        rec = recent_files_text(5)
        ans = ask_ai(f"Telemetry: {', '.join(raw)}\nFile terbaru:\n{rec}\nQuery: {arg}")
        send_tg(chat_id, f"<b>◢ AI // D4xlenSEC UPLINK ◣</b>\n\n{md_to_tg_html(ans)}", is_html=True, reply_markup=main_menu_kb(), thread_id=thread_id)

def monitor_loop():
    while True:
        time.sleep(600)
        hud, raw, issues = collect_status()
        if issues:
            now = datetime.now().strftime("%Y-%m-%d %H:%M")
            analysis = ask_ai(f"Analisis anomali berikut (maks 5 poin singkat) & langkah mitigasi aman.\nTelemetry: {', '.join(raw)}\nAnomali: {', '.join(issues)}")
            broadcast(
                f"<b>◢ ▲ INTRUSION / SYS ALERT ◣</b>  <code>{now}</code>\n"
                f"<pre>{html.escape(chr(10).join(hud))}</pre>\n"
                f"<b>▸ AI TRIAGE</b>\n{md_to_tg_html(analysis)}",
                is_html=True, reply_markup=main_menu_kb()
            )

def polling_loop():
    offset = 0
    while True:
        try:
            url = f"https://api.telegram.org/bot{TOKEN}/getUpdates?timeout=30&offset={offset}"
            with urllib.request.urlopen(url, timeout=40) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            for item in data.get("result", []):
                offset = item["update_id"] + 1
                if "callback_query" in item:
                    cb = item["callback_query"]
                    msg_obj = cb.get("message", {})
                    chat_id = str(msg_obj.get("chat", {}).get("id", ""))
                    thread_id = msg_obj.get("message_thread_id")
                    user_id = str(cb.get("from", {}).get("id", ""))
                    if chat_id not in allowed_chats():
                        answer_cb(cb.get("id", ""), "Unauthorized chat.")
                        continue
                    answer_cb(cb.get("id", ""))
                    cd = cb.get("data", "")
                    if cd.startswith("log_"):
                        do_action(chat_id, user_id, "logs", cd[4:], thread_id=thread_id)
                    else:
                        do_action(chat_id, user_id, cd, thread_id=thread_id)
                    continue

                msg = item.get("message", {})
                chat_id = str(msg.get("chat", {}).get("id", ""))
                thread_id = msg.get("message_thread_id")
                user_id = str(msg.get("from", {}).get("id", ""))
                text = (msg.get("text") or "").strip()
                if not text:
                    continue

                if text.startswith("/chatid") and user_id == OWNER_ID:
                    do_action(chat_id, user_id, "chatid", thread_id=thread_id)
                    continue

                if chat_id not in allowed_chats():
                    continue

                if text.startswith("/"):
                    parts = text.split(" ", 1)
                    cmd = parts[0][1:].lower().split("@")[0]
                    arg = parts[1].strip() if len(parts) > 1 else ""
                    if cmd == "eject" and arg in ("hdd_35", "hdd_25"):
                        do_action(chat_id, user_id, f"ask_eject_{arg}", thread_id=thread_id)
                    else:
                        do_action(chat_id, user_id, cmd, arg, thread_id=thread_id)
                elif chat_id == OWNER_ID:
                    do_action(chat_id, user_id, "ask", text)
        except Exception:
            time.sleep(5)

if __name__ == "__main__":
    if not TOKEN or not OWNER_ID:
        print("TELEGRAM_TOKEN atau CHAT_ID kosong.")
        raise SystemExit(1)
    setup_commands()
    threading.Thread(target=monitor_loop, daemon=True).start()
    threading.Thread(target=file_watcher_loop, daemon=True).start()
    do_action(OWNER_ID, OWNER_ID, "menu")
    if GROUP_ID:
        do_action(GROUP_ID, OWNER_ID, "menu")
    polling_loop()
