import logging

from app.config import settings
from app.models import Order
from app.core.email_oauth2 import send_order_confirmation_email

logger = logging.getLogger(__name__)


def send_order_confirmation(order: Order):
    """
    Sends an order confirmation email.

    This feature is optional and controlled by the
    ENABLE_ORDER_CONFIRMATION_EMAIL environment variable.

    Any failure while sending email is logged but NEVER
    affects order creation.
    """

    # Feature disabled
    if not settings.ENABLE_ORDER_CONFIRMATION_EMAIL:
        return

    try:
        user = order.user

        if not user:
            logger.warning(
                f"Order {order.id}: user not found. Skipping confirmation email."
            )
            return

        order_items = []

        for item in order.items:

            product_name = (
                item.product.name
                if item.product
                else "Product"
            )

            size = (
                f"{item.variant.size_ml}ml"
                if item.variant and item.variant.size_ml
                else "Standard"
            )

            order_items.append(
                {
                    "name": product_name,
                    "size": size,
                    "quantity": item.quantity,
                    "price": item.price_at_purchase,
                    "subtotal": item.price_at_purchase * item.quantity,
                }
            )

        send_order_confirmation_email(
            to_email=user.email,
            customer_name=getattr(user, "full_name", None),
            order_id=order.id,
            items=order_items,
            total_amount=order.total_amount,
        )

        logger.info(
            f"Order confirmation email sent successfully for order {order.id}"
        )

    except Exception:
        logger.exception(
            f"Failed to send order confirmation email for order {order.id}"
        )