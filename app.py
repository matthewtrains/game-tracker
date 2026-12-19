import os, sqlite3, hashlib, datetime
from urllib.parse import quote
import requests
from flask import Flask, jsonify, request, render_template, send_from_directory, abort, Response
import demo_art
import hltb
import prices
from collections import Counter

DATA_DIR = os.environ.get("DATA_DIR", "/data")
COVER_DIR = os.path.join(DATA_DIR, "covers")
DEMO = os.environ.get("DEMO_MODE", "").strip().lower() in ("1", "true", "yes", "on")
DB_PATH = os.path.join(DATA_DIR, "demo.db" if DEMO else "games.db")
RAWG_KEY = os.environ.get("RAWG_API_KEY", "").strip()
RAWG = "https://api.rawg.io/api"
STATUSES = {"backlog", "playing", "preorder", "wishlist", "completed"}
PLACEHOLDER = "/static/placeholder.svg"
os.makedirs(COVER_DIR, exist_ok=True)

app = Flask(__name__)

# Fictional games for demo mode. All names, scores, prices and times are made up.
DEMO_GAMES = [
    dict(rawg_id=900001, title="Starfall Odyssey", released="2025-03-14", metacritic=88,
         platforms="PC, PlayStation 5, Xbox Series S/X", genres="RPG, Science Fiction",
         hltb=(38, 62, 95), base=59.99,
         description="Captain a salvage ship across a dying galaxy. Trade with rival crews, upgrade your hull with scavenged parts, and uncover the secret behind the falling stars. Features a 40-hour campaign and drop-in co-op. (Fictional demo game.)"),
    dict(rawg_id=900002, title="Hollow Lantern", released="2024-09-05", metacritic=81,
         platforms="PC, Nintendo Switch", genres="Metroidvania, Indie",
         hltb=(12, 17, 24), base=29.99,
         description="Explore a flooded cave city with a lantern that reveals hidden paths and banishes the shadows that guard them. Hand-painted art, tight platforming, and 12 optional boss fights. (Fictional demo game.)"),
    dict(rawg_id=900003, title="Chrono Drift GP", released="2027-02-20", metacritic=None,
         platforms="PlayStation 5, PC", genres="Racing, Arcade",
         hltb=(8, 10, 15), base=69.99,
         description="Arcade racing where every lap rewinds time so you can race your own ghost. 24 tracks, a split-second rewind mechanic, and online time-attack leaderboards. (Fictional demo game.)"),
    dict(rawg_id=900004, title="Ember Kingdoms", released="2027-09-30", metacritic=None,
         platforms="PC, PlayStation 5", genres="Strategy, Fantasy",
         hltb=(25, 40, 70), base=49.99,
         description="Rebuild a ruined realm one fire-lit settlement at a time. Balance food, morale and defense across five seasons while rival lords test your walls. (Fictional demo game.)"),
    dict(rawg_id=900005, title="Neon Harbor", released="2023-11-10", metacritic=79,
         platforms="PC, Xbox Series S/X", genres="Adventure, Cyberpunk",
         hltb=(9, 12, 16), base=39.99,
         description="A rainy detective story set in a floating port city. Interview witnesses, follow neon trails, and decide who to trust before the tide turns. (Fictional demo game.)"),
]
DEMO_SESSIONS = {
    0: [("2026-12-10", 150, "Tutorial and first sector"), ("2026-12-14", 210, "Co-op night"), ("2026-12-17", 95, "")],
    4: [("2026-11-02", 240, "Chapters 1-3"), ("2026-11-09", 300, "Solved the case")],
}

NEW_COLS = {
    "event_id": "INTEGER", "hltb_id": "INTEGER", "hltb_name": "TEXT", "hltb_main": "REAL",
    "hltb_extra": "REAL", "hltb_completionist": "REAL", "hltb_checked": "TEXT", "rawg_playtime": "REAL",
    "base_price": "REAL", "base_price_checked": "TEXT",
}


def db():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c


def demo_cover(title, i):
    return f"/demo-cover/{i}.svg?t=" + quote(title)


def init():
    if DEMO and os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    with db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS games(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            rawg_id INTEGER UNIQUE,
            title TEXT NOT NULL,
            cover TEXT,
            released TEXT,
            platforms TEXT,
            genres TEXT,
            metacritic INTEGER,
            description TEXT,
            status TEXT NOT NULL DEFAULT 'backlog',
            platform TEXT,
            preorder_date TEXT,
            price REAL,
            edition TEXT,
            priority INTEGER DEFAULT 0,
            notes TEXT,
            added_at TEXT,
            started_at TEXT,
            completed_at TEXT)""")
        cols = [r[1] for r in c.execute("PRAGMA table_info(games)")]
        for name, typ in NEW_COLS.items():
            if name not in cols:
                c.execute(f"ALTER TABLE games ADD COLUMN {name} {typ}")
        c.execute("""CREATE TABLE IF NOT EXISTS events(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            event_date TEXT,
            notes TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS sessions(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            game_id INTEGER NOT NULL,
            played_on TEXT,
            minutes INTEGER NOT NULL,
            note TEXT)""")
        if DEMO:
            seed_demo(c)


def seed_demo(c):
    ts = datetime.datetime.now().isoformat(timespec="seconds")
    ev = c.execute("INSERT INTO events(name,event_date,notes) VALUES(?,?,?)",
                   ("Pixel Summer Showcase (demo)", "2027-06-06",
                    "Made-up event. Watch for release dates and trailers.")).lastrowid
    plan = [
        (0, "playing", dict(platform="PC", started_at=ts, price=44.99)),
        (1, "backlog", dict(platform="Nintendo Switch", priority=1, price=14.99)),
        (2, "preorder", dict(platform="PlayStation 5", preorder_date="2027-02-20", price=69.99,
                             edition="Steelbook Edition")),
        (3, "wishlist", dict(event_id=ev, notes="Looked great in the trailer.")),
        (4, "completed", dict(platform="PC", completed_at=ts, price=19.99)),
    ]
    for i, status, x in plan:
        g = DEMO_GAMES[i]
        gid = c.execute("""INSERT INTO games(rawg_id,title,cover,released,platforms,genres,metacritic,description,
                  status,platform,preorder_date,price,edition,priority,notes,added_at,started_at,completed_at,event_id)
                  VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                        (g["rawg_id"], g["title"], demo_cover(g["title"], i), g["released"], g["platforms"],
                         g["genres"], g["metacritic"], g["description"], status, x.get("platform"),
                         x.get("preorder_date"), x.get("price"), x.get("edition"), x.get("priority", 0),
                         x.get("notes"), ts, x.get("started_at"), x.get("completed_at"), x.get("event_id"))).lastrowid
        m, e, comp = g["hltb"]
        c.execute("UPDATE games SET hltb_name=?,hltb_main=?,hltb_extra=?,hltb_completionist=?,hltb_checked=?,base_price=?,base_price_checked=? WHERE id=?",
                  (g["title"], m, e, comp, ts, g["base"], ts, gid))
        for day, mins, note in DEMO_SESSIONS.get(i, []):
            c.execute("INSERT INTO sessions(game_id,played_on,minutes,note) VALUES(?,?,?,?)", (gid, day, mins, note))


init()
EDITABLE = ["title", "status", "platform", "preorder_date", "price", "edition",
            "priority", "notes", "released", "event_id"]


def now():
    return datetime.datetime.now().isoformat(timespec="seconds")


def cache_cover(url):
    if not url:
        return None
    if url.startswith("/"):
        return url
    if not url.startswith("http"):
        return None
    name = hashlib.sha1(url.encode()).hexdigest() + ".jpg"
    path = os.path.join(COVER_DIR, name)
    if not os.path.exists(path):
        try:
            r = requests.get(url, timeout=15)
            r.raise_for_status()
            with open(path, "wb") as f:
                f.write(r.content)
        except Exception:
            return url
    return "/covers/" + name


def save_hltb(gid, info):
    with db() as c:
        if info:
            c.execute("UPDATE games SET hltb_id=?,hltb_name=?,hltb_main=?,hltb_extra=?,hltb_completionist=?,hltb_checked=? WHERE id=?",
                      (info["hltb_id"], info["hltb_name"], info["hltb_main"], info["hltb_extra"],
                       info["hltb_completionist"], now(), gid))
        else:
            c.execute("UPDATE games SET hltb_checked=? WHERE id=?", (now(), gid))


@app.route("/")
def index():
    return render_template("index.html", demo=DEMO, has_key=bool(RAWG_KEY))


@app.route("/covers/<path:name>")
def covers(name):
    return send_from_directory(COVER_DIR, name)


@app.route("/demo-cover/<int:i>.svg")
def demo_cover_svg(i):
    return Response(demo_art.render(i, request.args.get("t", "Demo Game")), mimetype="image/svg+xml")


@app.route("/api/search")
def search():
    q = request.args.get("q", "").strip()
    if DEMO:
        out = []
        for i, g in enumerate(DEMO_GAMES):
            if q.lower() in g["title"].lower():
                out.append({**{k: v for k, v in g.items() if k not in ("hltb", "base")}, "cover": demo_cover(g["title"], i)})
        return jsonify(out)
    if not RAWG_KEY:
        return jsonify(error="RAWG_API_KEY is not set. Add it to .env and restart the container, or add games manually."), 400
    if not q:
        return jsonify([])
    r = requests.get(f"{RAWG}/games", params={"key": RAWG_KEY, "search": q, "page_size": 12,
                                                "search_precise": "true"}, timeout=15)
    if r.status_code != 200:
        return jsonify(error=f"RAWG error {r.status_code}"), 502
    out = []
    for g in r.json().get("results", []):
        out.append({
            "rawg_id": g["id"], "title": g["name"], "cover": g.get("background_image") or PLACEHOLDER,
            "released": g.get("released"), "metacritic": g.get("metacritic"),
            "platforms": ", ".join(p["platform"]["name"] for p in g.get("platforms") or []),
            "genres": ", ".join(x["name"] for x in g.get("genres") or []),
        })
    return jsonify(out)


@app.route("/api/games")
def list_games():
    with db() as c:
        rows = c.execute("SELECT games.*, "
                         "(SELECT COALESCE(SUM(minutes),0) FROM sessions WHERE sessions.game_id=games.id) AS play_minutes "
                         "FROM games ORDER BY priority DESC, "
                         "CASE WHEN status='preorder' THEN COALESCE(NULLIF(preorder_date,''), released, '9999') END, "
                         "title COLLATE NOCASE").fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["cover"] = d["cover"] or PLACEHOLDER
        out.append(d)
    return jsonify(out)


@app.route("/api/games", methods=["POST"])
def add_game():
    d = request.get_json(force=True)
    status = d.get("status", "backlog")
    if status not in STATUSES or not d.get("title"):
        abort(400)
    desc = d.get("description")
    rid = d.get("rawg_id")
    rawg_playtime = None
    if rid and RAWG_KEY and not DEMO:
        try:
            r = requests.get(f"{RAWG}/games/{rid}", params={"key": RAWG_KEY}, timeout=15)
            if r.status_code == 200:
                j = r.json()
                desc = j.get("description_raw")
                rawg_playtime = j.get("playtime") or None
        except Exception:
            pass
    try:
        with db() as c:
            cur = c.execute(
                """INSERT INTO games(rawg_id,title,cover,released,platforms,genres,metacritic,description,
                status,platform,preorder_date,price,edition,priority,notes,added_at,started_at,event_id,rawg_playtime)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (rid, d["title"], cache_cover(d.get("cover")), d.get("released"), d.get("platforms"),
                 d.get("genres"), d.get("metacritic"), desc, status, d.get("platform"),
                 d.get("preorder_date"), d.get("price"), d.get("edition"), d.get("priority", 0),
                 d.get("notes"), now(), now() if status == "playing" else None,
                 d.get("event_id") if status == "wishlist" else None, rawg_playtime))
            gid = cur.lastrowid
    except sqlite3.IntegrityError:
        return jsonify(error="Game already in your list"), 409
    if not DEMO:
        save_hltb(gid, hltb.lookup(d["title"]))
    return jsonify(id=gid), 201


@app.route("/api/games/<int:gid>", methods=["PATCH"])
def update_game(gid):
    d = request.get_json(force=True)
    sets, vals = [], []
    for k in EDITABLE:
        if k in d:
            if k == "status" and d[k] not in STATUSES:
                abort(400)
            sets.append(f"{k}=?")
            vals.append(d[k])
    if d.get("status") == "playing":
        sets.append("started_at=COALESCE(started_at, ?)"); vals.append(now())
    if d.get("status") == "completed":
        sets.append("completed_at=?"); vals.append(now())
    if not sets:
        abort(400)
    with db() as c:
        c.execute(f"UPDATE games SET {', '.join(sets)} WHERE id=?", vals + [gid])
    return jsonify(ok=True)


@app.route("/api/games/<int:gid>", methods=["DELETE"])
def delete_game(gid):
    with db() as c:
        c.execute("DELETE FROM sessions WHERE game_id=?", (gid,))
        c.execute("DELETE FROM games WHERE id=?", (gid,))
    return jsonify(ok=True)


@app.route("/api/games/<int:gid>/hltb", methods=["POST"])
def refresh_hltb(gid):
    with db() as c:
        row = c.execute("SELECT title, hltb_main, hltb_extra, hltb_completionist FROM games WHERE id=?", (gid,)).fetchone()
    if not row:
        abort(404)
    if DEMO:
        return jsonify(found=bool(row["hltb_main"]))
    info = hltb.lookup(row["title"])
    save_hltb(gid, info)
    return jsonify(found=bool(info))


@app.route("/api/games/<int:gid>/price", methods=["POST"])
def lookup_price(gid):
    with db() as c:
        row = c.execute("SELECT title, base_price FROM games WHERE id=?", (gid,)).fetchone()
    if not row:
        abort(404)
    if DEMO:
        g = next((x for x in DEMO_GAMES if x["title"] == row["title"]), None)
        if not g:
            return jsonify(found=False)
        return jsonify(found=True, name=g["title"], store="Demo store", currency="USD", base=g["base"], current=g["base"])
    info = prices.lookup(row["title"])
    if not info:
        return jsonify(found=False)
    if info["base"]:
        with db() as c:
            c.execute("UPDATE games SET base_price=?, base_price_checked=? WHERE id=?", (info["base"], now(), gid))
    return jsonify(found=True, **info)


@app.route("/api/stats")
def stats():
    with db() as c:
        games = [dict(r) for r in c.execute("SELECT * FROM games")]
        sess = [dict(r) for r in c.execute("SELECT game_id, played_on, minutes FROM sessions")]
    played = {}
    for x in sess:
        played[x["game_id"]] = played.get(x["game_id"], 0) + x["minutes"]
    by_status = Counter(g["status"] for g in games)
    owned = [g for g in games if g["status"] in ("playing", "backlog", "completed")]
    paid = [g["price"] for g in owned if g["price"]]
    preorders = [g["price"] for g in games if g["status"] == "preorder" and g["price"]]
    savings = sum(g["base_price"] - g["price"] for g in owned
                  if g["price"] and g["base_price"] and g["base_price"] > g["price"])
    backlog_minutes = 0
    for g in games:
        if g["status"] in ("backlog", "playing"):
            hrs = g["hltb_main"] or g["rawg_playtime"]
            if hrs:
                backlog_minutes += max(0, hrs * 60 - played.get(g["id"], 0))
    today = datetime.date.today()
    cutoff = (today - datetime.timedelta(days=30)).isoformat()
    last30 = sum(x["minutes"] for x in sess if (x["played_on"] or "") >= cutoff)
    months = []
    for i in range(5, -1, -1):
        y, m = today.year, today.month - i
        while m <= 0:
            m += 12
            y -= 1
        key = f"{y:04d}-{m:02d}"
        months.append({"month": key, "minutes": sum(x["minutes"] for x in sess if (x["played_on"] or "").startswith(key))})
    top = sorted((g for g in games if played.get(g["id"])), key=lambda g: -played[g["id"]])[:5]
    top_played = [{"title": g["title"], "minutes": played[g["id"]], "price": g["price"],
                   "per_hour": round(g["price"] / (played[g["id"]] / 60), 2) if g["price"] else None} for g in top]
    platforms = Counter(g["platform"] for g in games if g["platform"])
    genres = Counter(x.strip() for g in games for x in (g["genres"] or "").split(",") if x.strip())
    return jsonify(
        total=len(games), by_status=dict(by_status),
        spent=round(sum(paid), 2), avg_paid=round(sum(paid) / len(paid), 2) if paid else 0,
        priced_games=len(paid), preorder_total=round(sum(preorders), 2), savings=round(savings, 2),
        total_minutes=sum(played.values()), last30_minutes=last30, backlog_minutes=int(backlog_minutes),
        months=months, top_played=top_played,
        platforms=platforms.most_common(6), genres=genres.most_common(6))


@app.route("/api/games/<int:gid>/sessions")
def list_sessions(gid):
    with db() as c:
        rows = c.execute("SELECT * FROM sessions WHERE game_id=? ORDER BY played_on DESC, id DESC", (gid,)).fetchall()
    return jsonify([dict(r) for r in rows])


@app.route("/api/games/<int:gid>/sessions", methods=["POST"])
def add_session(gid):
    d = request.get_json(force=True)
    try:
        minutes = int(round(float(d.get("minutes", 0))))
    except (TypeError, ValueError):
        abort(400)
    if minutes <= 0:
        abort(400)
    day = d.get("played_on") or datetime.date.today().isoformat()
    with db() as c:
        if not c.execute("SELECT 1 FROM games WHERE id=?", (gid,)).fetchone():
            abort(404)
        cur = c.execute("INSERT INTO sessions(game_id,played_on,minutes,note) VALUES(?,?,?,?)",
                        (gid, day, minutes, (d.get("note") or "").strip() or None))
    return jsonify(id=cur.lastrowid), 201


@app.route("/api/sessions/<int:sid>", methods=["DELETE"])
def delete_session(sid):
    with db() as c:
        c.execute("DELETE FROM sessions WHERE id=?", (sid,))
    return jsonify(ok=True)


@app.route("/api/events")
def list_events():
    with db() as c:
        rows = c.execute("SELECT * FROM events ORDER BY COALESCE(NULLIF(event_date,''),'9999'), name COLLATE NOCASE").fetchall()
    return jsonify([dict(r) for r in rows])


@app.route("/api/events", methods=["POST"])
def add_event():
    d = request.get_json(force=True)
    if not d.get("name"):
        abort(400)
    with db() as c:
        cur = c.execute("INSERT INTO events(name,event_date,notes) VALUES(?,?,?)",
                        (d["name"], d.get("event_date"), d.get("notes")))
    return jsonify(id=cur.lastrowid), 201


@app.route("/api/events/<int:eid>", methods=["PATCH"])
def update_event(eid):
    d = request.get_json(force=True)
    sets, vals = [], []
    for k in ("name", "event_date", "notes"):
        if k in d:
            sets.append(f"{k}=?")
            vals.append(d[k])
    if not sets:
        abort(400)
    with db() as c:
        c.execute(f"UPDATE events SET {', '.join(sets)} WHERE id=?", vals + [eid])
    return jsonify(ok=True)


@app.route("/api/events/<int:eid>", methods=["DELETE"])
def delete_event(eid):
    with db() as c:
        c.execute("UPDATE games SET event_id=NULL WHERE event_id=?", (eid,))
        c.execute("DELETE FROM events WHERE id=?", (eid,))
    return jsonify(ok=True)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
