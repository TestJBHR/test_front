from flask import Flask, render_template, jsonify, request, redirect, url_for
import json, os, datetime

## 수정사항
print("테스트사항입니다")        


app = Flask(__name__, template_folder="templates", static_folder="static")

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
SITES_PATH = os.path.join(DATA_DIR, "sites.json")
PROPOSALS_PATH = os.path.join(DATA_DIR, "proposals.json")

def load_sites():
    with open(SITES_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

def load_proposals():
    if not os.path.exists(PROPOSALS_PATH):
        with open(PROPOSALS_PATH, "w", encoding="utf-8") as f:
            json.dump({}, f, ensure_ascii=False, indent=2)
    with open(PROPOSALS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

def save_proposals(data):
    with open(PROPOSALS_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

@app.route("/")
def home():
    sites = load_sites()
    proposals = load_proposals()
    total = sum(len(v) for v in proposals.values())

    cards = []
    fallback_images = [
        "https://images.unsplash.com/photo-1519682337058-a94d519337bc?q=80&w=800&auto=format&fit=crop",
        "https://images.unsplash.com/photo-1492684223066-81342ee5ff30?q=80&w=800&auto=format&fit=crop",
        "https://images.unsplash.com/photo-1542831371-29b0f74f9713?q=80&w=800&auto=format&fit=crop",
    ]
    for idx, s in enumerate(sites[:30]):
        count = len(proposals.get(str(s["id"]), []))
        cards.append({
            "site_id": s["id"],
            "title": s["name"],
            "desc": (s.get("desc") or "유휴부지 설명이 없습니다.")[:80] + ("..." if len(s.get("desc",""))>80 else ""),
            "location": s.get("address","대전"),
            "time_ago": "업데이트됨",
            "status": "모집중" if count < 5 else "진행중",
            "image": fallback_images[idx % len(fallback_images)]
        })
    return render_template("home.html", active="home", total_proposals=total, cards=cards)

@app.route("/map")
def map_page():
    return render_template("map.html", active="map")

@app.route("/proposals", methods=["GET"])
def proposals_page():
    sites = load_sites()
    props = load_proposals()
    all_items = []
    for s in sites:
        for p in props.get(str(s["id"]), []):
            all_items.append({
                "site_id": s["id"],
                "site_name": s["name"],
                "title": p["title"],
                "content": p["content"],
                "author": p["author"],
                "created_at": p["created_at"]
            })
    all_items.sort(key=lambda x: x["created_at"], reverse=True)
    return render_template("proposals.html", active="proposals", sites=sites, all_proposals=all_items)

@app.route("/proposals", methods=["POST"])
def submit_proposal():
    site_id = request.form.get("site_id")
    title = request.form.get("title")
    content = request.form.get("content")
    author = request.form.get("author")

    if not (site_id and title and content and author):
        return redirect(url_for('proposals_page'))

    props = load_proposals()
    arr = props.get(str(site_id), [])
    new_id = (max([p.get("id", 0) for p in arr]) + 1) if arr else 1
    arr.append({
        "id": new_id,
        "site_id": int(site_id),
        "title": title.strip(),
        "author": author.strip(),
        "content": content.strip(),
        "created_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    })
    props[str(site_id)] = arr
    save_proposals(props)
    return redirect(url_for('map_page') + f'?site_id={site_id}')

@app.route("/profile")
def profile_page():
    total = sum(len(v) for v in load_proposals().values())
    return render_template("profile.html", active="profile", total_proposals=total)

# APIs
@app.route("/api/sites")
def api_sites():
    return jsonify(load_sites())

@app.route("/api/site/<int:site_id>")
def api_site(site_id):
    sites = load_sites()
    site = next((s for s in sites if s["id"] == site_id), None)
    if not site:
        return jsonify({"error": "not found"}), 404
    proposals = load_proposals().get(str(site_id), [])
    site_detail = dict(site)
    site_detail["proposals"] = proposals
    return jsonify(site_detail)

if __name__ == "__main__":
    app.run(debug=True)
