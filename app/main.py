from fastapi import FastAPI
from app.database import Base, engine
from app import models  # noqa: F401
from app.routers import (
    users,
    products,
    cart_wishlist,
    coupons,
    orders,
    payments_shipping,
    returns_refunds,
    reviews,
)

Base.metadata.create_all(bind=engine)

app = FastAPI(title="E-Commerce API", version="0.1.0")


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok"}


app.include_router(users.router)
app.include_router(products.router)
app.include_router(cart_wishlist.router)
app.include_router(coupons.router)
app.include_router(orders.router)
app.include_router(payments_shipping.router)
app.include_router(returns_refunds.router)
app.include_router(reviews.router)
