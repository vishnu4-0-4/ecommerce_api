from decimal import Decimal
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_async_db
from app.dependencies import get_current_user, require_admin
from app.models import Order, OrderItem, OrderStatus, OrderStatusHistory, Product, ProductVariant, UserRole,User
from app.schemas import OrderCreate, OrderResponse, OrderStatusUpdate

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.post("/", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
async def create_order(
    payload: OrderCreate,
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(get_current_user),
):
    if not payload.items:
        raise HTTPException(status_code=400, detail="Order must contain at least one item")

    subtotal = Decimal("0.00")
    order_items_to_create = []

    for item_in in payload.items:
        var_res = await db.execute(
            select(ProductVariant).where(
                ProductVariant.variant_id == item_in.variant_id,
                ProductVariant.is_active.is_(True),
            )
        )
        variant = var_res.scalar_one_or_none()
        if not variant:
            raise HTTPException(status_code=404, detail=f"Variant {item_in.variant_id} not found")
        if variant.stock < item_in.quantity:
            raise HTTPException(status_code=400, detail=f"Insufficient stock for SKU {variant.sku}")

        prod_res = await db.execute(select(Product).where(Product.product_id == variant.product_id))
        product = prod_res.scalar_one_or_none()

        subtotal += variant.price * item_in.quantity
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

    discount_amount = Decimal("0.00")
    shipping_fee = Decimal("0.00")
    tax = Decimal("0.00")
    total_amount = subtotal - discount_amount + shipping_fee + tax

    order = Order(
        user_id=current_user.user_id,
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
        status_history=[OrderStatusHistory(status=OrderStatus.placed, note="Order placed")],
    )
    db.add(order)
    await db.commit()
    await db.refresh(order)
    return order


@router.get("/", response_model=List[OrderResponse])
async def list_my_orders(
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(get_current_user),
):
    stmt = select(Order).order_by(Order.created_at.desc())
    if current_user.role != UserRole.admin:
        stmt = stmt.where(Order.user_id == current_user.user_id)
    result = await db.execute(stmt)
    return list(result.scalars().all())


@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: int,
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Order).where(Order.order_id == order_id))
    order = result.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if current_user.role != UserRole.admin and order.user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Not authorized to view this order")
    return order


@router.patch("/{order_id}/status", response_model=OrderResponse)
async def update_order_status(
    order_id: int,
    payload: OrderStatusUpdate,
    db: AsyncSession = Depends(get_async_db),
    _: User = Depends(require_admin),
):
    result = await db.execute(select(Order).where(Order.order_id == order_id))
    order = result.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    order.order_status = payload.order_status
    db.add(OrderStatusHistory(order_id=order.order_id, status=payload.order_status, note=payload.note))
    await db.commit()
    await db.refresh(order)
    return order
