import os
import sys
from unittest.mock import MagicMock

# Add the parent directory to Python path to import app correctly
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# 1. Disable SlowAPI rate limiting and mock other core features before importing app modules
import slowapi
from slowapi import Limiter
from slowapi.util import get_remote_address

# Mock Cloudinary
import cloudinary
import cloudinary.uploader
cloudinary.config = MagicMock()
cloudinary.uploader.upload = MagicMock(return_value={
    "secure_url": "https://res.cloudinary.com/mock-cloud/image/upload/v123456/mock_image.jpg",
    "public_id": "mock_image_id"
})

# Mock Razorpay
import razorpay
mock_razorpay_client = MagicMock()
def mock_order_create(data):
    return {
        "id": "order_mock123_razorpay",
        "amount": data["amount"],
        "currency": "INR",
        "status": "created"
    }
mock_razorpay_client.order.create.side_effect = mock_order_create
razorpay.Client = MagicMock(return_value=mock_razorpay_client)

# Mock Email sending
import app.core.email_oauth2
app.core.email_oauth2.send_otp_email = MagicMock(return_value=True)
app.core.email_oauth2.send_password_reset_email = MagicMock(return_value=True)

# Mock CSRF check globally to avoid csrf errors during test REST calls
import app.core.csrf
app.core.csrf.validate_csrf_token = lambda request: None

# Disable rate limiter
import app.core.rate_limiter
app.core.rate_limiter.limiter.enabled = False

# Mock Redis globally to completely isolate from any running Redis server
class DictRedis:
    def __init__(self):
        self.store = {}
    def set(self, key: str, value, **kwargs) -> bool:
        if kwargs.get("nx") and key in self.store:
            return False
        self.store[key] = value
        return True
    def get(self, key: str):
        return self.store.get(key)
    def delete(self, *keys) -> int:
        count = 0
        for k in keys:
            if k in self.store:
                del self.store[k]
                count += 1
        return count
    def setex(self, key: str, seconds: int, value: str) -> bool:
        self.store[key] = value
        return True

import app.config
app.config.redis_client = DictRedis()

# 3. Setup SQLite In-Memory Database with StaticPool
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
import app.database

TEST_DATABASE_URL = "sqlite:///:memory:"
test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)
test_SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine
)

# Override the database engine and SessionLocal in app.database
app.database.engine = test_engine
app.database.SessionLocal = test_SessionLocal

# 4. Import FastAPI app and Pytest requirements
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database import Base, get_db
from app.models import User, Product, ProductVariant
from app.auth import hash_password, create_access_token
from app.config import settings

@pytest.fixture(name="db")
def db_fixture():
    # Recreate tables per test function for complete test database isolation
    Base.metadata.create_all(bind=test_engine)
    session = test_SessionLocal()
    yield session
    session.close()
    Base.metadata.drop_all(bind=test_engine)

@pytest.fixture(name="client")
def client_fixture():
    # Override the FastAPI db dependency to yield a fresh test session
    def override_get_db():
        db = test_SessionLocal()
        try:
            yield db
        finally:
            db.close()
            
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()

@pytest.fixture
def normal_user(db):
    user = User(
        email="user@example.com",
        password=hash_password("Password123!"),
        role="user",
        is_verified=True,
        is_active=True
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

@pytest.fixture
def admin_user(db):
    user = User(
        email="admin@example.com",
        password=hash_password("Password123!"),
        role="admin",
        is_verified=True,
        is_active=True
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

@pytest.fixture
def user_headers(normal_user):
    token = create_access_token({"sub": str(normal_user.id), "role": normal_user.role})
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture
def admin_headers(admin_user):
    token = create_access_token({"sub": str(admin_user.id), "role": admin_user.role})
    return {
        "Authorization": f"Bearer {token}",
        "x-admin-key": settings.ADMIN_SECRET_KEY
    }

@pytest.fixture
def sample_product(db):
    product = Product(
        name="Test Perfume",
        brand="Brand X",
        description="A beautiful fragrance",
        category="floral",
        price=100.0,
        stock=50,
        is_active=True
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return product

@pytest.fixture
def product_with_variants(db):
    product = Product(
        name="Premium Cologne",
        brand="Brand Y",
        description="Exclusive smell",
        category="wood",
        is_active=True
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    
    v1 = ProductVariant(product_id=product.id, size_ml=50, price=150.0, stock=20)
    v2 = ProductVariant(product_id=product.id, size_ml=100, price=250.0, stock=10)
    db.add(v1)
    db.add(v2)
    db.commit()
    db.refresh(product)
    return product
