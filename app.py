from flask import Flask, jsonify, render_template, request
import mysql.connector

app = Flask(__name__)

def get_db():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="Gokul@789",
        database="mini_ott_v2"
    )

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/data/<int:user_id>")
def get_data(user_id):
    db = get_db()
    cur = db.cursor(dictionary=True)

    cur.execute("SELECT * FROM Users")
    users = cur.fetchall()

    cur.execute("SELECT * FROM Content")
    movies = cur.fetchall()

    active_uid = user_id if any(u["user_id"] == user_id for u in users) else (users[0]["user_id"] if users else 0)

    # Include c.content_id so frontend knows which cards have been watched
    cur.execute("""
        SELECT w.watch_id, c.content_id, c.title, c.language, w.rating
        FROM Watchlist w
        JOIN Content c ON w.content_id = c.content_id
        WHERE w.user_id = %s
    """, (active_uid,))
    watchlist = cur.fetchall()

    cur.execute("""
        SELECT content_id, title, language, is_premium
        FROM Content
        WHERE content_id NOT IN (
            SELECT content_id FROM Watchlist WHERE user_id = %s
        )
    """, (active_uid,))
    recommended = cur.fetchall()

    cur.execute("""
        SELECT c.title, c.language, COUNT(w.watch_id) AS total_views, ROUND(AVG(w.rating), 1) AS avg_rating
        FROM Content c
        JOIN Watchlist w ON c.content_id = w.content_id
        GROUP BY c.content_id, c.title, c.language
        HAVING AVG(w.rating) >= 4.0
        ORDER BY avg_rating DESC, total_views DESC
    """)
    trending = cur.fetchall()

    db.close()
    return jsonify({
        "active_user_id": active_uid,
        "users": users,
        "movies": movies,
        "watchlist": watchlist,
        "recommended": recommended,
        "trending": trending
    })

@app.route("/api/users", methods=["POST"])
def add_user():
    d = request.json
    db = get_db()
    cur = db.cursor()
    cur.execute("INSERT INTO Users (name, plan_type) VALUES (%s, %s)", (d["name"], d["plan_type"]))
    db.commit()
    db.close()
    return jsonify({"status": "Subscriber added!"})

@app.route("/api/users/<int:user_id>", methods=["DELETE"])
def delete_user(user_id):
    db = get_db()
    cur = db.cursor()
    cur.execute("DELETE FROM Users WHERE user_id = %s", (user_id,))
    db.commit()
    db.close()
    return jsonify({"status": "Subscriber deleted!"})

@app.route("/api/content", methods=["POST"])
def add_content():
    d = request.json
    db = get_db()
    cur = db.cursor()
    cur.execute(
        "INSERT INTO Content (title, language, is_premium) VALUES (%s, %s, %s)",
        (d["title"], d["language"], bool(d["is_premium"]))
    )
    db.commit()
    db.close()
    return jsonify({"status": "Content published!"})

@app.route("/api/content/<int:content_id>", methods=["DELETE"])
def delete_content(content_id):
    db = get_db()
    cur = db.cursor()
    cur.execute("DELETE FROM Content WHERE content_id = %s", (content_id,))
    db.commit()
    db.close()
    return jsonify({"status": "Content deleted!"})

@app.route("/api/upgrade", methods=["POST"])
def upgrade_plan():
    d = request.json
    db = get_db()
    cur = db.cursor()
    try:
        cur.callproc("upgrade_user_plan", [d["user_id"], d["new_plan"]])
        db.commit()
        return jsonify({"status": f"Plan updated to {d['new_plan']} via Stored Procedure!"})
    except mysql.connector.Error as err:
        return jsonify({"error": err.msg}), 400
    finally:
        db.close()

@app.route("/api/check-access", methods=["POST"])
def check_access():
    d = request.json
    db = get_db()
    cur = db.cursor(dictionary=True)
    cur.execute("SELECT plan_type FROM Users WHERE user_id = %s", (d["user_id"],))
    user = cur.fetchone()
    cur.execute("SELECT is_premium FROM Content WHERE content_id = %s", (d["content_id"],))
    content = cur.fetchone()
    db.close()

    if user and content and user["plan_type"] == "Free" and content["is_premium"]:
        return jsonify({"error": "Access Denied: Free users cannot watch VIP/Premium content!"}), 403
    return jsonify({"status": "Allowed"})

@app.route("/api/watch", methods=["POST"])
def add_watch():
    d = request.json
    if not d.get("rating"):
        return jsonify({"error": "Rating is compulsory after watching!"}), 400
    db = get_db()
    cur = db.cursor()
    try:
        cur.execute("""
            INSERT INTO Watchlist (user_id, content_id, rating)
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE rating = VALUES(rating)
        """, (d["user_id"], d["content_id"], int(d["rating"])))
        db.commit()
        return jsonify({"status": "Watchlist & Rating Saved!"})
    except mysql.connector.Error as err:
        return jsonify({"error": err.msg}), 400
    finally:
        db.close()

@app.route("/api/watch/<int:watch_id>", methods=["DELETE"])
def delete_watch(watch_id):
    db = get_db()
    cur = db.cursor()
    cur.execute("DELETE FROM Watchlist WHERE watch_id = %s", (watch_id,))
    db.commit()
    db.close()
    return jsonify({"status": "Removed from Watchlist"})

if __name__ == "__main__":
    app.run(debug=True, port=5001)