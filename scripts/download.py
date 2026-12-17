"""Download new iCloud videos into D:/icloud-videos/YYYY/MM/DD (incremental, never deletes from iCloud).

Starts a week before the newest day already on disk, so late iCloud uploads are picked up.
Needs ICLOUD_USER in .env; the session cookie lives in .icloud/. When Apple's session has expired
(roughly every 2 months) icloudpd asks for the password and a 2FA code on the console:
run `python scripts/download.py --auth` in a terminal once, then the normal run works unattended.
"""
import subprocess, sys
from datetime import date, timedelta
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
ROOT = Path("D:/icloud-videos")


def env(key):
    f = BASE / ".env"
    for line in (f.read_text().splitlines() if f.exists() else []):
        if line.startswith(key + "="):
            return line.split("=", 1)[1].strip()
    sys.exit(f"{key} missing from {f}")


def newest_day():
    days = sorted(p for p in ROOT.glob("[0-9][0-9][0-9][0-9]/[0-9][0-9]/[0-9][0-9]") if p.is_dir())
    return date(*map(int, days[-1].relative_to(ROOT).parts)) if days else None


def main():
    cmd = ["icloudpd", "--username", env("ICLOUD_USER"), "--cookie-directory", str(BASE / ".icloud"),
           "--password-provider", "keyring", "--password-provider", "console", "--mfa-provider", "console"]
    if "--auth" in sys.argv:
        sys.exit(subprocess.run(cmd + ["--auth-only"]).returncode)
    last = newest_day()
    since = (last - timedelta(days=7)).isoformat() if last else "2020-01-01"
    cmd += ["--directory", str(ROOT), "--folder-structure", "{:%Y/%m/%d}", "--skip-photos", "--skip-live-photos",
            "--skip-created-before", since, "--no-progress-bar", "--log-level", "info"]
    if "--dry-run" in sys.argv:
        cmd.append("--only-print-filenames")
    print(f"newest day on disk: {last}; asking iCloud for videos created since {since}", flush=True)
    # stdin closed: an expired session fails fast instead of waiting for a 2FA code nobody will type
    r = subprocess.run(cmd, stdin=subprocess.DEVNULL if "--unattended" in sys.argv else None)
    if r.returncode:
        sys.exit(f"icloudpd exited {r.returncode}; if the session expired, run: python scripts/download.py --auth")
    print(f"newest day on disk now: {newest_day()}")


if __name__ == "__main__":
    main()
