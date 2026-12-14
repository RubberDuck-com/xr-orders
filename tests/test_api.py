def create(client, order_id="ord_1"):
    response = client.post("/orders", json={"customer_id": "cus_1", "amount_cents": 4200, "id": order_id})
    assert response.status_code == 201
    return response.json()


def test_create_and_read(client):
    created = create(client)
    assert created["status"] == "pending"
    assert client.get("/orders/ord_1").json()["amount_cents"] == 4200


def test_read_unknown_order(client):
    assert client.get("/orders/ord_missing").status_code == 404


def test_pay(client):
    create(client)
    response = client.post("/orders/ord_1/pay")
    assert response.status_code == 200
    assert response.json()["status"] == "settled"


def test_pay_twice_conflicts(client):
    create(client)
    client.post("/orders/ord_1/pay")
    assert client.post("/orders/ord_1/pay").status_code == 409


def test_refund(client):
    create(client)
    client.post("/orders/ord_1/pay")
    response = client.post("/orders/ord_1/refunds")
    assert response.status_code == 200
    assert response.json()["status"] == "refunded"


def test_refund_unpaid_order_conflicts(client):
    create(client)
    assert client.post("/orders/ord_1/refunds").status_code == 409


def test_refund_unknown_order(client):
    assert client.post("/orders/ord_missing/refunds").status_code == 404
