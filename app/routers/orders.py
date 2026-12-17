from decimal import Decimal
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Order, OrderItem, OrderStatusHistory, ProductVariant, Product, OrderStatus
from app.schemas import OrderCreate, OrderStatusUpdate, OrderResponse

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.post("/", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def create_order(user_id: int, payload: OrderCreate, db: Session = Depends(get_db)):
    # TODO: pass user_id via query param for now; switch to current_user.user_id with auth
    if not payload.items:
        raise HTTPException(status_code=400, detail="Order must contain at least one item")

    subtotal = Decimal("0.00")
    order_items_to_create = []

    for item_in in payload.items:
        variant = (
            db.query(ProductVariant)
            .filter(ProductVariant.variant_id == item_in.variant_id, ProductVariant.is_active.is_(True))
            .first()
        )
        if not variant:
            raise HTTPException(status_code=404, detail=f"Variant {item_in.variant_id} not found")
        if variant.stock < item_in.quantity:
            raise HTTPException(status_code=400, detail=f"Insufficient stock for SKU {variant.sku}")

        product = db.query(Product).filter(Product.product_id == variant.product_id).first()
        line_total = variant.price * item_in.quantity
        subtotal += line_total
        variant.stock -= item_in.quantity

        order_items_to_create.append(
            OrderItem(
                variant_id=variant.variant_id,
                product_name=product.name if product else f"Product #{variant.product_id}",
                size=variant.size,
                color=variant.color,
                quantity=item_in.quantity,
                unit_price=variant.price,
            )
        )

    # TODO: validate coupon_code, usage limits, and calculate tax/shipping rules
    discount_amount = Decimal("0.00")
    shipping_fee = Decimal("0.00")
    tax = Decimal("0.00")
    total_amount = subtotal - discount_amount + shipping_fee + tax

    order = Order(
        user_id=user_id,
        subtotal=subtotal,
        discount_amount=discount_amount,
        shipping_fee=shipping_fee,
        tax=tax,
        total_amount=total_amount,
        order_status=OrderStatus.placed,
        ship_full_name=payload.ship_full_name,
        ship_phone=payload.ship_phone,
        ship_address_line=payload.ship_address_line,
        ship_city=payload.ship_city,
        ship_state=payload.ship_state,
        ship_postal_code=payload.ship_postal_code,
        ship_country=payload.ship_country,
        items=order_items_to_create,
        status_history=[
            OrderStatusHistory(status=OrderStatus.placed, note="Order placed")
        ],
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    return order


@router.get("/", response_model=List[OrderResponse])
def list_orders(user_id: Optional[int] = None, db: Session = Depends(get_db)):
    query = db.query(Order)
    if user_id is not None:
        query = query.filter(Order.user_id == user_id)
    return query.order_by(Order.created_at.desc()).all()


@router.get("/{order_id}", response_model=OrderResponse)
def get_order(order_id: int, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.order_id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


@router.patch("/{order_id}/status", response_model=OrderResponse)
def update_order_status(order_id: int, payload: OrderStatusUpdate, db: Session = Depends(get_db)):
    # TODO: require_admin
    order = db.query(Order).filter(Order.order_id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    order.order_status = payload.order_status
    history = OrderStatusHistory(
        order_id=order.order_id,
        status=payload.order_status,
        note=payload.note,
    )
    db.add(history)
    db.commit()
    db.refresh(order)
    return order
