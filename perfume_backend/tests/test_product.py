from app.models import Product, ProductVariant, ProductImage

def test_get_all_products_simple_and_variants(client, db, sample_product, product_with_variants):
    # Setup standard and variant products in DB
    # 1. Fetch V1 products
    response = client.get("/products/")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2

    # Verify simple product details
    simple_p = next(p for p in data if p["id"] == sample_product.id)
    assert simple_p["name"] == "Test Perfume"
    assert simple_p["has_variants"] is False
    assert simple_p["price"] == 100.0
    assert simple_p["stock"] == 50

    # Verify product with variants details
    variant_p = next(p for p in data if p["id"] == product_with_variants.id)
    assert variant_p["name"] == "Premium Cologne"
    assert variant_p["has_variants"] is True
    # The price returned should be the minimum variant price (150.0 vs 250.0)
    assert variant_p["price"] == 150.0
    assert len(variant_p["variants"]) == 2


def test_get_all_products_filtering_and_sorting(client, db):
    # Create distinct products
    p1 = Product(name="Floral Rose", brand="A", category="Women", price=120.0, stock=10, is_active=True)
    p2 = Product(name="Woody Oud", brand="B", category="Men", price=150.0, stock=5, is_active=True)
    db.add(p1)
    db.add(p2)
    db.commit()

    # Filter by category
    response = client.get("/products/?category_name=Women")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["name"] == "Floral Rose"

    # Sorting
    response = client.get("/products/?sort_by=name&sort_order=desc")
    assert response.status_code == 200
    data = response.json()
    assert data[0]["name"] == "Woody Oud"
    assert data[1]["name"] == "Floral Rose"

    # Invalid sorting params
    response = client.get("/products/?sort_by=invalid")
    assert response.status_code == 400


def test_get_all_products_v2(client, db, sample_product, product_with_variants):
    # Add an image to sample product
    img = ProductImage(product_id=sample_product.id, image_url="http://simple.jpg", position=1)
    db.add(img)
    db.commit()

    response = client.get("/products/v2?category_name=Men")
    # Category name 'Men' is valid
    assert response.status_code == 200
    
    # Try invalid category for v2 (strict validation)
    response_invalid = client.get("/products/v2?category_name=InvalidCategory")
    assert response_invalid.status_code == 400
    assert response_invalid.json()["detail"] == "Invalid category"


def test_get_product_by_id_v1(client, sample_product, product_with_variants):
    # Simple product
    response = client.get(f"/products/{sample_product.id}")
    assert response.status_code == 200
    assert response.json()["has_variants"] is False

    # Variant product
    response = client.get(f"/products/{product_with_variants.id}")
    assert response.status_code == 200
    assert response.json()["has_variants"] is True
    assert response.json()["price"] == 150.0

    # Non-existent
    response = client.get("/products/9999")
    assert response.status_code == 404


def test_get_product_by_id_v2(client, db, product_with_variants):
    # Add images
    img1 = ProductImage(product_id=product_with_variants.id, image_url="http://img2.jpg", position=2)
    img2 = ProductImage(product_id=product_with_variants.id, image_url="http://img1.jpg", position=1)
    db.add(img1)
    db.add(img2)
    db.commit()

    response = client.get(f"/products/v2/{product_with_variants.id}")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Premium Cologne"
    
    # Order of images should be sorted by position (img2 position=1, then img1 position=2)
    assert len(data["images"]) == 2
    assert data["images"][0]["url"] == "http://img1.jpg"
    assert data["images"][1]["url"] == "http://img2.jpg"
    assert len(data["variants"]) == 2
