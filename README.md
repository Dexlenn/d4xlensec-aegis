# D4xlenSEC // AEGIS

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
