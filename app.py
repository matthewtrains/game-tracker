import os, sqlite3, hashlib, datetime
import requests
from flask import Flask, jsonify, request, render_template, send_from_directory, abort

DATA_DIR = os.environ.get("DATA_DIR", "/data")
COVER_DIR = os.path.join(DATA_DIR, "covers")
DB_PATH = os.path.join(DATA_DIR, "games.db")
RAWG_KEY = os.environ.get("RAWG_API_KEY", "").strip()
RAWG = "https://api.rawg.io/api"
STATUSES = {"backlog", "playing", "preorder", "completed"}
PLACEHOLDER = "/static/placeholder.svg"
os.makedirs(COVER_DIR, exist_ok=True)

app = Flask(__name__)


def db():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c


def init():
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


init()
EDITABLE = ["title", "status", "platform", "preorder_date", "price", "edition",
            "priority", "notes", "released"]


def now():
    return datetime.datetime.now().isoformat(timespec="seconds")


def cache_cover(url):
    if not url or not url.startswith("http"):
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
    return render_template("index.html", has_key=bool(RAWG_KEY))


@app.route("/covers/<path:name>")
def covers(name):
    return send_from_directory(COVER_DIR, name)


@app.route("/api/search")
def search():
    q = request.args.get("q", "").strip()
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
    if rid and RAWG_KEY:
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
                status,platform,preorder_date,price,edition,priority,notes,added_at,started_at)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (rid, d["title"], cache_cover(d.get("cover")), d.get("released"), d.get("platforms"),
                 d.get("genres"), d.get("metacritic"), desc, status, d.get("platform"),
                 d.get("preorder_date"), d.get("price"), d.get("edition"), d.get("priority", 0),
                 d.get("notes"), now(), now() if status == "playing" else None))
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


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
