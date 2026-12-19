import os, sqlite3, hashlib, datetime
from urllib.parse import quote
from xml.sax.saxutils import escape
import requests
from flask import Flask, jsonify, request, render_template, send_from_directory, abort, Response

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

# Fictional games for demo mode. All names and details are made up.
DEMO_GAMES = [
    dict(rawg_id=900001, title="Starfall Odyssey", released="2025-03-14", metacritic=88,
         platforms="PC, PlayStation 5, Xbox Series S/X", genres="RPG, Science Fiction",
         description="Captain a salvage ship across a dying galaxy, trade with rival crews and uncover the secret behind the falling stars. (Fictional demo game.)"),
    dict(rawg_id=900002, title="Hollow Lantern", released="2024-09-05", metacritic=81,
         platforms="PC, Nintendo Switch", genres="Metroidvania, Indie",
         description="Explore a flooded cave city with a lantern that reveals hidden paths. (Fictional demo game.)"),
    dict(rawg_id=900003, title="Chrono Drift GP", released="2027-02-20", metacritic=None,
         platforms="PlayStation 5, PC", genres="Racing, Arcade",
         description="Arcade racing where every lap rewinds time so you can race your own ghost. (Fictional demo game.)"),
    dict(rawg_id=900004, title="Ember Kingdoms", released="2027-09-30", metacritic=None,
         platforms="PC, PlayStation 5", genres="Strategy, Fantasy",
         description="Rebuild a ruined realm one fire-lit settlement at a time. (Fictional demo game.)"),
    dict(rawg_id=900005, title="Neon Harbor", released="2023-11-10", metacritic=79,
         platforms="PC, Xbox Series S/X", genres="Adventure, Cyberpunk",
         description="A rainy detective story set in a floating port city. (Fictional demo game.)"),
]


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
            completed_at TEXT,
            event_id INTEGER)""")
        cols = [r[1] for r in c.execute("PRAGMA table_info(games)")]
        if "event_id" not in cols:
            c.execute("ALTER TABLE games ADD COLUMN event_id INTEGER")
        c.execute("""CREATE TABLE IF NOT EXISTS events(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            event_date TEXT,
            notes TEXT)""")
        if DEMO:
            seed_demo(c)


def seed_demo(c):
    ts = datetime.datetime.now().isoformat(timespec="seconds")
    ev = c.execute("INSERT INTO events(name,event_date,notes) VALUES(?,?,?)",
                   ("Pixel Summer Showcase (demo)", "2027-06-06",
                    "Made-up event. Watch for release dates and trailers.")).lastrowid
    plan = [
        (0, "playing", dict(platform="PC", started_at=ts)),
        (1, "backlog", dict(platform="Nintendo Switch", priority=1)),
        (2, "preorder", dict(platform="PlayStation 5", preorder_date="2027-02-20", price=69.99,
                             edition="Steelbook Edition")),
        (3, "wishlist", dict(event_id=ev, notes="Looked great in the trailer.")),
        (4, "completed", dict(platform="PC", completed_at=ts)),
    ]
    for i, status, x in plan:
        g = DEMO_GAMES[i]
        c.execute("""INSERT INTO games(rawg_id,title,cover,released,platforms,genres,metacritic,description,
                  status,platform,preorder_date,price,edition,priority,notes,added_at,started_at,completed_at,event_id)
                  VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                  (g["rawg_id"], g["title"], demo_cover(g["title"], i), g["released"], g["platforms"],
                   g["genres"], g["metacritic"], g["description"], status, x.get("platform"),
                   x.get("preorder_date"), x.get("price"), x.get("edition"), x.get("priority", 0),
                   x.get("notes"), ts, x.get("started_at"), x.get("completed_at"), x.get("event_id")))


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


@app.route("/")
def index():
    return render_template("index.html", demo=DEMO, has_key=bool(RAWG_KEY))


@app.route("/covers/<path:name>")
def covers(name):
    return send_from_directory(COVER_DIR, name)


@app.route("/demo-cover/<int:i>.svg")
def demo_cover_svg(i):
    title = escape(request.args.get("t", "Demo Game")[:40])
    hue = (i * 67 + 200) % 360
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="640" height="400" viewBox="0 0 640 400">'
           f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
           f'<stop offset="0" stop-color="hsl({hue},60%,35%)"/><stop offset="1" stop-color="hsl({(hue+60)%360},70%,15%)"/>'
           f'</linearGradient></defs><rect width="640" height="400" fill="url(#g)"/>'
           f'<text x="320" y="210" font-family="sans-serif" font-size="38" font-weight="bold" fill="#fff" '
           f'text-anchor="middle">{title}</text>'
           f'<text x="320" y="250" font-family="sans-serif" font-size="16" fill="#ffffffaa" text-anchor="middle">DEMO COVER</text></svg>')
    return Response(svg, mimetype="image/svg+xml")


@app.route("/api/search")
def search():
    q = request.args.get("q", "").strip()
    if DEMO:
        out = []
        for i, g in enumerate(DEMO_GAMES):
            if q.lower() in g["title"].lower():
                out.append({**g, "cover": demo_cover(g["title"], i)})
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
        rows = c.execute("SELECT * FROM games ORDER BY priority DESC, "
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
    if rid and RAWG_KEY and not DEMO:
        try:
            r = requests.get(f"{RAWG}/games/{rid}", params={"key": RAWG_KEY}, timeout=15)
            if r.status_code == 200:
                desc = r.json().get("description_raw")
        except Exception:
            pass
    try:
        with db() as c:
            cur = c.execute(
                """INSERT INTO games(rawg_id,title,cover,released,platforms,genres,metacritic,description,
                status,platform,preorder_date,price,edition,priority,notes,added_at,started_at,event_id)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (rid, d["title"], cache_cover(d.get("cover")), d.get("released"), d.get("platforms"),
                 d.get("genres"), d.get("metacritic"), desc, status, d.get("platform"),
                 d.get("preorder_date"), d.get("price"), d.get("edition"), d.get("priority", 0),
                 d.get("notes"), now(), now() if status == "playing" else None,
                 d.get("event_id") if status == "wishlist" else None))
            gid = cur.lastrowid
    except sqlite3.IntegrityError:
        return jsonify(error="Game already in your list"), 409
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
        c.execute("DELETE FROM games WHERE id=?", (gid,))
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
