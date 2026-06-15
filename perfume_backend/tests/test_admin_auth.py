from app.models import User
from app.auth import hash_password

def test_admin_login_success(client, db):
    email = "admin_login@example.com"
    password = "adminpassword123"
    
    # Create an admin user in DB
    user = User(
        email=email,
        password=hash_password(password),
        role="admin",
        is_verified=True,
        is_active=True
    )
    db.add(user)
    db.commit()

    # Login
    response = client.post("/api/v1/admin/auth/login", json={
        "email": email,
        "password": password
    })
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_admin_login_wrong_role(client, db):
    email = "user_login@example.com"
    password = "userpassword123"
    
    # Create a regular user in DB
    user = User(
        email=email,
        password=hash_password(password),
        role="user",
        is_verified=True,
        is_active=True
    )
    db.add(user)
    db.commit()

    # Attempt admin login
    response = client.post("/api/v1/admin/auth/login", json={
        "email": email,
        "password": password
    })
    assert response.status_code == 403
    assert response.json()["detail"] == "Not an admin account"


def test_admin_login_invalid_credentials(client, db):
    email = "admin_fail@example.com"
    password = "adminpassword123"
    
    # Create an admin user in DB
    user = User(
        email=email,
        password=hash_password(password),
        role="admin",
        is_verified=True,
        is_active=True
    )
    db.add(user)
    db.commit()

    # Attempt admin login with wrong password
    response = client.post("/api/v1/admin/auth/login", json={
        "email": email,
        "password": "wrongpassword"
    })
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"
