from fastapi import FastAPI, Query
from pydantic import BaseModel, Field
from typing import Optional, List

app = FastAPI()

# -----------------------------
# Sample Data
# -----------------------------
products = [
    {"id": 1, "name": "Wireless Mouse", "price": 499, "category": "Electronics", "stock": True},
    {"id": 2, "name": "Notebook", "price": 99, "category": "Stationery", "stock": True},
    {"id": 3, "name": "USB Hub", "price": 799, "category": "Electronics", "stock": False},
    {"id": 4, "name": "Pen Set", "price": 49, "category": "Stationery", "stock": True}
]

feedback = []
orders = []
order_counter = 1


# ---------------------------------------------------
# PRODUCT MODEL
# ---------------------------------------------------
class Product(BaseModel):
    name: str
    price: int
    category: str
    in_stock: bool


# ---------------------------------------------------
# GET ALL PRODUCTS
# ---------------------------------------------------
@app.get("/products")
def get_products():
    return {
        "products": products,
        "total": len(products)
    }


# ---------------------------------------------------
# ADD PRODUCT (POST)
# ---------------------------------------------------
@app.post("/products", status_code=201)
def add_product(product: Product):

    # check duplicate name
    for p in products:
        if p["name"].lower() == product.name.lower():
            return {"error": "Product already exists"}

    new_id = max(p["id"] for p in products) + 1

    new_product = {
        "id": new_id,
        "name": product.name,
        "price": product.price,
        "category": product.category,
        "stock": product.in_stock
    }

    products.append(new_product)

    return {
        "message": "Product added",
        "product": new_product
    }


# ---------------------------------------------------
# UPDATE PRODUCT (PUT)
# ---------------------------------------------------
@app.put("/products/{product_id}")
def update_product(
        product_id: int,
        price: Optional[int] = Query(None),
        in_stock: Optional[bool] = Query(None)
):

    for p in products:

        if p["id"] == product_id:

            if price is not None:
                p["price"] = price

            if in_stock is not None:
                p["stock"] = in_stock

            return {
                "message": "Product updated",
                "product": p
            }

    return {"error": "Product not found"}


# ---------------------------------------------------
# DELETE PRODUCT
# ---------------------------------------------------
@app.delete("/products/{product_id}")
def delete_product(product_id: int):

    for p in products:

        if p["id"] == product_id:
            products.remove(p)

            return {
                "message": f"Product '{p['name']}' deleted"
            }

    return {"error": "Product not found"}


# ---------------------------------------------------
# PRODUCTS AUDIT DASHBOARD
# MUST BE ABOVE /products/{product_id}
# ---------------------------------------------------
@app.get("/products/audit")
def products_audit():

    total_products = len(products)

    in_stock_products = [p for p in products if p["stock"]]

    out_of_stock = [p["name"] for p in products if not p["stock"]]

    total_value = sum(p["price"] * 10 for p in in_stock_products)

    most_expensive = max(products, key=lambda x: x["price"])

    return {
        "total_products": total_products,
        "in_stock_count": len(in_stock_products),
        "out_of_stock_names": out_of_stock,
        "total_stock_value": total_value,
        "most_expensive": {
            "name": most_expensive["name"],
            "price": most_expensive["price"]
        }
    }


# ---------------------------------------------------
# CATEGORY DISCOUNT (BONUS)
# MUST BE ABOVE /products/{product_id}
# ---------------------------------------------------
@app.put("/products/discount")
def category_discount(
        category: str,
        discount_percent: int
):

    updated_products = []

    for p in products:

        if p["category"].lower() == category.lower():

            new_price = int(p["price"] * (1 - discount_percent / 100))

            p["price"] = new_price

            updated_products.append({
                "name": p["name"],
                "new_price": new_price
            })

    if not updated_products:
        return {"message": "No products found in this category"}

    return {
        "updated_count": len(updated_products),
        "products": updated_products
    }


# ---------------------------------------------------
# GET SINGLE PRODUCT
# ---------------------------------------------------
@app.get("/products/{product_id}")
def get_product(product_id: int):

    for p in products:
        if p["id"] == product_id:
            return p

    return {"error": "Product not found"}


# ---------------------------------------------------
# 1️⃣ Filter Products with min_price
# ---------------------------------------------------
@app.get("/products/filter")
def filter_products(
        category: str = Query(None),
        max_price: int = Query(None),
        min_price: int = Query(None)
):

    result = products

    if category:
        result = [p for p in result if p["category"].lower() == category.lower()]

    if max_price:
        result = [p for p in result if p["price"] <= max_price]

    if min_price:
        result = [p for p in result if p["price"] >= min_price]

    return result


# ---------------------------------------------------
# 2️⃣ Get Only Product Price
# ---------------------------------------------------
@app.get("/products/{product_id}/price")
def get_product_price(product_id: int):

    for p in products:
        if p["id"] == product_id:
            return {"name": p["name"], "price": p["price"]}

    return {"error": "Product not found"}


# ---------------------------------------------------
# 3️⃣ Customer Feedback
# ---------------------------------------------------
class CustomerFeedback(BaseModel):
    customer_name: str = Field(..., min_length=2)
    product_id: int = Field(..., gt=0)
    rating: int = Field(..., ge=1, le=5)
    comment: Optional[str] = Field(None, max_length=300)


@app.post("/feedback")
def submit_feedback(data: CustomerFeedback):

    feedback_data = data.dict()

    feedback.append(feedback_data)

    return {
        "message": "Feedback submitted successfully",
        "feedback": feedback_data,
        "total_feedback": len(feedback)
    }


# ---------------------------------------------------
# 5️⃣ Bulk Order
# ---------------------------------------------------
class OrderItem(BaseModel):
    product_id: int = Field(..., gt=0)
    quantity: int = Field(..., ge=1, le=50)


class BulkOrder(BaseModel):
    company_name: str = Field(..., min_length=2)
    contact_email: str = Field(..., min_length=5)
    items: List[OrderItem] = Field(..., min_items=1)


@app.post("/orders/bulk")
def place_bulk_order(order: BulkOrder):

    confirmed = []
    failed = []
    total = 0

    for item in order.items:

        product = next((p for p in products if p["id"] == item.product_id), None)

        if not product:
            failed.append({
                "product_id": item.product_id,
                "reason": "Product not found"
            })
            continue

        if not product["stock"]:
            failed.append({
                "product_id": item.product_id,
                "reason": f"{product['name']} is out of stock"
            })
            continue

        subtotal = product["price"] * item.quantity

        confirmed.append({
            "product": product["name"],
            "qty": item.quantity,
            "subtotal": subtotal
        })

        total += subtotal

    return {
        "company": order.company_name,
        "confirmed": confirmed,
        "failed": failed,
        "grand_total": total
    }


# ---------------------------------------------------
# ⭐ BONUS – Order Status Tracker
# ---------------------------------------------------
class SimpleOrder(BaseModel):
    product_id: int
    quantity: int


@app.post("/orders")
def create_order(order: SimpleOrder):

    global order_counter

    new_order = {
        "id": order_counter,
        "product_id": order.product_id,
        "quantity": order.quantity,
        "status": "pending"
    }

    orders.append(new_order)

    order_counter += 1

    return new_order


@app.get("/orders/{order_id}")
def get_order(order_id: int):

    for o in orders:
        if o["id"] == order_id:
            return o

    return {"error": "Order not found"}


@app.patch("/orders/{order_id}/confirm")
def confirm_order(order_id: int):

    for o in orders:
        if o["id"] == order_id:
            o["status"] = "confirmed"
            return o

    return {"error": "Order not found"}