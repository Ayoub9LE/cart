import os

import redis
from fastapi import FastAPI
from pydantic import BaseModel, Field

from app import obs

TTL_SECONDS = 7 * 24 * 3600
store = redis.Redis.from_url(
    os.getenv("REDIS_URL", "redis://localhost:6379/0"),
    decode_responses=True,
    socket_timeout=2,
    socket_connect_timeout=2,
)

app = FastAPI(title="cart")
obs.setup(app, "cart", lambda: store.ping())


class Item(BaseModel):
    product_id: int = Field(gt=0)
    quantity: int = Field(default=1, gt=0, le=20)


def read(cart_id: str) -> dict[str, int]:
    return {pid: int(qty) for pid, qty in store.hgetall(f"cart:{cart_id}").items()}


@app.get("/carts/{cart_id}")
def get_cart(cart_id: str):
    return {"id": cart_id, "items": read(cart_id)}


@app.post("/carts/{cart_id}/items")
def add_item(cart_id: str, item: Item):
    key = f"cart:{cart_id}"
    with store.pipeline() as pipe:
        pipe.hincrby(key, str(item.product_id), item.quantity)
        pipe.expire(key, TTL_SECONDS)
        pipe.execute()
    return {"id": cart_id, "items": read(cart_id)}


@app.delete("/carts/{cart_id}", status_code=204)
def clear_cart(cart_id: str):
    store.delete(f"cart:{cart_id}")
