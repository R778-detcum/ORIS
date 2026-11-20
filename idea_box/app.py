from flask import Flask, render_template, request, redirect, url_for

app = Flask(__name__)

tasks = [
    {
        "id": 1,
        "title": "Learn Flask",
        "description": "Some description",
        "priority": "High",
        "done": False
    },
    {
        "id": 2,
        "title": "Create a portfolio",
        "description": "Make a personal website",
        "priority": "Low",
        "done": True
    },
    {
        "id": 3,
        "title": "Пройти 10к шагов",
        "description": "Погулять на свежем воздухе",
        "priority": "High",
        "done": False
    }
]

@app.route("/")
def index():
    current_filter = request.args.get("priority","all")
    if current_filter == "high":
        filtered_tasks = [t for t in tasks if t["priority"] == "High"]
    elif current_filter == "low":
        filtered_tasks = [t for t in tasks if t["priority"] == "Low"]
    else:
        filtered_tasks = tasks
    return render_template("index.html", tasks = filtered_tasks, current_filter=current_filter)

@app.route("/task/<int:task_id>/done", methods=["POST"])
def done_task(task_id):
    for task in tasks:
        if task["id"] == task_id:
            task["done"] = not task["done"]
            break
    return redirect(url_for("index"))

@app.route("/task/<int:task_id>/delete", methods=["POST"])
def delete_task(task_id):
    global tasks
    tasks = [t for t in tasks if t["id"] != task_id]
    return redirect(url_for("index"))

@app.route("/tasks/<int:task_id>")
def detail(task_id):
    task = None
    for item in tasks:
        if item["id"] == task_id:
            task = item
            break
    if task is None:
        return "Task not found", 404
    return render_template("detail.html", task=task)


@app.route("/tasks/<int:task_id>/edit", methods=["GET", "POST"])
def edit_task(task_id):

    task = None
    for item in tasks:
        if item["id"] == task_id:
            task = item
            break

    if task is None:
        return "Task not found", 404


    if request.method == "POST":

        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        priority = request.form.get("priority", "Low")


        errors = []
        if not title:
            errors.append("Название обязательно")
        if not description:
            errors.append("Описание обязательно")

        if errors:
            return render_template("edit.html", task=task, errors=errors, title=title, description=description)


        task["title"] = title
        task["description"] = description
        task["priority"] = priority


        return redirect(url_for("detail", task_id=task_id))


    return render_template("edit.html", task=task)



@app.route("/tasks/add", methods=["GET", "POST"])
def add_task():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        priority = request.form.get("priority", "Low")

        errors = []
        if not title: errors.append("название обязательно")
        if not description: errors.append("описание обязательно")

        if errors:
            return render_template("add.html", errors=errors, title=title, description=description)

        new_task = {
            "id": len(tasks) + 1,
            "title": title,
            "description": description,
            "priority": priority,
            "done": False
        }
        tasks.append(new_task)
        return redirect(url_for("index"))

    return render_template("add.html")

if __name__ == "__main__":
    app.run(debug=True)