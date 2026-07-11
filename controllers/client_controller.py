"""
Client controller — business logic for client operations.
"""

from models.client_model import ClientModel
from models.sale_model import SaleModel
from views.arparser import arparser
from views.translations import tr


class ClientController:

    @staticmethod
    def add_client(data):
        if not data.get("name", "").strip():
            raise ValueError(arparser(tr("Client name is required")))
        ClientModel.add_client(data)

    @staticmethod
    def get_clients():
        return ClientModel.get_clients()

    @staticmethod
    def find_client_by_name(name):
        return ClientModel.find_by_name(name)

    @staticmethod
    def find_client_by_id(client_id):
        return ClientModel.find_by_id(client_id)

    @staticmethod
    def get_client_sales(client_id):
        client = ClientModel.find_by_id(client_id)
        customer_name = client.get("name") if client else None
        return SaleModel.get_sales_by_client(client_id, customer_name=customer_name)

    @staticmethod
    def get_client_balance(client_id):
        client = ClientModel.find_by_id(client_id)
        customer_name = client.get("name") if client else None
        return SaleModel.get_client_balance(client_id, customer_name=customer_name)

    @staticmethod
    def delete_client(client_id):
        ClientModel.delete_client(client_id)
