from models.sale_model import SaleModel


def test_client_balance_sums_unpaid_amounts(monkeypatch):
    sales = [
        {"due_amount": 1000},
        {"due_amount": 250},
        {"due_amount": 0},
    ]

    monkeypatch.setattr(SaleModel, "get_sales_by_client", lambda client_id: sales)

    assert SaleModel.get_client_balance("client-1") == 1250
