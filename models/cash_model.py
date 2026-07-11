"""
Cash Withdrawal model — MongoDB operations for cash withdrawals collection.
"""

from config.db import db
from bson import ObjectId
from datetime import datetime


class CashModel:
    
    @staticmethod
    def get_collection():
        """Get or create cash_withdrawals collection."""
        return db["cash_withdrawals"]

    @staticmethod
    def add_withdrawal(amount, reason, taken_by):
        """Record a cash withdrawal."""
        collection = CashModel.get_collection()
        doc = {
            "amount": float(amount),
            "reason": reason.strip(),
            "taken_by": taken_by.strip(),
            "timestamp": datetime.now(),
        }
        collection.insert_one(doc)

    @staticmethod
    def get_withdrawals():
        """Return all cash withdrawals, sorted by newest first."""
        collection = CashModel.get_collection()
        return list(collection.find().sort("timestamp", -1))

    @staticmethod
    def get_withdrawals_today():
        """Return cash withdrawals from today."""
        from datetime import date
        collection = CashModel.get_collection()
        today = date.today()
        start = datetime(today.year, today.month, today.day, 0, 0, 0)
        end = datetime(today.year, today.month, today.day, 23, 59, 59)
        
        return list(collection.find({
            "timestamp": {"$gte": start, "$lte": end}
        }).sort("timestamp", -1))

    @staticmethod
    def total_withdrawn_today():
        """Return total amount withdrawn today."""
        withdrawals = CashModel.get_withdrawals_today()
        return sum(w.get("amount", 0) for w in withdrawals)

    @staticmethod
    def total_withdrawn_all():
        """Return total amount withdrawn (all time)."""
        withdrawals = CashModel.get_withdrawals()
        return sum(w.get("amount", 0) for w in withdrawals)

    @staticmethod
    def delete_withdrawal(withdrawal_id):
        """Delete a withdrawal record."""
        collection = CashModel.get_collection()
        collection.delete_one({"_id": ObjectId(withdrawal_id)})
