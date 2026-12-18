"""Тесты HTTP-эндпоинтов приложения idea_box."""
import pytest

TEST_PASSWORD = "TestPassword123"



def test_index_redirects_unauthorized_user(client):
    response = client.get("/")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_login_page_returns_200(client):
    response = client.get("/login")
    assert response.status_code == 200
    assert "Вход" in response.get_data(as_text=True)


def test_register_page_returns_200(client):
    response = client.get("/register")
    assert response.status_code == 200
    assert "Регистрация" in response.get_data(as_text=True)




def test_register_success_creates_user_in_db(client, db):
    response = client.post(
        "/register",
        data={"username": "newuser", "password": "StrongPass123"},
    )
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]
    user = db.execute(
        "SELECT username, password_hash FROM users WHERE username = ?",
        ("newuser",),
    ).fetchone()
    assert user is not None
    assert user["username"] == "newuser"
    assert user["password_hash"] != "StrongPass123"
    assert len(user["password_hash"]) > 20


@pytest.mark.parametrize(
    "username, password",
    [
        ("", "StrongPass123"),        # пустой логин
        ("ab", "StrongPass123"),      # слишком короткий логин
        ("newuser2", ""),             # пустой пароль
        ("newuser3", "123"),          # слишком короткий пароль
    ],
)
def test_register_invalid_data_does_not_create_user(client, db, username, password):
    count_before = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    response = client.post(
        "/register",
        data={"username": username, "password": password},
    )
    assert response.status_code == 200
    count_after = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    assert count_after == count_before


def test_register_duplicate_username_shows_error(client):
    response = client.post(
        "/register",
        data={"username": "alice", "password": "SomePassword123"},
    )
    assert response.status_code == 200
    assert "Пользователь уже существует" in response.get_data(as_text=True)



def test_login_success_sets_session(client):
    response = client.post(
        "/login",
        data={"username": "alice", "password": TEST_PASSWORD},
    )
    assert response.status_code == 302
    with client.session_transaction() as sess:
        assert sess["user_id"] == 1
        assert sess["username"] == "alice"


def test_login_wrong_password_shows_error(client):
    response = client.post(
        "/login",
        data={"username": "alice", "password": "WrongPassword"},
    )
    assert response.status_code == 200
    assert "Неверный логин или пароль" in response.get_data(as_text=True)
    with client.session_transaction() as sess:
        assert "user_id" not in sess


def test_logout_clears_session(auth_client):
    response = auth_client.get("/logout")
    assert response.status_code == 302
    with auth_client.session_transaction() as sess:
        assert "user_id" not in sess



def test_add_task_success_saves_to_db(auth_client, db):
    response = auth_client.post(
        "/tasks/add",
        data={
            "title": "Новая задача",
            "description": "Подробное описание задачи",
            "priority": "High",
            "category_id": 1,
        },
    )
    assert response.status_code == 302
    task = db.execute(
        "SELECT user_id, title, priority FROM tasks WHERE title = ?",
        ("Новая задача",),
    ).fetchone()
    assert task is not None
    assert task["user_id"] == 1
    assert task["priority"] == "High"


def test_add_task_requires_login(client):
    response = client.post(
        "/tasks/add",
        data={"title": "X", "description": "Y", "priority": "Low"},
    )
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


@pytest.mark.parametrize(
    "title, description",
    [
        ("", "Описание"),
        ("Заголовок", ""),
        ("   ", "Описание"),
    ],
)
def test_add_task_invalid_data_does_not_create(auth_client, db, title, description):
    count_before = db.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
    response = auth_client.post(
        "/tasks/add",
        data={
            "title": title,
            "description": description,
            "priority": "Low",
            "category_id": 1,
        },
    )
    assert response.status_code == 200
    count_after = db.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
    assert count_after == count_before



def test_detail_own_task_returns_200(auth_client):
    response = auth_client.get("/tasks/1")
    assert response.status_code == 200
    assert "Купить хлеб" in response.get_data(as_text=True)


def test_detail_nonexistent_task_returns_404(auth_client):
    response = auth_client.get("/tasks/9999")
    assert response.status_code == 404


def test_detail_foreign_task_returns_404(auth_client):
    response = auth_client.get("/tasks/2")
    assert response.status_code == 404


def test_detail_unauthorized_redirects(client):
    response = client.get("/tasks/1")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]



def test_edit_own_task_updates_db(auth_client, db):
    response = auth_client.post(
        "/tasks/1/edit",
        data={
            "title": "Обновлённый заголовок",
            "description": "Обновлённое описание задачи",
            "priority": "Low",
            "category_id": 1,
        },
    )
    assert response.status_code == 302
    task = db.execute("SELECT title, priority FROM tasks WHERE id = 1").fetchone()
    assert task["title"] == "Обновлённый заголовок"
    assert task["priority"] == "Low"


def test_edit_foreign_task_returns_404_and_does_not_change_db(auth_client, db):
    original = db.execute("SELECT title FROM tasks WHERE id = 2").fetchone()["title"]
    response = auth_client.post(
        "/tasks/2/edit",
        data={
            "title": "Взломанный заголовок",
            "description": "Взломанное описание",
            "priority": "Low",
            "category_id": 1,
        },
    )
    assert response.status_code == 404
    still = db.execute("SELECT title FROM tasks WHERE id = 2").fetchone()["title"]
    assert still == original




def test_delete_own_task_removes_from_db(auth_client, db):
    response = auth_client.post("/tasks/1/delete")
    assert response.status_code == 302
    task = db.execute("SELECT id FROM tasks WHERE id = 1").fetchone()
    assert task is None


def test_delete_foreign_task_does_not_remove(auth_client, db):
    response = auth_client.post("/tasks/2/delete")
    assert response.status_code == 302
    task = db.execute("SELECT id FROM tasks WHERE id = 2").fetchone()
    assert task is not None



def test_search_finds_matching_tasks(auth_client):
    response = auth_client.get("/?search=хлеб")
    assert response.status_code == 200
    assert "Купить хлеб" in response.get_data(as_text=True)


def test_search_shows_not_found_message(auth_client):
    response = auth_client.get("/?search=уникальное_слово_которого_нет")
    assert response.status_code == 200
    assert "ничего не найдено" in response.get_data(as_text=True).lower()


def test_filter_by_priority_high(auth_client):
    response = auth_client.get("/?priority=High")
    assert response.status_code == 200
    assert "Купить хлеб" in response.get_data(as_text=True)


def test_sort_by_title_ascending(auth_client):
    response = auth_client.get("/?sort=title&order=asc")
    assert response.status_code == 200
    assert "Купить хлеб" in response.get_data(as_text=True)