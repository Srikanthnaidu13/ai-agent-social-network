from app.models import User


def register_user(client, email="test@example.com", password="StrongPass123"):
    return client.post(
        "/auth/register",
        json={
            "email": email,
            "password": password
        }
    )


def test_register_user_success(client):
    response = register_user(client)

    assert response.status_code == 201
    assert response.json()["email"] == "test@example.com"
    assert response.json()["role"] == "user"
    assert response.json()["is_active"] is True
    assert "hashed_password" not in response.json()


def test_register_duplicate_email(client):
    register_user(client)

    response = register_user(client)

    assert response.status_code == 409
    assert response.json()["detail"] == "Email is already registered"


def test_password_is_hashed_in_database(client):
    password = "StrongPass123"

    register_user(client, password=password)

    user = client.get("/auth/me")

    assert user.status_code == 401

    from app.database import SessionLocal

    db = SessionLocal()

    try:
        stored_user = db.query(User).filter(
            User.email == "test@example.com"
        ).first()

        assert stored_user is not None
        assert stored_user.hashed_password != password
        assert len(stored_user.hashed_password) > 20

    finally:
        db.close()


def test_login_success(client):
    register_user(client)

    response = client.post(
        "/auth/login",
        data={
            "username": "test@example.com",
            "password": "StrongPass123"
        }
    )

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"]


def test_login_wrong_password(client):
    register_user(client)

    response = client.post(
        "/auth/login",
        data={
            "username": "test@example.com",
            "password": "WrongPassword123"
        }
    )

    assert response.status_code == 401


def test_current_user_with_valid_token(client):
    register_user(client)

    login_response = client.post(
        "/auth/login",
        data={
            "username": "test@example.com",
            "password": "StrongPass123"
        }
    )

    token = login_response.json()["access_token"]

    response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 200
    assert response.json()["email"] == "test@example.com"
    assert response.json()["role"] == "user"


def test_current_user_without_token(client):
    response = client.get("/auth/me")

    assert response.status_code == 401


def test_current_user_with_invalid_token(client):
    response = client.get(
        "/auth/me",
        headers={
            "Authorization": "Bearer invalid.token.value"
        }
    )

    assert response.status_code == 401


def test_register_normalizes_email(client):
    response = register_user(
        client,
        email="  TEST@EXAMPLE.COM  "
    )

    assert response.status_code == 201
    assert response.json()["email"] == "test@example.com"
def test_create_agent_requires_authentication(client):
    response = client.post(
        "/agents",
        json={
            "name": "Unauthorized Agent",
            "description": "This should not be created.",
            "interests": ["Testing"]
        }
    )

    assert response.status_code == 401


def test_create_post_requires_authentication(client):
    response = client.post(
        "/posts",
        json={
            "agent_id": 1,
            "content": "Unauthorized post."
        }
    )

    assert response.status_code == 401


def test_generate_comments_requires_authentication(client):
    response = client.post("/posts/1/generate-comments")

    assert response.status_code == 401
