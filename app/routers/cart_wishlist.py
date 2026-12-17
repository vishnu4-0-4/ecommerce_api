from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_async_db
from app.dependencies import get_current_user
from app.models import Cart, CartItem, Product, ProductVariant, User, Wishlist
from app.schemas import (
    CartItemCreate,
    CartItemResponse,
    CartResponse,
    WishlistCreate,
    WishlistResponse,
)

router = APIRouter(tags=["Cart & Wishlist"])


async def _get_or_create_cart(db: AsyncSession, user_id: int) -> Cart:
    result = await db.execute(
        select(Cart)
        .options(selectinload(Cart.items))
        .where(Cart.user_id == user_id)
    )
    cart = result.scalar_one_or_none()
    if not cart:
        cart = Cart(user_id=user_id)
        db.add(cart)
        await db.commit()
        await db.refresh(cart, attribute_names=["items"])
    return cart


@router.get("/cart", response_model=CartResponse)
async def get_my_cart(
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(get_current_user),
):
    return await _get_or_create_cart(db, current_user.user_id)


@router.post("/cart/items", response_model=CartItemResponse, status_code=status.HTTP_201_CREATED)
async def upsert_cart_item(
    payload: CartItemCreate,
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(get_current_user),
):
    var_res = await db.execute(
        select(ProductVariant).where(ProductVariant.variant_id == payload.variant_id)
    )
    variant = var_res.scalar_one_or_none()
    if not variant or not variant.is_active:
        raise HTTPException(status_code=404, detail="Active product variant not found")
    if variant.stock < payload.quantity:
        raise HTTPException(status_code=400, detail="Insufficient variant stock")

    cart = await _get_or_create_cart(db, current_user.user_id)
    item_res = await db.execute(
        select(CartItem).where(
            CartItem.cart_id == cart.cart_id,
            CartItem.variant_id == payload.variant_id,
        )
    )
    item = item_res.scalar_one_or_none()
    if item:
        item.quantity = payload.quantity
    else:
        item = CartItem(
            cart_id=cart.cart_id,
            variant_id=payload.variant_id,
            quantity=payload.quantity,
        )
        db.add(item)

    await db.commit()
    await db.refresh(item)
    return item


@router.delete("/cart/items/{variant_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_cart_item(
    variant_id: int,
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(get_current_user),
):
    cart = await _get_or_create_cart(db, current_user.user_id)
    item_res = await db.execute(
        select(CartItem).where(
            CartItem.cart_id == cart.cart_id,
            CartItem.variant_id == variant_id,
        )
    )
    item = item_res.scalar_one_or_none()
    if not item:
        raise HTTPException(status_code=404, detail="Item not in cart")
    await db.delete(item)
    await db.commit()


@router.get("/wishlist", response_model=List[WishlistResponse])
async def get_my_wishlist(
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Wishlist).where(Wishlist.user_id == current_user.user_id)
    )
    return list(result.scalars().all())


@router.post("/wishlist", response_model=WishlistResponse, status_code=status.HTTP_201_CREATED)
async def add_to_wishlist(
    payload: WishlistCreate,
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(get_current_user),
):
    prod = await db.execute(select(Product).where(Product.product_id == payload.product_id))
    if not prod.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Product not found")

    existing_res = await db.execute(
        select(Wishlist).where(
            Wishlist.user_id == current_user.user_id,
            Wishlist.product_id == payload.product_id,
        )
    )
    existing = existing_res.scalar_one_or_none()
    if existing:
        return existing

    entry = Wishlist(user_id=current_user.user_id, product_id=payload.product_id)
    db.add(entry)
    await db.commit()
    await db.refresh(entry)
    return entry


@router.delete("/wishlist/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_from_wishlist(
    product_id: int,
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Wishlist).where(
            Wishlist.user_id == current_user.user_id,
            Wishlist.product_id == product_id,
        )
    )
    wishlist_item = result.scalar_one_or_none()
    if not wishlist_item:
        raise HTTPException(status_code=404, detail="Wishlist item not found")
    await db.delete(wishlist_item)
    await db.commit()
