from datetime import datetime, timedelta
from app.models import User, EmailOTP, RefreshToken
from app.auth import hash_password, pwd_context
from passlib.context import CryptContext

otp_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def test_signup(client, db):
    # Test successful signup
    response = client.post("/auth/signup", json={
        "email": "signup@example.com",
        "password": "Password123!"
    })
    assert response.status_code == 200
    assert response.json() == {"message": "OTP sent to email"}
    
    # Check that EmailOTP record was created
    otp_record = db.query(EmailOTP).filter(EmailOTP.email == "signup@example.com").first()
    assert otp_record is not None
    assert otp_record.password is not None # Stores the temp hashed password

    # Test signup with already registered email
    # Let's create a user first
    existing_user = User(email="signup@example.com", password=hash_password("Password123!"), is_verified=True)
    db.add(existing_user)
    db.commit()
    
    response = client.post("/auth/signup", json={
        "email": "signup@example.com",
        "password": "DifferentPassword123!"
    })
    assert response.status_code == 400
    assert response.json()["detail"] == "Email already registered"


def test_verify_otp(client, db):
    email = "verify@example.com"
    plain_password = "Password123!"
    temp_password_hash = hash_password(plain_password)
    
    # Create an OTP record in database
    otp = "123456"
    hashed_otp = otp_context.hash(otp)
    expires_at = datetime.utcnow() + timedelta(minutes=5)
    
    db.add(EmailOTP(
        email=email,
        otp=hashed_otp,
        password=temp_password_hash,
        expires_at=expires_at
    ))
    db.commit()

    # Verify OTP
    response = client.post("/auth/verify-otp", json={
        "email": email,
        "otp": otp
    })
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"

    # Verify user was created and is verified
    user = db.query(User).filter(User.email == email).first()
    assert user is not None
    assert user.is_verified is True
    
    # Check that OTP record was deleted
    otp_record = db.query(EmailOTP).filter(EmailOTP.email == email).first()
    assert otp_record is None


def test_verify_otp_invalid(client, db):
    email = "verify_fail@example.com"
    otp = "123456"
    hashed_otp = otp_context.hash(otp)
    expires_at = datetime.utcnow() + timedelta(minutes=5)
    
    db.add(EmailOTP(
        email=email,
        otp=hashed_otp,
        expires_at=expires_at
    ))
    db.commit()

    # Wrong OTP
    response = client.post("/auth/verify-otp", json={
        "email": email,
        "otp": "wrong1"
    })
    assert response.status_code == 400
    assert "Invalid OTP" in response.json()["detail"]


def test_login_success(client, db):
    email = "login@example.com"
    password = "Password123!"
    
    user = User(
        email=email,
        password=hash_password(password),
        is_verified=True,
        is_active=True
    )
    db.add(user)
    db.commit()

    response = client.post("/auth/login", json={
        "email": email,
        "password": password
    })
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"


def test_login_unverified(client, db):
    email = "unverified@example.com"
    password = "Password123!"
    
    user = User(
        email=email,
        password=hash_password(password),
        is_verified=False,
        is_active=True
    )
    db.add(user)
    db.commit()

    response = client.post("/auth/login", json={
        "email": email,
        "password": password
    })
    assert response.status_code == 403
    assert response.json()["detail"] == "Email not verified"


def test_login_invalid_credentials(client, db):
    email = "login_fail@example.com"
    password = "Password123!"
    
    user = User(
        email=email,
        password=hash_password(password),
        is_verified=True,
        is_active=True
    )
    db.add(user)
    db.commit()

    response = client.post("/auth/login", json={
        "email": email,
        "password": "wrong_password"
    })
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid credentials"


def test_token_refresh_flow(client, db):
    # Create user
    user = User(email="refresh@example.com", password=hash_password("Password123!"), is_verified=True)
    db.add(user)
    db.commit()
    db.refresh(user)

    # Add refresh token to DB
    old_token_str = "old-refresh-token-uuid"
    db.add(RefreshToken(
        user_id=user.id,
        token=old_token_str,
        expires_at=datetime.utcnow() + timedelta(days=7),
        is_revoked=False
    ))
    db.commit()

    # Refresh token
    response = client.post(f"/auth/refresh?refresh_token={old_token_str}")
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["refresh_token"] != old_token_str

    # Verify old token is revoked in DB
    old_token_rec = db.query(RefreshToken).filter(RefreshToken.token == old_token_str).first()
    assert old_token_rec.is_revoked is True
    assert old_token_rec.rotated_at is not None

    # Test Reuse Detection (reusing old_token_str should revoke everything and return 401)
    response_reuse = client.post(f"/auth/refresh?refresh_token={old_token_str}")
    assert response_reuse.status_code == 401
    assert "Token reuse detected" in response_reuse.json()["detail"]

    # Verify all tokens for this user are now revoked
    tokens = db.query(RefreshToken).filter(RefreshToken.user_id == user.id).all()
    for t in tokens:
        assert t.is_revoked is True


def test_forgot_and_reset_password(client, db):
    email = "reset@example.com"
    
    user = User(
        email=email,
        password=hash_password("OldPassword123!"),
        is_verified=True,
        is_active=True
    )
    db.add(user)
    db.commit()

    # Trigger forgot password
    response = client.post("/auth/forgot-password", json={"email": email})
    assert response.status_code == 200
    assert response.json() == {"message": "OTP sent for password reset"}

    # Fetch the generated OTP
    otp_record = db.query(EmailOTP).filter(EmailOTP.email == email).first()
    assert otp_record is not None
    
    # We must insert a known OTP for verification since we mock generate/send
    otp = "654321"
    otp_record.otp = otp_context.hash(otp)
    db.commit()

    # Reset password with correct OTP
    response = client.post("/auth/reset-password", json={
        "email": email,
        "otp": otp,
        "new_password": "NewPassword123!"
    })
    assert response.status_code == 200
    assert response.json() == {"message": "Password reset successful"}

    # Verify password was updated
    db.refresh(user)
    assert pwd_context.verify("NewPassword123!", user.password)


def test_csrf_token(client):
    response = client.get("/auth/csrf-token")
    assert response.status_code == 200
    assert "csrf_token" in response.json()
    assert response.cookies.get("csrf_token") is not None
