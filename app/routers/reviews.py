from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_async_db
from app.models import Review, Product
from app.schemas import ReviewCreate, ReviewUpdate, ReviewResponse

router = APIRouter(prefix="/reviews", tags=["Reviews"])


@router.post("/", response_model=ReviewResponse, status_code=status.HTTP_201_CREATED)
def create_review(user_id: int, payload: ReviewCreate, db: Session = Depends(get_async_db)):
    # TODO: replace user_id query param with current_user.user_id when auth is added
    if not db.query(Product).filter(Product.product_id == payload.product_id).first():
        raise HTTPException(status_code=404, detail="Product not found")

    existing = (
        db.query(Review)
        .filter(Review.user_id == user_id, Review.product_id == payload.product_id)
        .first()
    )
    if existing:
        raise HTTPException(status_code=400, detail="User already reviewed this product")

    review = Review(user_id=user_id, **payload.model_dump())
    db.add(review)
    db.commit()
    db.refresh(review)
    return review


@router.get("/product/{product_id}", response_model=List[ReviewResponse])
def list_product_reviews(product_id: int, db: Session = Depends(get_async_db)):
    return db.query(Review).filter(Review.product_id == product_id).all()


@router.patch("/{review_id}", response_model=ReviewResponse)
def update_review(review_id: int, payload: ReviewUpdate, db: Session = Depends(get_async_db)):
    review = db.query(Review).filter(Review.review_id == review_id).first()
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(review, field, value)
    db.commit()
    db.refresh(review)
    return review


@router.delete("/{review_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_review(review_id: int, db: Session = Depends(get_async_db)):
    review = db.query(Review).filter(Review.review_id == review_id).first()
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
    db.delete(review)
    db.commit()
