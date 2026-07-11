from config.db import db, users_collection, products_collection, sales_collection, clients_collection, suppliers_collection
from utils.security import hash_password

# clear old data for a fresh start
for collection in [users_collection, products_collection, sales_collection, clients_collection, suppliers_collection, db["cash_withdrawals"]]:
    collection.delete_many({})

# insert correct admin user
users_collection.insert_one({
    "username": "admin",
    "password": hash_password("1234"),
    "role": "admin"
})
# insert correct cashier user
users_collection.insert_one({
    "username": "cashier",
    "password": hash_password("1234"),
    "role": "cashier"
})

print("Fresh database initialized with zeroed records and default users")