from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Category, Product, ProductVariant, ProductImage
from app.schemas import (
    CategoryCreate,
    CategoryResponse,
    ProductCreate,
    ProductUpdate,
    ProductResponse,
    ProductVariantCreate,
    ProductVariantUpdate,
    ProductVariantResponse,
    ProductImageCreate,
    ProductImageResponse,
)

router = APIRouter(tags=["Catalog (Categories, Products, Variants, Images)"])


# ===================== CATEGORIES =====================
@router.post("/categories", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
def create_category(payload: CategoryCreate, db: Session = Depends(get_db)):
    # TODO: require_admin
    if db.query(Category).filter(Category.name == payload.name).first():
        raise HTTPException(status_code=400, detail="Category already exists")

    if payload.parent_category_id is not None:
        parent = db.query(Category).filter(Category.category_id == payload.parent_category_id).first()
        if not parent:
            raise HTTPException(status_code=404, detail="Parent category not found")

    category = Category(**payload.model_dump())
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


@router.get("/categories", response_model=List[CategoryResponse])
def list_categories(db: Session = Depends(get_db)):
    return db.query(Category).all()


@router.get("/categories/{category_id}", response_model=CategoryResponse)
def get_category(category_id: int, db: Session = Depends(get_db)):
    category = db.query(Category).filter(Category.category_id == category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    return category


# ===================== PRODUCTS =====================
@router.post("/products", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
def create_product(payload: ProductCreate, db: Session = Depends(get_db)):
    # TODO: require_admin
    if not db.query(Category).filter(Category.category_id == payload.category_id).first():
        raise HTTPException(status_code=404, detail="Category not found")

    product = Product(**payload.model_dump())
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


@router.get("/products", response_model=List[ProductResponse])
def list_products(
    category_id: Optional[int] = None,
    search: Optional[str] = None,
    is_active: Optional[bool] = True,
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
):
    query = db.query(Product)
    if category_id is not None:
        query = query.filter(Product.category_id == category_id)
    if is_active is not None:
        query = query.filter(Product.is_active == is_active)
    if search:
        query = query.filter(Product.name.ilike(f"%{search}%"))
    return query.offset(skip).limit(limit).all()


@router.get("/products/{product_id}", response_model=ProductResponse)
def get_product(product_id: int, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.product_id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@router.patch("/products/{product_id}", response_model=ProductResponse)
def update_product(product_id: int, payload: ProductUpdate, db: Session = Depends(get_db)):
    # TODO: require_admin
    product = db.query(Product).filter(Product.product_id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    data = payload.model_dump(exclude_unset=True)
    if "category_id" in data and data["category_id"] is not None:
        if not db.query(Category).filter(Category.category_id == data["category_id"]).first():
            raise HTTPException(status_code=404, detail="Category not found")

    for field, value in data.items():
        setattr(product, field, value)
    db.commit()
    db.refresh(product)
    return product


# ===================== PRODUCT VARIANTS =====================
@router.post(
    "/products/{product_id}/variants",
    response_model=ProductVariantResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_variant(product_id: int, payload: ProductVariantCreate, db: Session = Depends(get_db)):
    # TODO: require_admin
    if not db.query(Product).filter(Product.product_id == product_id).first():
        raise HTTPException(status_code=404, detail="Product not found")
    if db.query(ProductVariant).filter(ProductVariant.sku == payload.sku).first():
        raise HTTPException(status_code=400, detail="SKU already exists")

    variant = ProductVariant(product_id=product_id, **payload.model_dump())
    db.add(variant)
    db.commit()
    db.refresh(variant)
    return variant


@router.get("/products/{product_id}/variants", response_model=List[ProductVariantResponse])
def list_variants(product_id: int, db: Session = Depends(get_db)):
    if not db.query(Product).filter(Product.product_id == product_id).first():
        raise HTTPException(status_code=404, detail="Product not found")
    return db.query(ProductVariant).filter(ProductVariant.product_id == product_id).all()


@router.patch("/variants/{variant_id}", response_model=ProductVariantResponse)
def update_variant(variant_id: int, payload: ProductVariantUpdate, db: Session = Depends(get_db)):
    # TODO: require_admin
    variant = db.query(ProductVariant).filter(ProductVariant.variant_id == variant_id).first()
    if not variant:
        raise HTTPException(status_code=404, detail="Variant not found")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(variant, field, value)
    db.commit()
    db.refresh(variant)
    return variant


# ===================== PRODUCT IMAGES =====================
@router.post(
    "/products/{product_id}/images",
    response_model=ProductImageResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_product_image(product_id: int, payload: ProductImageCreate, db: Session = Depends(get_db)):
    # TODO: require_admin
    if not db.query(Product).filter(Product.product_id == product_id).first():
        raise HTTPException(status_code=404, detail="Product not found")

    if payload.variant_id is not None:
        variant = (
            db.query(ProductVariant)
            .filter(ProductVariant.variant_id == payload.variant_id, ProductVariant.product_id == product_id)
            .first()
        )
        if not variant:
            raise HTTPException(status_code=404, detail="Variant not found for this product")

    image = ProductImage(product_id=product_id, **payload.model_dump())
    db.add(image)
    db.commit()
    db.refresh(image)
    return image


@router.get("/products/{product_id}/images", response_model=List[ProductImageResponse])
def list_product_images(product_id: int, db: Session = Depends(get_db)):
    if not db.query(Product).filter(Product.product_id == product_id).first():
        raise HTTPException(status_code=404, detail="Product not found")
    return (
        db.query(ProductImage)
        .filter(ProductImage.product_id == product_id)
        .order_by(ProductImage.sort_order.asc(), ProductImage.image_id.asc())
        .all()
    )
