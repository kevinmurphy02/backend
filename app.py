from flask import Flask, request, jsonify
from flask_cors import CORS
import json, os, time, random, string

app = Flask(__name__)
CORS(app)

DATA_FILE = os.path.join(os.path.dirname(__file__), "games.json")
PAGE_SIZE = 10

SEED_GAMES = [
    {"title": "Elden Ring", "platform": "PlayStation", "status": "Backlog", "hours": 0},
    {"title": "Baldur's Gate 3", "platform": "PC", "status": "Backlog", "hours": 0},
    {"title": "Hades", "platform": "Nintendo Switch", "status": "Completed", "hours": 55.5},
    {"title": "Cyberpunk 2077", "platform": "Xbox", "status": "Playing", "hours": 18.0},
    {"title": "The Witcher 3", "platform": "PC", "status": "Completed", "hours": 120.0},
    {"title": "Red Dead Redemption 2", "platform": "PlayStation", "status": "Backlog", "hours": 0},
    {"title": "Hollow Knight", "platform": "PC", "status": "Wishlist", "hours": 0},
    {"title": "Stardew Valley", "platform": "Nintendo Switch", "status": "Completed", "hours": 90.0},
    {"title": "Sekiro", "platform": "PC", "status": "Wishlist", "hours": 0},
    {"title": "God of War (2018)", "platform": "PlayStation", "status": "Backlog", "hours": 0},
    {"title": "Ghost of Tsushima", "platform": "PlayStation", "status": "Wishlist", "hours": 0},
    {"title": "Persona 5 Royal", "platform": "PlayStation", "status": "Backlog", "hours": 0},
    {"title": "Slay the Spire", "platform": "Mobile", "status": "Playing", "hours": 12.5},
    {"title": "Ori and the Will of the Wisps", "platform": "Xbox", "status": "Backlog", "hours": 0},
    {"title": "Celeste", "platform": "Nintendo Switch", "status": "Completed", "hours": 22.0},
    {"title": "Disco Elysium", "platform": "PC", "status": "Backlog", "hours": 0},
    {"title": "Monster Hunter: World", "platform": "PC", "status": "Dropped", "hours": 9.0},
    {"title": "Spider-Man Remastered", "platform": "PlayStation", "status": "Completed", "hours": 28.5},
    {"title": "Control", "platform": "PC", "status": "Backlog", "hours": 0},
    {"title": "DOOM Eternal", "platform": "Xbox", "status": "Backlog", "hours": 0},
    {"title": "The Last of Us Part I", "platform": "PlayStation", "status": "Backlog", "hours": 0},
    {"title": "Resident Evil 4", "platform": "PlayStation", "status": "Wishlist", "hours": 0},
    {"title": "Final Fantasy VII Remake", "platform": "PlayStation", "status": "Playing", "hours": 6.0},
    {"title": "Final Fantasy XIV", "platform": "PC", "status": "Dropped", "hours": 14.0},
    {"title": "Overwatch 2", "platform": "PC", "status": "Playing", "hours": 42.0},
    {"title": "Fortnite", "platform": "Xbox", "status": "Playing", "hours": 110.0},
    {"title": "Minecraft", "platform": "PC", "status": "Completed", "hours": 200.0},
    {"title": "Mario Kart 8 Deluxe", "platform": "Nintendo Switch", "status": "Playing", "hours": 35.0},
    {"title": "Animal Crossing: New Horizons", "platform": "Nintendo Switch", "status": "Completed", "hours": 140.0},
    {"title": "Outer Wilds", "platform": "PC", "status": "Wishlist", "hours": 0},
]

VALID_PLATFORMS = {"PC","PlayStation","Xbox","Nintendo Switch","Mobile","Other"}
VALID_STATUSES  = {"Wishlist","Backlog","Playing","Completed","Dropped"}


def make_id():
    return f"{int(time.time()*1000)}_{''.join(random.choices(string.hexdigits[:16],k=6))}"

def read_data():
    if not os.path.exists(DATA_FILE):
        data = [{"id": make_id(), **g} for g in SEED_GAMES]
        write_data(data)
        return data
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def write_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def validate_game(body):
    errors = {}
    title = (body.get("title") or "").strip()
    platform = (body.get("platform") or "").strip()
    status = (body.get("status") or "").strip()
    hours_raw = body.get("hours")
    if len(title) < 2 or len(title) > 80:
        errors["title"] = "Title must be 2–80 characters."
    if platform not in VALID_PLATFORMS:
        errors["platform"] = f"Platform must be one of: {', '.join(sorted(VALID_PLATFORMS))}."
    if status not in VALID_STATUSES:
        errors["status"] = f"Status must be one of: {', '.join(sorted(VALID_STATUSES))}."
    try:
        h = float(hours_raw)
        if h < 0 or h > 2000: raise ValueError
    except (TypeError, ValueError):
        errors["hours"] = "Hours must be a number between 0 and 2000."
    return errors


@app.route("/api/games", methods=["GET"])
def get_games():
    games = read_data()
    try: page = max(1, int(request.args.get("page", 1)))
    except: page = 1
    total = len(games)
    total_pages = max(1, -(-total // PAGE_SIZE))
    page = min(page, total_pages)
    start = (page - 1) * PAGE_SIZE
    return jsonify({"games": games[start:start+PAGE_SIZE], "page": page,
                    "total_pages": total_pages, "total": total, "page_size": PAGE_SIZE})

@app.route("/api/games", methods=["POST"])
def create_game():
    body = request.get_json(silent=True) or {}
    errors = validate_game(body)
    if errors: return jsonify({"errors": errors}), 422
    game = {"id": make_id(), "title": body["title"].strip(),
            "platform": body["platform"].strip(), "status": body["status"].strip(),
            "hours": float(body["hours"])}
    games = read_data(); games.append(game); write_data(games)
    return jsonify(game), 201

@app.route("/api/games/<game_id>", methods=["GET"])
def get_game(game_id):
    games = read_data()
    game = next((g for g in games if g["id"] == game_id), None)
    if not game: return jsonify({"error": "Not found"}), 404
    return jsonify(game)

@app.route("/api/games/<game_id>", methods=["PUT"])
def update_game(game_id):
    games = read_data()
    idx = next((i for i, g in enumerate(games) if g["id"] == game_id), None)
    if idx is None: return jsonify({"error": "Not found"}), 404
    body = request.get_json(silent=True) or {}
    errors = validate_game(body)
    if errors: return jsonify({"errors": errors}), 422
    games[idx] = {"id": game_id, "title": body["title"].strip(),
                  "platform": body["platform"].strip(), "status": body["status"].strip(),
                  "hours": float(body["hours"])}
    write_data(games)
    return jsonify(games[idx])

@app.route("/api/games/<game_id>", methods=["DELETE"])
def delete_game(game_id):
    games = read_data()
    new_games = [g for g in games if g["id"] != game_id]
    if len(new_games) == len(games): return jsonify({"error": "Not found"}), 404
    write_data(new_games)
    return jsonify({"deleted": game_id})

@app.route("/api/stats", methods=["GET"])
def get_stats():
    games = read_data()
    total = len(games)
    by_status, by_platform = {}, {}
    total_hours = completed_hours = completed = 0
    for g in games:
        by_status[g["status"]]   = by_status.get(g["status"], 0) + 1
        by_platform[g["platform"]] = by_platform.get(g["platform"], 0) + 1
        total_hours += g.get("hours", 0)
        if g["status"] == "Completed":
            completed += 1; completed_hours += g.get("hours", 0)
    return jsonify({"total": total, "by_status": by_status, "by_platform": by_platform,
                    "completion_rate": round(completed/total*100,1) if total else 0,
                    "total_hours": round(total_hours,1),
                    "avg_hours_completed": round(completed_hours/completed,1) if completed else 0})

@app.route("/", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "Collection Manager API"})

if __name__ == "__main__":
    app.run(debug=True, port=5000)