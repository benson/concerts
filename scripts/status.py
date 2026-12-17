"""Where the pipeline stands: what is new on disk, what each stage still has to do. Stdlib only, read-only."""
import glob, json
from datetime import date, datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"
ROOT = Path("D:/icloud-videos")
PROXIES = Path("D:/concerts-proxies")
VIDEO_EXT = {".mov", ".mp4", ".m4v"}


def load(path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def clip_id(path):
    return path.rsplit(".", 1)[0].replace("/", "_")


def main():
    on_disk = {str(p.relative_to(ROOT)).replace("\\", "/") for p in ROOT.rglob("*") if p.suffix.lower() in VIDEO_EXT}
    days = sorted({p[:10] for p in on_disk})
    videos = load(DATA / "videos.json", [])
    known = {v["path"] for v in videos}
    camera = [v["path"] for v in videos if v["model"]]
    trans = load(DATA / "transcripts.json", {})
    tickets = load(DATA / "tickets.json", {"purchases": []})["purchases"]
    shows = load(DATA / "shows.json", [])

    nights, resolved, stale = [], [], []
    for d in sorted(glob.glob(str(DATA / "nights" / "*"))):
        nid = Path(d).name
        ev, rs = Path(d) / "evidence.json", Path(d) / "resolved.json"
        if not ev.exists():
            continue
        nights.append(nid)
        if rs.exists():
            resolved.append(nid)
            ev_clips = {c["path"] for st in load(ev, {})["sets"] for c in st["clips"]}
            if ev_clips - set(load(rs, {}).get("clips", {})):
                stale.append(nid)
    unresolved = [n for n in nights if n not in resolved]

    show_clips = set()
    for f in glob.glob(str(DATA / "nights" / "*" / "resolved.json")):
        r = load(Path(f), {})
        if r.get("is_show"):
            show_clips |= {p for p, x in r["clips"].items() if not x.get("not_show")}
    proxied = {p.stem for p in PROXIES.glob("*.mp4")} if PROXIES.exists() else set()
    uploaded = {Path(n).stem for n in load(DATA / "uploaded.json", [])}
    thumbs = {p.stem for p in (BASE / "site" / "media" / "t").glob("*.jpg")}
    catalog = load(BASE / "site" / "data" / "catalog.json", [])

    today = date.today().isoformat()
    tk_mtime = datetime.fromtimestamp((DATA / "tickets.json").stat().st_mtime).date() if (DATA / "tickets.json").exists() else None
    rows = [
        ("videos on disk", f"{len(on_disk)} files, newest day {days[-1] if days else '-'}"),
        ("not yet in videos.json (extract.py)", len(on_disk - known)),
        ("camera clips without transcript (transcribe.py)", sum(1 for p in camera if p not in trans)),
        ("tickets.json", f"{len(tickets)} purchases, last refreshed {tk_mtime}; "
                         f"{sum(1 for t in tickets if t['date'] <= today and t['status'] == 'bought')} past shows bought"),
        ("nights in shows.json / with evidence", f"{len(shows)} / {len(nights)}"),
        ("nights needing a resolver (no resolved.json)", ", ".join(unresolved) or "none"),
        ("resolved nights with clips added since (re-resolve)", ", ".join(stale) or "none"),
        ("show clips without proxy (media.py)", len({clip_id(p) for p in show_clips} - proxied)),
        ("show clips without thumbnail (media.py)", len({clip_id(p) for p in show_clips} - thumbs)),
        ("proxies not uploaded to R2 (upload.py)", len(proxied - uploaded)),
        ("catalog.json", f"{len(catalog)} shows, newest {catalog[0]['date'] if catalog else '-'}"),
    ]
    width = max(len(k) for k, _ in rows)
    for k, v in rows:
        print(f"{k:<{width}}  {v}")


if __name__ == "__main__":
    main()
