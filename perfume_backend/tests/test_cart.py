from app.models import CartItem, Product, ProductVariant

def test_add_to_cart_simple_product(client, user_headers, sample_product, db):
    # Success addition
    response = client.post("/cart/add", json={
        "product_id": sample_product.id,
        "quantity": 2
    }, headers=user_headers)
    assert response.status_code == 200
    assert response.json()["message"] == "Item added to cart"

    # Verify item exists in DB
    item = db.query(CartItem).first()
    assert item is not None
    assert item.quantity == 2
    assert item.product_id == sample_product.id
    assert item.variant_id is None

    # Adding again adds to quantity
    response = client.post("/cart/add", json={
        "product_id": sample_product.id,
        "quantity": 3
    }, headers=user_headers)
    assert response.status_code == 200
    db.refresh(item)
    assert item.quantity == 5

    # Exceeding stock should fail (stock = 50, current = 5, request = 46 -> 51 > 50)
    response_fail = client.post("/cart/add", json={
        "product_id": sample_product.id,
        "quantity": 46
    }, headers=user_headers)
    assert response_fail.status_code == 400
    assert "items available" in response_fail.json()["detail"]


def test_add_to_cart_variant_product(client, user_headers, product_with_variants, db):
    variants = product_with_variants.variants
    v = variants[0] # stock = 20
    
    # Missing variant_id when product has variants -> should fail
    response_missing = client.post("/cart/add", json={
        "product_id": product_with_variants.id,
        "quantity": 1
    }, headers=user_headers)
    assert response_missing.status_code == 400
    assert "variant_id is required" in response_missing.json()["detail"]

    # Success addition with variant
    response = client.post("/cart/add", json={
        "product_id": product_with_variants.id,
        "variant_id": v.id,
        "quantity": 5
    }, headers=user_headers)
    assert response.status_code == 200
    
    # Verify in DB
    item = db.query(CartItem).filter(CartItem.variant_id == v.id).first()
    assert item is not None
    assert item.quantity == 5


def test_view_and_update_cart(client, user_headers, sample_product, db):
    # Add item
    client.post("/cart/add", json={"product_id": sample_product.id, "quantity": 3}, headers=user_headers)

    # View cart
    response = client.get("/cart/", headers=user_headers)
    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) == 1
    assert data["items"][0]["name"] == "Test Perfume"
    assert data["items"][0]["price"] == 100.0
    assert data["items"][0]["quantity"] == 3
    assert data["items"][0]["subtotal"] == 300.0
    assert data["total"] == 300.0

    # Update cart quantity to 5
    response = client.put("/cart/update", json={
        "product_id": sample_product.id,
        "quantity": 5
    }, headers=user_headers)
    assert response.status_code == 200
    assert response.json()["message"] == "Cart updated"

    # Verify updated quantity
    item = db.query(CartItem).first()
    assert item.quantity == 5

    # Update to 0 -> should delete the item
    response = client.put("/cart/update", json={
        "product_id": sample_product.id,
        "quantity": 0
    }, headers=user_headers)
    assert response.status_code == 200
    assert db.query(CartItem).first() is None


def test_remove_item_from_cart(client, user_headers, sample_product, db):
    # Add item
    client.post("/cart/add", json={"product_id": sample_product.id, "quantity": 1}, headers=user_headers)
    assert db.query(CartItem).count() == 1

    # Remove item
    response = client.delete(f"/cart/remove?product_id={sample_product.id}", headers=user_headers)
    assert response.status_code == 200
    assert response.json()["message"] == "Item removed"
    assert db.query(CartItem).count() == 0

    # Remove non-existent item -> 404
    response = client.delete(f"/cart/remove?product_id={sample_product.id}", headers=user_headers)
    assert response.status_code == 404
