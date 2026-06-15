from app.models import CartItem, Product, PaymentOrder

def test_create_razorpay_order_success(client, user_headers, sample_product, db):
    # 1. Setup cart for user
    cart_item = CartItem(user_id=1, product_id=sample_product.id, quantity=3)
    db.add(cart_item)
    db.commit()

    # 2. Call endpoint
    response = client.post("/payment/create-order", json={"amount": 300.0}, headers=user_headers)
    assert response.status_code == 200
    data = response.json()
    assert "razorpay_order_id" in data
    assert data["amount"] == 30000 # 3 * 100.0 in paise
    assert data["currency"] == "INR"

    # Verify PaymentOrder record was created in DB
    po = db.query(PaymentOrder).filter(PaymentOrder.user_id == 1).first()
    assert po is not None
    assert po.razorpay_order_id == data["razorpay_order_id"]
    assert po.amount == 300.0
    assert po.status == "CREATED"


def test_create_razorpay_order_empty_cart(client, user_headers):
    # Call endpoint without items in cart
    response = client.post("/payment/create-order", json={"amount": 100.0}, headers=user_headers)
    assert response.status_code == 400
    assert response.json()["detail"] == "Cart is empty"
