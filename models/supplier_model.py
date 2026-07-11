from bson import ObjectId
from config.db import suppliers_collection


class SupplierModel:

    @staticmethod
    def add_supplier(data):
        """Insert a new supplier record."""
        suppliers_collection.insert_one(data)

    @staticmethod
    def get_suppliers():
        """Return all suppliers."""
        return list(suppliers_collection.find())

    @staticmethod
    def find_by_id(supplier_id):
        """Return a supplier by ObjectId string."""
        return suppliers_collection.find_one({"_id": ObjectId(supplier_id)})

    @staticmethod
    def find_by_name(name):
        """Return suppliers matching the provided name."""
        return list(suppliers_collection.find({"name": {"$regex": name, "$options": "i"}}))

    @staticmethod
    def update_supplier(supplier_id, data):
        """Update a supplier by ObjectId string."""
        suppliers_collection.update_one({"_id": ObjectId(supplier_id)}, {"$set": data})

    @staticmethod
    def delete_supplier(supplier_id):
        """Delete a supplier by ObjectId string."""
        suppliers_collection.delete_one({"_id": ObjectId(supplier_id)})
