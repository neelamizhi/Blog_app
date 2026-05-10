from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import os
from datetime import datetime

app = Flask(__name__)
app.secret_key = "your_secret_key_here"

def init_db():
    conn = sqlite3.connect("blog.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            author TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

def get_db():
    conn = sqlite3.connect("blog.db")
    conn.row_factory = sqlite3.Row
    return conn

def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user" not in session:
            flash("Please login first!")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated

@app.route("/")
def home():
    conn = get_db()
    posts = conn.execute("SELECT * FROM posts ORDER BY created_at DESC").fetchall()
    conn.close()
    return render_template("home.html", posts=posts)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        hashed = generate_password_hash(password)
        try:
            conn = get_db()
            conn.execute("INSERT INTO users (username, password, created_at) VALUES (?, ?, ?)",
                        (username, hashed, datetime.now().strftime("%Y-%m-%d %H:%M")))
            conn.commit()
            conn.close()
            flash("Registration successful! Please login.")
            return redirect(url_for("login"))
        except:
            flash("Username already exists!")
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        conn.close()
        if user and check_password_hash(user["password"], password):
            session["user"] = username
            flash(f"Welcome back {username}!")
            return redirect(url_for("home"))
        flash("Invalid username or password!")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.pop("user", None)
    flash("Logged out successfully!")
    return redirect(url_for("home"))

@app.route("/post/new", methods=["GET", "POST"])
@login_required
def new_post():
    if request.method == "POST":
        title = request.form["title"]
        content = request.form["content"]
        conn = get_db()
        conn.execute("INSERT INTO posts (title, content, author, created_at) VALUES (?, ?, ?, ?)",
                    (title, content, session["user"], datetime.now().strftime("%Y-%m-%d %H:%M")))
        conn.commit()
        conn.close()
        flash("Post created!")
        return redirect(url_for("home"))
    return render_template("new_post.html")

@app.route("/post/<int:id>")
def view_post(id):
    conn = get_db()
    post = conn.execute("SELECT * FROM posts WHERE id = ?", (id,)).fetchone()
    conn.close()
    if not post:
        flash("Post not found!")
        return redirect(url_for("home"))
    return render_template("view_post.html", post=post)

@app.route("/post/<int:id>/edit", methods=["GET", "POST"])
@login_required
def edit_post(id):
    conn = get_db()
    post = conn.execute("SELECT * FROM posts WHERE id = ?", (id,)).fetchone()
    conn.close()
    if not post or post["author"] != session["user"]:
        flash("Unauthorized!")
        return redirect(url_for("home"))
    if request.method == "POST":
        title = request.form["title"]
        content = request.form["content"]
        conn = get_db()
        conn.execute("UPDATE posts SET title = ?, content = ? WHERE id = ?", (title, content, id))
        conn.commit()
        conn.close()
        flash("Post updated!")
        return redirect(url_for("view_post", id=id))
    return render_template("edit_post.html", post=post)

@app.route("/post/<int:id>/delete")
@login_required
def delete_post(id):
    conn = get_db()
    post = conn.execute("SELECT * FROM posts WHERE id = ?", (id,)).fetchone()
    if post and post["author"] == session["user"]:
        conn.execute("DELETE FROM posts WHERE id = ?", (id,))
        conn.commit()
        flash("Post deleted!")
    conn.close()
    return redirect(url_for("home"))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
