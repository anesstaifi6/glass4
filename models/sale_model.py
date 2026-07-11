from bson import ObjectId
from config.db import sales_collection
from datetime import datetime

class SaleModel:

    @staticmethod
    def _normalize_customer_ids(client_id):
        """Return a list of customer_id query values for object and string forms."""
        if client_id is None:
            return []

        ids = []
        try:
            object_id = ObjectId(client_id)
        except Exception:
            object_id = None

        if object_id is not None:
            ids.append(object_id)
            ids.append(str(object_id))
        else:
            ids.append(client_id)

        return ids

    @staticmethod
    def create_sale(payload):
        payload_to_insert = payload.copy()
        customer_id = payload_to_insert.get("customer_id")
        if customer_id is not None:
            try:
                payload_to_insert["customer_id"] = ObjectId(customer_id)
            except Exception:
                payload_to_insert["customer_id"] = customer_id

        return sales_collection.insert_one({
            **payload_to_insert,
            "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })

    @staticmethod
    def get_sales():
        return list(sales_collection.find())

    @staticmethod
    def _build_client_query(client_id, customer_name=None):
        ids = SaleModel._normalize_customer_ids(client_id)
        query_parts = []

        if ids:
            if len(ids) == 1:
                query_parts.append({"customer_id": ids[0]})
            else:
                query_parts.append({"customer_id": {"$in": ids}})

        if customer_name:
            query_parts.append({"customer_name": customer_name})

        if not query_parts:
            return None
        if len(query_parts) == 1:
            return query_parts[0]
        return {"$or": query_parts}

    @staticmethod
    def get_sales_by_client(client_id, customer_name=None):
        query = SaleModel._build_client_query(client_id, customer_name=customer_name)
        if not query:
            return []
        return list(sales_collection.find(query).sort("date", 1))

    @staticmethod
    def get_client_balance(client_id, customer_name=None):
        if customer_name is not None:
            sales = SaleModel.get_sales_by_client(client_id, customer_name=customer_name)
        else:
            sales = SaleModel.get_sales_by_client(client_id)
        return sum(float(s.get("due_amount", 0) or 0) for s in sales)

    @staticmethod
    def add_payment_to_sale(sale_id, amount):
        try:
            query_id = ObjectId(sale_id)
        except Exception:
            query_id = sale_id

        sale = sales_collection.find_one({"_id": query_id})
        if not sale:
            return None

        total = float(sale.get("total", 0) or 0)
        discount = float(sale.get("discount", 0) or 0)
        current_paid = float(sale.get("paid_amount", 0) or 0)
        added_amount = float(amount or 0)

        # By default do not allow overpayment; cap the new paid amount.
        new_paid = min(current_paid + added_amount, max(0.0, total - discount))
        change = (current_paid + added_amount) - new_paid
        new_due = max(0.0, total - discount - new_paid)
        new_status = "partial" if new_due > 0 else "completed"

        sales_collection.update_one(
            {"_id": query_id},
            {"$set": {
                "paid_amount": new_paid,
                "due_amount": new_due,
                "status": new_status,
            }},
        )

        return {
            **sale,
            "paid_amount": new_paid,
            "due_amount": new_due,
            "status": new_status,
            "change": change,
        }

    @staticmethod
    def distribute_client_payment(client_id, payment_amount, customer_name=None):
        """
        Distribute a payment across client's unpaid receipts (oldest first).
        Returns dict with change amount and receipts affected count.
        """
        query = SaleModel._build_client_query(client_id, customer_name=customer_name)
        if not query:
            return {"change": float(payment_amount or 0), "receipts_paid": 0}

        sales = list(sales_collection.find(query).sort("date", 1))
        
        remaining_amount = float(payment_amount or 0)
        receipts_affected = 0
        
        # Distribute payment to receipts with outstanding due
        for sale in sales:
            if remaining_amount <= 0:
                break
            
            due_amount = float(sale.get("due_amount", 0) or 0)
            if due_amount <= 0:
                continue
            
            # Calculate how much we can pay on this receipt
            payment_on_receipt = min(remaining_amount, due_amount)
            
            total = float(sale.get("total", 0) or 0)
            discount = float(sale.get("discount", 0) or 0)
            current_paid = float(sale.get("paid_amount", 0) or 0)
            
            new_paid = current_paid + payment_on_receipt
            new_due = max(0.0, total - discount - new_paid)
            new_status = "partial" if new_due > 0 else "completed"
            
            # Update the receipt
            sales_collection.update_one(
                {"_id": sale["_id"]},
                {"$set": {
                    "paid_amount": new_paid,
                    "due_amount": new_due,
                    "status": new_status,
                }},
            )
            
            remaining_amount -= payment_on_receipt
            receipts_affected += 1
        
        return {
            "change": remaining_amount,
            "receipts_paid": receipts_affected,
        }

    @staticmethod
    def get_client_credit_balance(client_id, customer_name=None):
        """
        Return the total negative credit balance for a client (store owes client).
        """
        query = SaleModel._build_client_query(client_id, customer_name=customer_name)
        if not query:
            return 0.0

        sales = list(sales_collection.find(query))
        return sum(min(0.0, float(s.get("due_amount", 0) or 0)) for s in sales)

    @staticmethod
    def consume_client_credit(client_id, credit_amount, customer_name=None):
        """
        Consume client credit entries to apply against a new receipt.
        Returns the amount of credit still unused.
        """
        if credit_amount is None or credit_amount <= 0:
            return float(credit_amount or 0)

        query = SaleModel._build_client_query(client_id, customer_name=customer_name)
        if not query:
            return float(credit_amount)

        remaining = float(credit_amount)
        credit_sales = list(sales_collection.find(query).sort("date", 1))

        for sale in credit_sales:
            if remaining <= 0:
                break

            due_amount = float(sale.get("due_amount", 0) or 0)
            if due_amount >= 0:
                continue

            available_credit = -due_amount
            used = min(remaining, available_credit)
            if used <= 0:
                continue

            new_due = due_amount + used
            new_paid = float(sale.get("paid_amount", 0) or 0) - used
            sales_collection.update_one(
                {"_id": sale["_id"]},
                {"$set": {
                    "due_amount": new_due,
                    "paid_amount": new_paid,
                }},
            )
            remaining -= used

        return remaining

    @staticmethod
    def add_client_credit(client_id, credit_amount, customer_name=None):
        """
        Create a client credit record (negative due) representing store keeping overpayment.
        """
        if credit_amount is None or credit_amount <= 0:
            return None

        try:
            # Attempt to normalize the client id for insertion
            object_id = ObjectId(client_id)
        except Exception:
            object_id = client_id

        payload = {
            "items": [],
            "total": 0.0,
            "payment_type": "cash",
            "customer_id": object_id,
            "customer_name": customer_name or None,
            "customer_phone": None,
            "discount": 0.0,
            "paid_amount": float(credit_amount),
            "due_amount": -float(credit_amount),
            "status": "completed",
            "is_quote": False,
        }

        return sales_collection.insert_one({**payload, "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")})