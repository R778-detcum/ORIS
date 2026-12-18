from flask import Flask, render_template, request, redirect, url_for, session, abort
import sqlite3
import os
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'super_secret_key_for_sessions'
app.config["DATABASE"] = "app.db"

class ValidationError(ValueError):
    """Ошибка валидации входных данных."""
    pass


def validate_username(username):
    if not isinstance(username, str):
        raise ValidationError("Логин должен быть строкой")
    cleaned = username.strip()
    if not cleaned:
        raise ValidationError("Логин не может быть пустым")
    if len(cleaned) < 3 or len(cleaned) > 24:
        raise ValidationError("Логин должен содержать от 3 до 24 символов")
    return cleaned


def validate_password(password):
    if not isinstance(password, str):
        raise ValidationError("Пароль должен быть строкой")
    if not password or not password.strip():
        raise ValidationError("Пароль не может быть пустым")
    if len(password) < 4 or len(password) > 64:
        raise ValidationError("Пароль должен содержать от 4 до 64 символов")
    return password


def validate_task_data(title, description, priority="Low"):
    if not isinstance(title, str) or not title.strip():
        raise ValidationError("Название задачи не может быть пустым")
    if not isinstance(description, str) or not description.strip():
        raise ValidationError("Описание задачи не может быть пустым")
    if priority not in {"High", "Low"}:
        raise ValidationError("Приоритет должен быть High или Low")
    return title.strip(), description.strip(), priority

def connect_db():
    db = sqlite3.connect(app.config["DATABASE"])
    db.row_factory = sqlite3.Row
    return db


def init_db():
    with connect_db() as db:
        db.execute(
            """CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL)""")
        db.execute(
            """CREATE TABLE IF NOT EXISTS categories (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL)""")
        db.execute(
            """CREATE TABLE IF NOT EXISTS tasks (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, category_id INTEGER, title TEXT NOT NULL, description TEXT NOT NULL, priority TEXT NOT NULL, done BOOLEAN NOT NULL DEFAULT 0, FOREIGN KEY (user_id) REFERENCES users(id), FOREIGN KEY (category_id) REFERENCES categories(id))""")
        cursor = db.execute("SELECT COUNT(*) FROM categories")
        if cursor.fetchone()[0] == 0:
            db.execute("INSERT INTO categories (name) VALUES ('Работа')")
            db.execute("INSERT INTO categories (name) VALUES ('Личное')")
        db.commit()


if not os.environ.get("IDEA_BOX_TESTING"):
    init_db()

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        try:
            username = validate_username(username)
            password = validate_password(password)
        except ValidationError as e:
            return render_template("register.html", error=str(e))
        db = connect_db()
        user = db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        if user:
            db.close()
            return render_template("register.html", error="Пользователь уже существует")
        hashed_pw = generate_password_hash(password)
        db.execute("INSERT INTO users (username, password_hash) VALUES (?, ?)", (username, hashed_pw))
        db.commit()
        db.close()
        return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        db = connect_db()
        user = db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("index"))
        else:
            return render_template("login.html", error="Неверный логин или пароль")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
def index():
    if "user_id" not in session:
        return redirect(url_for("login"))

    search_query = request.args.get("search", "").strip()
    sort_by = request.args.get("sort", "id")
    order = request.args.get("order", "desc")
    priority_filter = request.args.get("priority", "all")
    status_filter = request.args.get("status", "all")

    db = connect_db()
    query = """
        SELECT tasks.*, categories.name AS category_name 
        FROM tasks 
        LEFT JOIN categories ON tasks.category_id = categories.id 
        WHERE tasks.user_id = ?
    """
    params = [session["user_id"]]

    if search_query:
        query += " AND (tasks.title LIKE ? OR tasks.description LIKE ?)"
        params.extend([f"%{search_query}%", f"%{search_query}%"])

    if priority_filter != "all":
        query += " AND tasks.priority = ?"
        params.append(priority_filter)

    if status_filter == "done":
        query += " AND tasks.done = 1"
    elif status_filter == "active":
        query += " AND tasks.done = 0"

    valid_sorts = {"id": "tasks.id", "title": "tasks.title", "priority": "tasks.priority"}
    sort_column = valid_sorts.get(sort_by, "tasks.id")
    sort_order = "DESC" if order == "desc" else "ASC"
    query += f" ORDER BY {sort_column} {sort_order}"

    tasks = db.execute(query, params).fetchall()
    db.close()

    return render_template("index.html", tasks=tasks, search_query=search_query,
                           sort_by=sort_by, order=order,
                           priority_filter=priority_filter, status_filter=status_filter)


@app.route("/tasks/add", methods=["GET", "POST"])
def add_task():
    if "user_id" not in session:
        return redirect(url_for("login"))
    db = connect_db()
    if request.method == "POST":
        title = request.form.get("title", "")
        description = request.form.get("description", "")
        priority = request.form.get("priority", "Low")
        category_id = request.form.get("category_id")
        try:
            title, description, priority = validate_task_data(title, description, priority)
        except ValidationError as e:
            categories = db.execute("SELECT * FROM categories").fetchall()
            db.close()
            return render_template("add.html", categories=categories,
                                   errors=[str(e)],
                                   title=title, description=description)
        db.execute(""" INSERT INTO tasks (user_id, category_id, title, description, priority, done)
                       VALUES (?, ?, ?, ?, ?, 0) """,
                   (session["user_id"], category_id, title, description, priority))
        db.commit()
        db.close()
        return redirect(url_for("index"))
    categories = db.execute("SELECT * FROM categories").fetchall()
    db.close()
    return render_template("add.html", categories=categories)


@app.route("/tasks/<int:task_id>")
def detail(task_id):
    if "user_id" not in session:
        return redirect(url_for("login"))
    db = connect_db()
    task = db.execute("""
        SELECT tasks.*, categories.name AS category_name 
        FROM tasks 
        LEFT JOIN categories ON tasks.category_id = categories.id 
        WHERE tasks.id = ? AND tasks.user_id = ?
    """, (task_id, session["user_id"])).fetchone()
    db.close()

    if task is None:
        return "Task not found or access denied", 404
    return render_template("detail.html", task=task)


@app.route("/tasks/<int:task_id>/edit", methods=["GET", "POST"])
def edit_task(task_id):
    if "user_id" not in session:
        return redirect(url_for("login"))
    db = connect_db()
    task = db.execute("SELECT * FROM tasks WHERE id = ? AND user_id = ?",
                      (task_id, session["user_id"])).fetchone()
    if task is None:
        db.close()
        return "Task not found", 404
    if request.method == "POST":
        title = request.form.get("title", "")
        description = request.form.get("description", "")
        priority = request.form.get("priority", "Low")
        category_id = request.form.get("category_id")
        try:
            title, description, priority = validate_task_data(title, description, priority)
        except ValidationError as e:
            categories = db.execute("SELECT * FROM categories").fetchall()
            db.close()
            return render_template("edit.html", task=task, categories=categories,
                                   errors=[str(e)])
        db.execute(""" UPDATE tasks SET title=?, description=?, priority=?, category_id=?
                       WHERE id=? AND user_id=? """,
                   (title, description, priority, category_id, task_id, session["user_id"]))
        db.commit()
        db.close()
        return redirect(url_for("detail", task_id=task_id))
    categories = db.execute("SELECT * FROM categories").fetchall()
    db.close()
    return render_template("edit.html", task=task, categories=categories)


@app.route("/tasks/<int:task_id>/delete", methods=["POST"])
def delete_task(task_id):
    if "user_id" in session:
        db = connect_db()
        db.execute("DELETE FROM tasks WHERE id = ? AND user_id = ?", (task_id, session["user_id"]))
        db.commit()
        db.close()
    return redirect(url_for("index"))


@app.route("/tasks/<int:task_id>/done", methods=["POST"])
def done_task(task_id):
    if "user_id" in session:
        db = connect_db()
        task = db.execute("SELECT done FROM tasks WHERE id = ? AND user_id = ?",
                          (task_id, session["user_id"])).fetchone()
        if task:
            new_status = 0 if task["done"] == 1 else 1
            db.execute("UPDATE tasks SET done = ? WHERE id = ?", (new_status, task_id))
            db.commit()
        db.close()
    return redirect(url_for("index"))

if __name__ == "__main__":
    app.run(debug=True)