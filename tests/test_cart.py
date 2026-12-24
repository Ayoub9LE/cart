import fakeredis
from fastapi.testclient import TestClient

from app import main

main.store = fakeredis.FakeRedis(decode_responses=True)
client = TestClient(main.app)


def test_add_then_clear():
    client.post("/carts/a/items", json={"product_id": 1})
    body = client.post("/carts/a/items", json={"product_id": 1, "quantity": 2}).json()
    assert body["items"] == {"1": 3}
    assert client.delete("/carts/a").status_code == 204
    assert client.get("/carts/a").json()["items"] == {}


def test_rejects_bad_quantity():
    assert client.post("/carts/a/items", json={"product_id": 1, "quantity": 0}).status_code == 422


def test_metrics_use_the_route_template():
    client.get("/carts/secret-id")
    text = client.get("/metrics").text
    assert 'route="/carts/{cart_id}"' in text
    assert "secret-id" not in text
