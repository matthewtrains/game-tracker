# Game Tracker

Self-hosted game tracker with four lists: **Backlog**, **Now Playing**, **Pre-orders**, and **Completed**.
Search pulls cover art, release date, platforms, genres, Metacritic score and description from [RAWG](https://rawg.io/apidocs). Covers are cached locally.

## Run

1. Get a free API key at https://rawg.io/apidocs
2. `cp .env.example .env` and set `RAWG_API_KEY`
3. `docker compose up -d --build`
4. Open http://localhost:5000

Data (SQLite DB + cached covers) lives in `./data`; back that folder up.

## Features
- Search online and add to any list in one click (or add manually without a key)
- One-click "Play" moves a game to Now Playing; "Done" moves it to Completed
- Pre-orders: release date, price, edition, platform, sorted by soonest release
- Priority (star) sorting, notes, text filter, delete

## Notes
No authentication; keep it on your LAN or behind a reverse proxy. RAWG's terms require attribution when displaying their data, included in the footer.
