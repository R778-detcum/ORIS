TEST_PASSWORD = "TestPassword123"


def test_session_has_no_user_id_before_login(client):
    with client.session_transaction() as sess:
        assert "user_id" not in sess
        assert "username" not in sess


def test_session_contains_user_data_after_login(client):
    response = client.post(
        "/login",
        data={"username": "alice", "password": TEST_PASSWORD},
    )
    assert response.status_code == 302
    with client.session_transaction() as sess:
        assert sess["user_id"] == 1
        assert sess["username"] == "alice"


def test_session_cleared_after_logout(auth_client):
    response = auth_client.get("/logout")
    assert response.status_code == 302
    with auth_client.session_transaction() as sess:
        assert "user_id" not in sess
        assert "username" not in sess