import io
from app.models import Product, ProductVariant, ProductImage

def test_admin_create_product(client, admin_headers, db):
    product_data = {
        "name": "Admin Perfume",
        "brand": "Brand Admin",
        "description": "Very premium fragrance",
        "price": 120.0,
        "stock": 100,
        "category": "Premium",
        "image_url": "http://example.com/image.jpg"
    }
    response = client.post("/api/v1/admin/products/", json=product_data, headers=admin_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Admin Perfume"
    assert data["price"] == 120.0
    assert data["stock"] == 100

    # Verify regular user cannot create product
    response_user = client.post("/api/v1/admin/products/", json=product_data)
    assert response_user.status_code == 401


def test_admin_update_product(client, admin_headers, sample_product, db):
    # Update simple product (allowed to change price/stock)
    update_data = {
        "name": "Updated Name",
        "price": 130.0,
        "stock": 60
    }
    response = client.put(f"/api/v1/admin/products/{sample_product.id}", json=update_data, headers=admin_headers)
    assert response.status_code == 200
    assert response.json()["name"] == "Updated Name"
    assert response.json()["price"] == 130.0
    assert response.json()["stock"] == 60

    # Add a variant to product
    variant = ProductVariant(product_id=sample_product.id, size_ml=50, price=150.0, stock=20)
    db.add(variant)
    db.commit()

    # Attempt updating price/stock of product with variants -> should fail
    response_fail = client.put(f"/api/v1/admin/products/{sample_product.id}", json={"price": 140.0}, headers=admin_headers)
    assert response_fail.status_code == 400
    assert "Product has variants" in response_fail.json()["detail"]


def test_admin_delete_product_soft_and_hard(client, admin_headers, sample_product, db):
    # Soft delete
    response = client.delete(f"/api/v1/admin/products/{sample_product.id}", headers=admin_headers)
    assert response.status_code == 204

    # Verify is_active = False in DB
    db.refresh(sample_product)
    assert sample_product.is_active is False

    # Attempt hard delete active product (should fail)
    active_p = Product(name="Active P", brand="B", is_active=True)
    db.add(active_p)
    db.commit()
    response = client.delete(f"/api/v1/admin/products/{active_p.id}/permanent", headers=admin_headers)
    assert response.status_code == 400

    # Hard delete soft-deleted product (should succeed)
    response = client.delete(f"/api/v1/admin/products/{sample_product.id}/permanent", headers=admin_headers)
    assert response.status_code == 204
    deleted_p = db.query(Product).filter(Product.id == sample_product.id).first()
    assert deleted_p is None


def test_admin_upload_product_images(client, admin_headers, sample_product, db):
    PNG_1X1 = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
    # 1. Single image upload
    file_data = {"file": ("test.png", PNG_1X1, "image/png")}
    response = client.post(
        f"/api/v1/admin/products/v1/{sample_product.id}/upload-image",
        files=file_data,
        headers=admin_headers
    )
    assert response.status_code == 200
    assert "Image uploaded successfully" in response.json()["message"]
    assert "mock_image.jpg" in response.json()["image_url"]

    # 2. Upload multiple images (V2)
    files_data = [
        ("files", ("test1.png", PNG_1X1, "image/png")),
        ("files", ("test2.png", PNG_1X1, "image/png"))
    ]
    response = client.post(
        f"/api/v1/admin/products/v2/{sample_product.id}/upload-images",
        files=files_data,
        headers=admin_headers
    )
    assert response.status_code == 200
    assert response.json()["message"] == "Upload completed"
    assert len(response.json()["results"]) == 2

    # Verify images exist in DB
    images = db.query(ProductImage).filter(ProductImage.product_id == sample_product.id).all()
    assert len(images) == 2
    uuid_to_test = images[0].image_uuid

    # Get single image by UUID
    response = client.get(f"/api/v1/admin/products/image/{uuid_to_test}", headers=admin_headers)
    assert response.status_code == 200
    assert response.json()["image_uuid"] == uuid_to_test

    # Update single image
    update_file = {"file": ("update.png", PNG_1X1, "image/png")}
    response = client.put(
        f"/api/v1/admin/products/image/{uuid_to_test}",
        files=update_file,
        headers=admin_headers
    )
    assert response.status_code == 200
    assert response.json()["image_uuid"] == uuid_to_test

    # Delete single image
    response = client.delete(f"/api/v1/admin/products/image/{uuid_to_test}", headers=admin_headers)
    assert response.status_code == 200
    assert response.json()["message"] == "Image deleted successfully"


def test_admin_variant_management(client, admin_headers, sample_product, db):
    # Create variants
    variants_data = [
        {"size_ml": 50, "price": 120.0, "stock": 10},
        {"size_ml": 100, "price": 200.0, "stock": 5}
    ]
    response = client.post(
        f"/api/v1/admin/products/{sample_product.id}/variants",
        json=variants_data,
        headers=admin_headers
    )
    assert response.status_code == 200
    assert response.json() == {"message": "Variants created successfully"}

    # Verify variants exist and simple product price/stock are cleared
    db.refresh(sample_product)
    assert sample_product.price is None
    assert sample_product.stock is None
    
    variants = db.query(ProductVariant).filter(ProductVariant.product_id == sample_product.id).all()
    assert len(variants) == 2
    variant_id = variants[0].id

    # Update single variant
    response = client.put(
        f"/api/v1/admin/products/variants/{variant_id}",
        json={"price": 125.0, "stock": 12},
        headers=admin_headers
    )
    assert response.status_code == 200
    assert response.json()["price"] == 125.0
    assert response.json()["stock"] == 12

    # Delete single variant
    response = client.delete(f"/api/v1/admin/products/variants/{variant_id}", headers=admin_headers)
    assert response.status_code == 204
    assert db.query(ProductVariant).filter(ProductVariant.id == variant_id).first() is None

    # Delete all variants and convert back to simple product
    response = client.delete(
        f"/api/v1/admin/products/{sample_product.id}/variants?price=99.0&stock=40",
        headers=admin_headers
    )
    assert response.status_code == 200
    assert "converted to simple" in response.json()["message"]

    db.refresh(sample_product)
    assert sample_product.price == 99.0
    assert sample_product.stock == 40
    assert len(sample_product.variants) == 0
