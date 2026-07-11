from pymongo import MongoClient

client = MongoClient("mongodb://localhost:27017/")
db = client["glass_store"]

users_collection = db["users"]
products_collection = db["products"]
sales_collection = db["sales"]
clients_collection = db["clients"]
suppliers_collection = db["suppliers"]

