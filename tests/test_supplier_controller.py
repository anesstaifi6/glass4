import pytest

from controllers import supplier_controller as supplier_controller_module
from controllers.supplier_controller import SupplierController


def test_add_supplier_requires_name(monkeypatch):
    called = {}

    def fake_add_supplier(data):
        called["data"] = data

    monkeypatch.setattr(supplier_controller_module.SupplierModel, "add_supplier", fake_add_supplier)

    with pytest.raises(ValueError):
        SupplierController.add_supplier({"name": "   ", "phone": "0555", "description": ""})

    assert called == {}


def test_update_supplier_requires_name(monkeypatch):
    called = {}

    def fake_update_supplier(supplier_id, data):
        called["supplier_id"] = supplier_id
        called["data"] = data

    monkeypatch.setattr(supplier_controller_module.SupplierModel, "update_supplier", fake_update_supplier)

    with pytest.raises(ValueError):
        SupplierController.update_supplier("supplier-1", {"name": "   ", "phone": "0555", "description": ""})

    assert called == {}
