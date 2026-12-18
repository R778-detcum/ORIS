"""Unit-тесты отдельных функций валидации и хеширования пароля."""
import pytest
from werkzeug.security import check_password_hash

from app import (
    ValidationError,
    validate_username,
    validate_password,
    validate_task_data,
)


@pytest.mark.parametrize(
    "raw_username, expected",
    [
        ("alice", "alice"),
        ("  bob_123  ", "bob_123"),
        ("abc", "abc"),            # граница: ровно 3 символа
        ("a" * 24, "a" * 24),      # граница: ровно 24 символа
    ],
)
def test_validate_username_success(raw_username, expected):
    assert validate_username(raw_username) == expected


@pytest.mark.parametrize(
    "bad_username",
    [
        "",
        "   ",
        "ab",           # меньше 3 символов
        "a" * 25,       # больше 24 символов
        123,            # не строка
    ],
)
def test_validate_username_failed(bad_username):
    with pytest.raises(ValidationError):
        validate_username(bad_username)


@pytest.mark.parametrize(
    "password",
    [
        "1234",         # граница: ровно 4 символа
        "secret",
        "a" * 64,       # граница: ровно 64 символа
    ],
)
def test_validate_password_success(password):
    assert validate_password(password) == password


@pytest.mark.parametrize(
    "bad_password",
    [
        "",
        "    ",
        "123",          # меньше 4 символов
        "a" * 65,       # больше 64 символов
        None,           # не строка
    ],
)
def test_validate_password_failed(bad_password):
    with pytest.raises(ValidationError):
        validate_password(bad_password)


def test_validate_task_data_success():
    title, description, priority = validate_task_data(
        "  Купить хлеб  ", "  Сходить в магазин  ", "High"
    )
    assert title == "Купить хлеб"
    assert description == "Сходить в магазин"
    assert priority == "High"


@pytest.mark.parametrize(
    "title, description, priority",
    [
        ("", "Описание", "Low"),
        ("   ", "Описание", "Low"),
        ("Заголовок", "", "Low"),
        ("Заголовок", "Описание", "Medium"),  # недопустимый приоритет
    ],
)
def test_validate_task_data_failed(title, description, priority):
    with pytest.raises(ValidationError):
        validate_task_data(title, description, priority)


def test_password_hash_matches_and_differs(password_hash):
    """Используем фикстуру password_hash из conftest.py."""
    assert check_password_hash(password_hash, "TestPassword123") is True
    assert check_password_hash(password_hash, "WrongPassword") is False