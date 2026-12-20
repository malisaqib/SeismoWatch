"""Product catalogue management (FR-A03)."""

from fastapi import APIRouter, HTTPException

from app.authorization import require_actor
from app.current_user import CurrentUserId
from app.database import get_cursor, insert_row, update_row
from app.schemas.products import Product, ProductCategory, ProductChanges, ProductInput

router = APIRouter(tags=["Products"])


def fetch_product(cursor, product_id):
    cursor.execute("SELECT * FROM Product WHERE product_id = %s", (product_id,))
    product = cursor.fetchone()
    if product is None:
        raise HTTPException(404, "Product not found.")
    return product


@router.get("/products", response_model=list[Product])
def list_products(category: ProductCategory | None = None, is_active: bool | None = None):
    with get_cursor() as cursor:
        cursor.execute(
            """SELECT *
                 FROM Product
                WHERE (%(category)s IS NULL OR category = %(category)s)
                  AND (%(is_active)s IS NULL OR is_active = %(is_active)s)
                ORDER BY product_name, product_id""",
            {"category": category, "is_active": is_active},
        )
        return cursor.fetchall()


@router.post("/products", response_model=Product, status_code=201)
def add_product(data: ProductInput, user_id: CurrentUserId):
    with get_cursor(user_id) as cursor:
        require_actor(cursor, user_id, {"Admin"})
        product_id = insert_row(cursor, "Product", data.model_dump())
        return fetch_product(cursor, product_id)


@router.get("/products/{product_id}", response_model=Product)
def get_product(product_id: int):
    with get_cursor() as cursor:
        return fetch_product(cursor, product_id)


@router.patch("/products/{product_id}", response_model=Product)
def update_product(product_id: int, data: ProductChanges, user_id: CurrentUserId):
    with get_cursor(user_id) as cursor:
        require_actor(cursor, user_id, {"Admin"})
        fetch_product(cursor, product_id)
        update_row(cursor, "Product", {"product_id": product_id}, data.model_dump(exclude_unset=True))
        return fetch_product(cursor, product_id)


@router.post("/products/{product_id}/retire", response_model=Product)
def retire_product(product_id: int, user_id: CurrentUserId):
    with get_cursor(user_id) as cursor:
        require_actor(cursor, user_id, {"Admin"})
        fetch_product(cursor, product_id)
        update_row(cursor, "Product", {"product_id": product_id}, {"is_active": False})
        return fetch_product(cursor, product_id)
