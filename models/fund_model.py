"""
Fund model — MongoDB operations for store funding (deposits) collection.
"""

from config.db import db
from bson import ObjectId
from datetime import datetime


class FundModel:
    @staticmethod
    def get_collection():
        return db["funds"]

    @staticmethod
    def add_fund(amount, reason, taken_by):
        collection = FundModel.get_collection()
        doc = {
            "amount": float(amount),
            "reason": reason.strip(),
            "taken_by": taken_by.strip(),
            "timestamp": datetime.now(),
        }
        collection.insert_one(doc)

    @staticmethod
    def get_funds():
        collection = FundModel.get_collection()
        return list(collection.find().sort("timestamp", -1))

    @staticmethod
    def get_funds_today():
        from datetime import date
        collection = FundModel.get_collection()
        today = date.today()
        start = datetime(today.year, today.month, today.day, 0, 0, 0)
        end = datetime(today.year, today.month, today.day, 23, 59, 59)
        return list(collection.find({
            "timestamp": {"$gte": start, "$lte": end}
        }).sort("timestamp", -1))

    @staticmethod
    def total_funds_today():
        funds = FundModel.get_funds_today()
        return sum(f.get("amount", 0) for f in funds)

    @staticmethod
    def total_funds_all():
        funds = FundModel.get_funds()
        return sum(f.get("amount", 0) for f in funds)

    @staticmethod
    def delete_fund(fund_id):
        collection = FundModel.get_collection()
        collection.delete_one({"_id": ObjectId(fund_id)})
