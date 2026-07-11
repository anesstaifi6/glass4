"""
Supplier controller — business logic for supplier operations.
"""

from models.supplier_model import SupplierModel
from views.arparser import arparser
from views.translations import tr


class SupplierController:

    @staticmethod
    def add_supplier(data):
        if not data.get("name", "").strip():
            raise ValueError(arparser(tr("Supplier name is required")))
        SupplierModel.add_supplier(data)

    @staticmethod
    def get_suppliers():
        return SupplierModel.get_suppliers()

    @staticmethod
    def find_supplier_by_name(name):
        return SupplierModel.find_by_name(name)

    @staticmethod
    def find_supplier_by_id(supplier_id):
        return SupplierModel.find_by_id(supplier_id)

    @staticmethod
    def update_supplier(supplier_id, data):
        if not data.get("name", "").strip():
            raise ValueError(arparser(tr("Supplier name is required")))
        SupplierModel.update_supplier(supplier_id, data)

    @staticmethod
    def delete_supplier(supplier_id):
        SupplierModel.delete_supplier(supplier_id)
