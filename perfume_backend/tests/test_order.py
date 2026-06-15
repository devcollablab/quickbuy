from app.models import CartItem, Order, OrderItem, PaymentOrder, Product, ProductVariant

def test_order_creation_success(client, user_headers, sample_product, db):
    # 1. Setup cart for user
    cart_item = CartItem(user_id=1, product_id=sample_product.id, quantity=2)
    db.add(cart_item)
    
    # 2. Setup PaymentOrder in DB matching cart amount (2 * 100 = 200)
    payment_order = PaymentOrder(
        user_id=1,
        razorpay_order_id="rzp_order_abc123",
        amount=200.0,
        status="CREATED"
    )
    db.add(payment_order)
    db.commit()

    # 3. Verify Payment and Create Order
    headers = {
        **user_headers,
        "idempotency-key": "idemp-key-1"
    }
    verify_payload = {
        "razorpay_order_id": "rzp_order_abc123",
        "razorpay_payment_id": "rzp_pay_xyz",
        "razorpay_signature": "signature_valid"
    }
    response = client.post("/orders/verify-payment", json=verify_payload, headers=headers)
    assert response.status_code == 200
    assert response.json()["message"] == "Order placed successfully"
    order_id = response.json()["order_id"]

    # Verify order items, stock reduction, cart clearance
    db.refresh(sample_product)
    assert sample_product.stock == 48 # 50 - 2

    # Check cart is cleared
    assert db.query(CartItem).filter(CartItem.user_id == 1).count() == 0

    # Check order items
    order = db.query(Order).filter(Order.id == order_id).first()
    assert order.total_amount == 200.0
    assert len(order.items) == 1
    assert order.items[0].product_id == sample_product.id
    assert order.items[0].quantity == 2

    # Check PaymentOrder is updated
    db.refresh(payment_order)
    assert payment_order.status == "PAID"

    # Test idempotency (should return existing order)
    from app.config import redis_client
    redis_client.set("payment_lock:idemp-key-1", "1")
    
    response_again = client.post("/orders/verify-payment", json=verify_payload, headers=headers)
    assert response_again.status_code == 200
    assert response_again.json()["message"] == "Order already processed"


def test_order_insufficient_stock(client, user_headers, sample_product, db):
    # Setup cart with quantity exceeding stock (stock=50, quantity=51)
    cart_item = CartItem(user_id=1, product_id=sample_product.id, quantity=51)
    db.add(cart_item)
    
    payment_order = PaymentOrder(
        user_id=1,
        razorpay_order_id="rzp_order_exceed",
        amount=5100.0,
        status="CREATED"
    )
    db.add(payment_order)
    db.commit()

    headers = {
        **user_headers,
        "idempotency-key": "idemp-key-2"
    }
    verify_payload = {
        "razorpay_order_id": "rzp_order_exceed",
        "razorpay_payment_id": "rzp_pay_xyz",
        "razorpay_signature": "signature_valid"
    }
    response = client.post("/orders/verify-payment", json=verify_payload, headers=headers)
    assert response.status_code == 400
    assert "Insufficient stock" in response.json()["detail"]


def test_get_my_orders(client, user_headers, normal_user, sample_product, db):
    # Setup sample order
    order = Order(
        user_id=normal_user.id,
        razorpay_order_id="rzp_order_list",
        razorpay_payment_id="pay_xyz",
        razorpay_signature="sig",
        total_amount=100.0,
        payment_status="PAID",
        order_status="PENDING"
    )
    db.add(order)
    db.flush()

    item = OrderItem(
        order_id=order.id,
        product_id=sample_product.id,
        quantity=1,
        price_at_purchase=100.0
    )
    db.add(item)
    db.commit()

    response = client.get("/orders/my-orders", headers=user_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["total_orders"] == 1
    assert data["orders"][0]["order_id"] == order.id
    assert data["orders"][0]["total_amount"] == 100.0


def test_admin_order_batch_processing(client, admin_headers, normal_user, sample_product, db):
    # Create a pending order
    order1 = Order(
        user_id=normal_user.id,
        razorpay_order_id="rzp_batch_1",
        razorpay_payment_id="pay_b1",
        razorpay_signature="sig",
        total_amount=100.0,
        payment_status="PAID",
        order_status="PENDING"
    )
    db.add(order1)
    db.flush()

    item1 = OrderItem(order_id=order1.id, product_id=sample_product.id, quantity=1, price_at_purchase=100.0)
    db.add(item1)
    db.commit()

    # List pending orders
    response = client.get("/api/v1/admin/orders?status=PENDING", headers=admin_headers)
    assert response.status_code == 200
    assert len(response.json()) == 1

    # Batch process PENDING orders
    response_process = client.post(
        "/api/v1/admin/orders/batch-process",
        json=[order1.id],
        headers=admin_headers
    )
    assert response_process.status_code == 200
    # Response media type should be pdf
    assert response_process.headers["content-type"] == "application/pdf"

    # Status should be updated to PROCESSING
    db.refresh(order1)
    assert order1.order_status == "PROCESSING"

    # Batch complete orders
    response_complete = client.post(
        "/api/v1/admin/orders/complete",
        json=[order1.id],
        headers=admin_headers
    )
    assert response_complete.status_code == 200
    assert response_complete.json()["completed_orders"] == [order1.id]

    db.refresh(order1)
    assert order1.order_status == "COMPLETED"
