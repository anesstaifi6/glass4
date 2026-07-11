from bson import ObjectId
from config.db import clients_collection


class ClientModel:

    @staticmethod
    def add_client(data):
        """Insert a new client record."""
        clients_collection.insert_one(data)

    @staticmethod
    def get_clients():
        """Return all clients."""
        return list(clients_collection.find())

    @staticmethod
    def find_by_id(client_id):
        """Return a client by ObjectId string."""
        return clients_collection.find_one({"_id": ObjectId(client_id)})

    @staticmethod
    def find_by_name(name):
        """Return clients matching the provided name."""
        return list(clients_collection.find({"name": {"$regex": name, "$options": "i"}}))

    @staticmethod
    def delete_client(client_id):
        """Delete a client by ObjectId string."""
        clients_collection.delete_one({"_id": ObjectId(client_id)})
