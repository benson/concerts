# concerts

Timeline/map of every show Benson has filmed (bensonperry.com/concerts). See `PLAN.md` for how the pipeline
decides things and `docs/resolver-brief.md` for how nights get tagged.

## Where things live
- Runs on Benson's Windows PC `4090pc` (RTX 4090: Whisper, CLIP/CLAP, NVENC), repo at `C:\Users\benso\Projects\concerts`.
- `D:\icloud-videos\YYYY\MM\DD\` raw iCloud videos; `D:\concerts-proxies\` 720p proxies, uploaded to the R2 bucket `concerts-clips`.
- `data/` (gitignored, only on that PC): videos.json, tickets.json, transcripts.json, embeddings/, shows.json, nights/<id>/{evidence,resolved}.json.
- `.env`: `SETLISTFM_KEY`, `ICLOUD_USER`. `.icloud/`: icloudpd session cookie.
- `site/` is the public site; pushing to `main` deploys it with GitHub Pages. Only `site/data/catalog.json` and `site/media/t/` change on a sync.

## "Pull the latest concerts"
1. `python scripts/sync.py status` to see where things stand.
2. `python scripts/sync.py prepare`. If the download step says the iCloud session expired, Benson runs
   `python scripts/download.py --auth` in a terminal (password + 2FA code on his phone), then re-run prepare.
3. Refresh `data/tickets.json` from Gmail (read-only; never send, label or modify mail). Search mail newer than the
   file's last refresh for DICE, Ticketmaster/Live Nation, AXS, Eventbrite, Etix, TicketWeb, VenuePilot, KYD Labs,
   StubHub, See Tickets, Dot.ly. Append new music purchases in the existing schema (date, time, venue, venue_address,
   lineup headliner-first, seller, order_number, quantity, status, thread_ids) and update statuses: DICE
   "Returned ... wait list" then "Refunded" = `sold`; "Your ticket is back with you" = still `bought`.
   Waitlist-only events go in `waitlist_only`, transfers received from friends in `notes`. Then re-run
   `python scripts/cluster.py`, `setlists.py`, `evidence.py` so new nights pick up the tickets.
4. Resolve every night `status` lists under "needing a resolver" or "re-resolve", following
   `docs/resolver-brief.md` (pass 2 and audit docs for hard nights). Ask Benson only the `review` questions.
5. `python scripts/sync.py publish` builds proxies, uploads, rebuilds the catalog, commits and pushes.
6. Run `orientation.py`; for new clips that really are sideways, add the turn to `data/rotate.json`, delete their
   thumbnail and proxy, and publish again.
7. Report: new shows added (date, venue, bands filmed), anything left for review.
