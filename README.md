# D4xlenSEC //Server

Lightweight self-hosted Debian 13 home server running on an Intel Core i3 with 6 GB RAM. Combines private cloud storage, basic SOC tooling, monitoring, and a Telegram bot powered by DeepSeek AI via OpenRouter.

## Why I Built This
I wanted a practical, low-power setup that can be shut down when not needed, without running heavy stacks like ELK or Wazuh.

## Architecture
- **OS & Access:** Debian 13 (Trixie), Tailscale private mesh, UFW (default deny incoming)
- **Private Cloud:** FileBrowser Quantum (`:8082`) with two external HDDs (separate admin/user access, 2FA/TOTP, direct uploads)
- **Security / Mini-SOC:** CrowdSec (linked to Console), Fail2ban (`sshd` jail)
- **Monitoring & Logs:** Beszel (`:8090`), Uptime Kuma (`:3001`), Dozzle (`:8888`), Nginx Proxy Manager (`:81`)
- **Automation & AI:** Python Telegram bot (`ai-sentinel`) using DeepSeek AI via OpenRouter for status checks, file-change alerts, and remote controls locked to the owner `user_id`

## Key Fixes & Engineering Notes
- **USB HDD Stability:** Disabled UAS on both USB HDD enclosures via `usb-storage` quirks to stop disconnects and I/O errors.
- **Boot Reliability:** Added a `systemd` startup service (`d4xlensec-hdd-apps.service`) so HDD-dependent containers wait until both drives are mounted after a shutdown.
- **Internal Monitoring Firewall:** Allowed internal Docker subnet traffic in UFW for local Beszel and Uptime Kuma checks without exposing ports publicly.
- **Bot Access Control:** Verified `user_id` on every Telegram command and inline button callback so group members cannot trigger actions or consume API quota.
- **Large File Uploads:** Switched FileBrowser Quantum to direct uploads (`uploadChunkSizeMb: 0`) and trimmed concurrent uploads for reliable remote transfers.

## Repository Structure
- `ai-sentinel/bot.py` — Telegram Sentinel bot (requires `.env` based on `.env.example`)
- `fb-quantum/` — FileBrowser Quantum Compose file, custom minimalist dark CSS, and SVG logo
- `server-stack/docker-compose.yml` — Beszel, Uptime Kuma, Dozzle, and Nginx Proxy Manager
- `screenshots/` — Sanitized dashboard and terminal screenshots

## Next Steps
- Automated scheduled backups (`rsync`) between both external HDDs
- Add CrowdSec `nginx` and `http-cve` collections when publishing web services

<img width="1225" height="955" alt="Screenshot 2026-12-30 115642" src="https://github.com/user-attachments/assets/52ec492d-bed8-4a4c-97e2-713b43ca259b" />
<img width="1755" height="909" alt="Screenshot 2026-12-30 115331" src="https://github.com/user-attachments/assets/65e9f514-3832-45e1-b34a-fa42ac0f8c56" />
<img width="1651" height="872" alt="Screenshot 2026-12-30 115215" src="https://github.com/user-attachments/assets/f9d1b31f-22b1-4c29-802c-b44e90326ddd" />
<img width="1859" height="870" alt="Screenshot 2026-12-30 115145" src="https://github.com/user-attachments/assets/4d40be0c-447b-4d4f-9217-a3698ecfd9aa" />
<img width="1502" height="918" alt="Screenshot 2026-12-30 115132" src="https://github.com/user-attachments/assets/9acbc38a-42de-4a84-88d8-ba0a6b4b7509" />
<img width="1574" height="758" alt="Screenshot 2026-12-30 115114" src="https://github.com/user-attachments/assets/66d15d6e-0f77-4f56-b635-beba69b29093" />
<img width="1803" height="891" alt="Screenshot 2026-12-30 115054" src="https://github.com/user-attachments/assets/76a31be2-b062-4c14-a62d-8a4c53a916fb" />


