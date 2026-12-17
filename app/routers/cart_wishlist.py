from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Cart, CartItem, ProductVariant, Wishlist, Product
from app.schemas import (
    CartResponse,
    CartItemCreate,
    CartItemResponse,
    WishlistCreate,
    WishlistResponse,
)

router = APIRouter(tags=["Cart & Wishlist"])


def _get_or_create_cart(db: Session, user_id: int) -> Cart:
    cart = db.query(Cart).filter(Cart.user_id == user_id).first()
    if not cart:
        cart = Cart(user_id=user_id)
        db.add(cart)
        db.commit()
        db.refresh(cart)
    return cart


@router.get("/users/{user_id}/cart", response_model=CartResponse)
def get_cart(user_id: int, db: Session = Depends(get_db)):
    # TODO: replace user_id path param with current_user.user_id after adding auth
    return _get_or_create_cart(db, user_id)


@router.post("/users/{user_id}/cart/items", response_model=CartItemResponse, status_code=status.HTTP_201_CREATED)
def upsert_cart_item(user_id: int, payload: CartItemCreate, db: Session = Depends(get_db)):
    variant = db.query(ProductVariant).filter(ProductVariant.variant_id == payload.variant_id).first()
    if not variant or not variant.is_active:
        raise HTTPException(status_code=404, detail="Active product variant not found")
    if variant.stock < payload.quantity:
        raise HTTPException(status_code=400, detail="Insufficient variant stock")

    cart = _get_or_create_cart(db, user_id)
    item = (
        db.query(CartItem)
        .filter(CartItem.cart_id == cart.cart_id, CartItem.variant_id == payload.variant_id)
        .first()
    )
    if item:
        item.quantity = payload.quantity
    else:
        item = CartItem(cart_id=cart.cart_id, variant_id=payload.variant_id, quantity=payload.quantity)
        db.add(item)

    db.commit()
    db.refresh(item)
    return item


@router.delete("/users/{user_id}/cart/items/{variant_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_cart_item(user_id: int, variant_id: int, db: Session = Depends(get_db)):
    cart = _get_or_create_cart(db, user_id)
    item = (
        db.query(CartItem)
        .filter(CartItem.cart_id == cart.cart_id, CartItem.variant_id == variant_id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=404, detail="Item not in cart")
    db.delete(item)
    db.commit()


@router.get("/users/{user_id}/wishlist", response_model=List[WishlistResponse])
def get_wishlist(user_id: int, db: Session = Depends(get_db)):
    return db.query(Wishlist).filter(Wishlist.user_id == user_id).all()


@router.post("/users/{user_id}/wishlist", response_model=WishlistResponse, status_code=status.HTTP_201_CREATED)
def add_to_wishlist(user_id: int, payload: WishlistCreate, db: Session = Depends(get_db)):
    if not db.query(Product).filter(Product.product_id == payload.product_id).first():
        raise HTTPException(status_code=404, detail="Product not found")
    existing = (
        db.query(Wishlist)
        .filter(Wishlist.user_id == user_id, Wishlist.product_id == payload.product_id)
        .first()
    )
    if existing:
        return existing

    entry = Wishlist(user_id=user_id, product_id=payload.product_id)
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


@router.delete("/users/{user_id}/wishlist/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_from_wishlist(user_id: int, product_id: int, db: Session = Depends(get_db)):
    entry = (
        db.query(Wishlist)
        .filter(Wishlist.user_id == user_id, Wishlist.product_id == product_id)
        .first()
    )
    if not entry:
        raise HTTPException(status_code=404, detail="Wishlist item not found")
    db.delete(entry)
    db.commit()
