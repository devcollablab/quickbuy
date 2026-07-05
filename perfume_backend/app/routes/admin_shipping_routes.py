from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.models import Order
from app.auth import get_current_user

router = APIRouter(
    prefix="/admin/shipping",
    tags=["Admin Shipping"]
)


def get_admin(user=Depends(get_current_user)):
    if user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Admin access only"
        )
    return user


# =========================
# PROCESSING → SHIPPED
# =========================
@router.post("/ship")
def ship_orders(
    order_ids: List[int],
    db: Session = Depends(get_db),
    admin=Depends(get_admin)
):
    if not order_ids:
        raise HTTPException(
            status_code=400,
            detail="No order IDs provided"
        )

    orders = (
        db.query(Order)
        .filter(
            Order.id.in_(order_ids),
            Order.order_status == "PROCESSING"
        )
        .all()
    )

    if not orders:
        raise HTTPException(
            status_code=400,
            detail="No PROCESSING orders found"
        )

    for order in orders:
        order.order_status = "SHIPPED"

    db.commit()

    return {
        "message": "Orders shipped successfully",
        "shipped_orders": order_ids
    }


# =========================
# SHIPPED → DELIVERED
# =========================
@router.post("/deliver")
def deliver_orders(
    order_ids: List[int],
    db: Session = Depends(get_db),
    admin=Depends(get_admin)
):
    if not order_ids:
        raise HTTPException(
            status_code=400,
            detail="No order IDs provided"
        )

    orders = (
        db.query(Order)
        .filter(
            Order.id.in_(order_ids),
            Order.order_status == "SHIPPED"
        )
        .all()
    )

    if not orders:
        raise HTTPException(
            status_code=400,
            detail="No SHIPPED orders found"
        )

    for order in orders:
        order.order_status = "DELIVERED"

    db.commit()

    return {
        "message": "Orders delivered successfully",
        "delivered_orders": order_ids
    }