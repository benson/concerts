"""Run the pipeline in two halves around the resolver step.

  python scripts/sync.py prepare [--unattended]   download -> extract -> transcribe -> embed -> cluster -> setlists -> evidence
  (resolve new nights: see CLAUDE.md, "Pull the latest concerts")
  python scripts/sync.py publish [--no-push]      media -> upload -> build_catalog -> commit + push site/

Every stage is incremental, so re-running after a failure only redoes what is missing.
"""
import subprocess, sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
FLAGS = [a for a in sys.argv[2:] if a.startswith("--")]

PREPARE = [
    ["download.py", *(["--unattended"] if "--unattended" in FLAGS else [])],
    ["extract.py"],
    ["transcribe.py"],
    ["embed.py"],
    ["cluster.py"],
    ["setlists.py"],
    ["evidence.py"],
]
PUBLISH = [["media.py"], ["upload.py"], ["build_catalog.py"]]


def run(script, *args):
    print(f"\n== {script} {' '.join(args)}", flush=True)
    if subprocess.run([sys.executable, str(BASE / "scripts" / script), *args], cwd=BASE).returncode:
        sys.exit(f"{script} failed; fix it and re-run, finished stages are skipped")


def git(*args):
    return subprocess.run(["git", *args], cwd=BASE, capture_output=True, text=True)


def main():
    stage = sys.argv[1] if len(sys.argv) > 1 else ""
    if stage == "prepare":
        for step in PREPARE:
            run(*step)
        run("status.py")
    elif stage == "publish":
        for step in PUBLISH:
            run(*step)
        git("add", "site/data/catalog.json", "site/media/t")
        if not git("diff", "--cached", "--quiet").returncode:
            print("site unchanged, nothing to commit")
            return
        print(git("commit", "-m", "Add latest shows").stdout)
        if "--no-push" not in FLAGS:
            r = git("push")
            print(r.stdout + r.stderr)
    elif stage == "status":
        run("status.py")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
