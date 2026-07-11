from bson import ObjectId
import models.sale_model as sale_model_module
from models.sale_model import SaleModel
from controllers.sale_controller import SaleController


def test_add_payment_updates_due_and_status(monkeypatch):
    sale_id = ObjectId()
    existing_sale = {
        "_id": sale_id,
        "total": 1000,
        "discount": 0,
        "paid_amount": 300,
        "due_amount": 700,
        "status": "partial",
    }

    updated = {}

    def fake_find_one(query):
        assert query == {"_id": sale_id}
        return existing_sale

    def fake_update_one(query, update):
        updated["query"] = query
        updated["update"] = update
        return None

    monkeypatch.setattr(sale_model_module.sales_collection, "find_one", fake_find_one)
    monkeypatch.setattr(sale_model_module.sales_collection, "update_one", fake_update_one)

    updated_sale = SaleModel.add_payment_to_sale(str(sale_id), 250)

    assert updated_sale["paid_amount"] == 550
    assert updated_sale["due_amount"] == 450
    assert updated_sale["status"] == "partial"
    assert updated["query"] == {"_id": sale_id}


def test_process_sale_caps_paid_amount_to_total(monkeypatch):
    captured = {}

    monkeypatch.setattr("controllers.sale_controller.ProductModel.update_quantity", lambda *_args, **_kwargs: None)
    monkeypatch.setattr("controllers.sale_controller.generate_pdf_receipt", lambda *args, **kwargs: "/tmp/receipt.pdf")

    def fake_create_sale(payload):
        captured["payload"] = payload
        return None

    monkeypatch.setattr("controllers.sale_controller.SaleModel.create_sale", fake_create_sale)

    SaleController.process_sale(
        [{"_id": "p1", "qty": 1, "total": 1000}],
        paid_amount=1500,
    )

    assert captured["payload"]["paid_amount"] == 1000
    assert captured["payload"]["due_amount"] == 0


def test_process_sale_allows_client_credit_for_overpayment(monkeypatch):
    captured = {}

    monkeypatch.setattr("controllers.sale_controller.ProductModel.update_quantity", lambda *_args, **_kwargs: None)
    monkeypatch.setattr("controllers.sale_controller.generate_pdf_receipt", lambda *args, **kwargs: "/tmp/receipt.pdf")

    def fake_create_sale(payload):
        captured["payload"] = payload
        return None

    monkeypatch.setattr("controllers.sale_controller.SaleModel.create_sale", fake_create_sale)

    SaleController.process_sale(
        [{"_id": "p1", "qty": 1, "total": 1000}],
        customer_id="client-1",
        paid_amount=1500,
        allow_client_credit=True,
    )

    assert captured["payload"]["paid_amount"] == 1500
    assert captured["payload"]["due_amount"] == -500


def test_confirm_credit_sale_requires_confirmation_for_client():
    confirmed_messages = []

    def fake_confirm(message):
        confirmed_messages.append(message)
        return False

    result = SaleController.confirm_credit_sale(
        due_amount=500,
        customer_name="Alice",
        confirm_func=fake_confirm,
    )

    assert result is False
    assert confirmed_messages
    assert "credit" in confirmed_messages[0].lower()
