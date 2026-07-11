from controllers.sale_controller import SaleController


def test_dashboard_payment_metrics(monkeypatch):
    sales = [
        {"paid_amount": 200, "due_amount": 300},
        {"paid_amount": 150, "due_amount": 50},
        {"paid_amount": 0, "due_amount": 0},
    ]

    monkeypatch.setattr("controllers.sale_controller.SaleModel.get_sales", lambda: sales)

    assert SaleController.total_paid_amount() == 350
    assert SaleController.total_client_debt() == 350
