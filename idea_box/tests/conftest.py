import os
import sqlite3

os.environ["IDEA_BOX_TESTING"] = "1"

import pytest
from werkzeug.security import generate_password_hash

import app as app_module


TEST_PASSWORD = "TestPassword123"


@pytest.fixture
def password_hash():
    return generate_password_hash(TEST_PASSWORD)


@pytest.fixture
def app(tmp_path, monkeypatch, password_hash):
    test_db = str(tmp_path / "test_idea_box.db")

    monkeypatch.setitem(app_module.app.config, "DATABASE", test_db)
    monkeypatch.setitem(app_module.app.config, "TESTING", True)

    app_module.init_db()

    connection = sqlite3.connect(test_db)
    connection.row_factory = sqlite3.Row

    connection.executemany(
        "INSERT INTO users (id, username, password_hash) VALUES (?, ?, ?)",
        [
            (1, "alice", password_hash),
            (2, "bob", password_hash),
        ],
    )
    connection.executemany(
        """INSERT INTO tasks (id, user_id, category_id, title, description, priority, done)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        [
            (1, 1, 1, "Купить хлеб", "Сходить в магазин за хлебом", "High", 0),
            (2, 2, 2, "Прочитать книгу", "Дочитать главу по Flask", "Low", 0),
            (3, 1, 2, "Сделать ДЗ", "Написать тесты для проекта", "High", 1),
        ],
    )
    connection.commit()
    connection.close()

    return app_module.app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def db(app):
    connection = sqlite3.connect(app.config["DATABASE"])
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    yield connection
    connection.close()


@pytest.fixture
def auth_client(client):
    response = client.post(
        "/login",
        data={"username": "alice", "password": TEST_PASSWORD},
        follow_redirects=False,
    )
    assert response.status_code == 302
    return client


@pytest.fixture
def other_client(app):
    client = app.test_client()
    response = client.post(
        "/login",
        data={"username": "bob", "password": TEST_PASSWORD},
        follow_redirects=False,
    )
    assert response.status_code == 302
    return client