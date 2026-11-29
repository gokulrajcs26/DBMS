from flask import Flask, jsonify, render_template, request
import mysql.connector

app = Flask(__name__)

def get_db():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="Eeshanye@267",
        database="mini_ott"
    )

@app.route("/")
def index():
    return render_template("index.html")

# READ: Fetch all movies + User's Watchlist using JOIN
@app.route("/api/data/<int:user_id>")
def get_data(user_id):
    db = get_db()
    cur = db.cursor(dictionary=True)
    
    cur.execute("SELECT * FROM Content")
    movies = cur.fetchall()
    
    cur.execute("""
        SELECT w.watch_id, c.title, c.language, w.rating 
        FROM Watchlist w 
        JOIN Content c ON w.content_id = c.content_id 
        WHERE w.user_id = %s
    """, (user_id,))
    watchlist = cur.fetchall()
    
    db.close()
    return jsonify({"movies": movies, "watchlist": watchlist})

# CREATE: Insert into Watchlist
@app.route("/api/watch", methods=["POST"])
def add_watch():
    d = request.json
    db = get_db()
    cur = db.cursor()
    try:
        cur.execute(
            "INSERT INTO Watchlist (user_id, content_id, rating) VALUES (%s, %s, %s)",
            (d["user_id"], d["content_id"], d["rating"])
        )
        db.commit()
        return jsonify({"status": "Saved"})
    except mysql.connector.Error as err:
        return jsonify({"error": err.msg}), 400
    finally:
        db.close()

# DELETE: Remove from Watchlist
@app.route("/api/watch/<int:watch_id>", methods=["DELETE"])
def delete_watch(watch_id):
    db = get_db()
    cur = db.cursor()
    cur.execute("DELETE FROM Watchlist WHERE watch_id = %s", (watch_id,))
    db.commit()
    db.close()
    return jsonify({"status": "Deleted"})

if __name__ == "__main__":
    app.run(debug=True)