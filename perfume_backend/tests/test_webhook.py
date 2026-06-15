import hmac
import hashlib
import json
from app.models import PaymentOrder, Order
from app.config import settings

def test_webhook_payment_captured_success(client, db):
    # Set webhook secret for test consistency
    settings.RAZORPAY_WEBHOOK_SECRET = "test_webhook_secret"

    # Setup PaymentOrder and Order in DB
    po = PaymentOrder(
        user_id=1,
        razorpay_order_id="rzp_order_web1",
        amount=250.0,
        status="CREATED"
    )
    db.add(po)
    
    order = Order(
        user_id=1,
        razorpay_order_id="rzp_order_web1",
        razorpay_payment_id="rzp_pay_web1",
        razorpay_signature="sig",
        total_amount=250.0,
        payment_status="PENDING",
        order_status="PENDING"
    )
    db.add(order)
    db.commit()

    # Create webhook payload
    payload = {
        "event": "payment.captured",
        "payload": {
            "payment": {
                "entity": {
                    "id": "rzp_pay_web1",
                    "order_id": "rzp_order_web1",
                    "amount": 25000  # 250 INR in paise
                }
            }
        }
    }
    body = json.dumps(payload).encode()
    
    # Generate HMAC signature
    signature = hmac.new(
        b"test_webhook_secret",
        body,
        hashlib.sha256
    ).hexdigest()

    # Call webhook endpoint
    response = client.post(
        "/webhooks/razorpay",
        content=body,
        headers={"X-Razorpay-Signature": signature}
    )
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

    # Verify database state updates
    db.refresh(po)
    assert po.status == "PAID"

    db.refresh(order)
    assert order.payment_status == "PAID"


def test_webhook_payment_captured_amount_mismatch(client, db):
    settings.RAZORPAY_WEBHOOK_SECRET = "test_webhook_secret"

    po = PaymentOrder(
        user_id=1,
        razorpay_order_id="rzp_order_web2",
        amount=250.0,
        status="CREATED"
    )
    db.add(po)
    db.commit()

    payload = {
        "event": "payment.captured",
        "payload": {
            "payment": {
                "entity": {
                    "id": "rzp_pay_web2",
                    "order_id": "rzp_order_web2",
                    "amount": 10000  # Amount mismatch (100 INR instead of 250)
                }
            }
        }
    }
    body = json.dumps(payload).encode()
    signature = hmac.new(b"test_webhook_secret", body, hashlib.sha256).hexdigest()

    response = client.post(
        "/webhooks/razorpay",
        content=body,
        headers={"X-Razorpay-Signature": signature}
    )
    assert response.status_code == 400
    assert "Amount mismatch" in response.json()["detail"]


def test_webhook_payment_failed(client, db):
    settings.RAZORPAY_WEBHOOK_SECRET = "test_webhook_secret"

    po = PaymentOrder(
        user_id=1,
        razorpay_order_id="rzp_order_web3",
        amount=100.0,
        status="CREATED"
    )
    db.add(po)
    db.commit()

    payload = {
        "event": "payment.failed",
        "payload": {
            "payment": {
                "entity": {
                    "id": "rzp_pay_web3",
                    "order_id": "rzp_order_web3"
                }
            }
        }
    }
    body = json.dumps(payload).encode()
    signature = hmac.new(b"test_webhook_secret", body, hashlib.sha256).hexdigest()

    response = client.post(
        "/webhooks/razorpay",
        content=body,
        headers={"X-Razorpay-Signature": signature}
    )
    assert response.status_code == 200

    db.refresh(po)
    assert po.status == "FAILED"


def test_webhook_invalid_signature(client):
    settings.RAZORPAY_WEBHOOK_SECRET = "test_webhook_secret"
    
    body = b'{"event":"test"}'
    response = client.post(
        "/webhooks/razorpay",
        content=body,
        headers={"X-Razorpay-Signature": "invalid_sig_here"}
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid signature"
