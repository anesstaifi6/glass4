"""
Sale controller — handles sale processing, reporting, and receipt generation.
"""

from models.sale_model import SaleModel
from models.product_model import ProductModel
from utils.receipt import generate_pdf_receipt
from utils.notifications import confirm
from collections import defaultdict


DEFAULT_CREDIT_CONFIRMATION = True


class SaleController:

    @staticmethod
    def build_sale_payload(
        cart,
        total,
        payment_type="cash",
        customer_id=None,
        customer_name=None,
        customer_phone=None,
        discount=0.0,
        paid_amount=0.0,
        due_amount=0.0,
        is_quote=False,
    ):
        """Build a normalized sale payload for storage and reporting."""
        status = "quote" if is_quote else ("partial" if due_amount > 0 else "completed")
        return {
            "items": cart,
            "total": total,
            "payment_type": payment_type,
            "customer_id": customer_id,
            "customer_name": customer_name or None,
            "customer_phone": customer_phone or None,
            "discount": discount,
            "paid_amount": paid_amount,
            "due_amount": due_amount,
            "status": status,
            "is_quote": is_quote,
        }

    @staticmethod
    def confirm_credit_sale(due_amount=0.0, customer_name=None, confirm_func=None):
        """Ask the user to confirm a client sale that will be recorded on credit."""
        if due_amount <= 0:
            return True

        if confirm_func is None:
            confirm_func = confirm

        message = (
            f"This sale has a due amount of {due_amount:.2f} DZD"
        )
        if customer_name:
            message += f" for client {customer_name}"
        message += ". Do you really want to sell on credit?"
        return bool(confirm_func(message))

    @staticmethod
    def process_sale(
        cart,
        total=None,
        payment_type="cash",
        customer_id=None,
        customer_name=None,
        customer_phone=None,
        discount=0.0,
        paid_amount=0.0,
        is_quote=False,
        confirm_credit=True,
        allow_client_credit=False,
        allow_overpay=False,
    ):
        """
        Process a sale: deduct stock unless it is a quotation, record in DB, generate receipt.
        Returns (total, due_amount, receipt_filepath).
        """
        if total is None:
            total = sum(item.get("total", item.get("price", 0) * item.get("qty", 1)) for item in cart)
        normalized_paid_amount = max(0.0, paid_amount)

        # Apply existing client credit to the new sale before capped payment logic.
        if customer_id and not is_quote:
            credit_balance = SaleModel.get_client_credit_balance(customer_id, customer_name=customer_name)
            credit_available = -credit_balance if credit_balance < 0 else 0.0
            due_before_credit = max(0.0, total - discount - normalized_paid_amount)
            credit_to_apply = min(credit_available, due_before_credit)
            if credit_to_apply > 0:
                normalized_paid_amount += credit_to_apply
                SaleModel.consume_client_credit(customer_id, credit_to_apply, customer_name=customer_name)

        # If overpaying is explicitly allowed, accept the given paid amount.
        if allow_overpay or (customer_id and allow_client_credit):
            paid_amount = normalized_paid_amount
        else:
            paid_amount = min(normalized_paid_amount, total)

        # Compute due; allow negative due when overpayment is accepted.
        if allow_overpay or (customer_id and allow_client_credit):
            due_amount = total - discount - paid_amount
        else:
            due_amount = max(0.0, total - discount - paid_amount)

        if not is_quote and due_amount > 0 and customer_id and confirm_credit and not allow_client_credit:
            if not SaleController.confirm_credit_sale(due_amount=due_amount, customer_name=customer_name):
                return total, due_amount, None

        normalized_cart = []
        for item in cart:
            normalized_item = dict(item)
            product = ProductModel.get_product_by_id(str(item.get("_id") or ""))
            selling_price = float(item.get("price", product.get("price", 0) if product else 0) or 0)
            buying_price = float(product.get("buying_price", 0) if product else 0)
            benefit_per_unit = round(selling_price - buying_price, 2)
            quantity = item.get("qty", item.get("quantity", item.get("unit", 1)))
            try:
                quantity = int(quantity)
            except Exception:
                quantity = 0
            sold_quantity = float(item.get("unit", quantity) or quantity)
            if quantity <= 0:
                quantity = int(item.get("unit", 0) or 0)
            normalized_item["selling_price"] = selling_price
            normalized_item["buying_price"] = buying_price
            normalized_item["benefit_per_unit"] = benefit_per_unit
            normalized_item["benefit_total"] = round(benefit_per_unit * sold_quantity, 2)
            normalized_cart.append(normalized_item)

        if not is_quote:
            for item in normalized_cart:
                stock_delta = float(item.get("unit", item.get("qty", 1)) or 0)
                sold_quantity = float(item.get("unit", item.get("qty", 1)) or 0)
                ProductModel.update_quantity(item["_id"], stock_delta)
                ProductModel.update_sales_metrics(
                    item.get("_id"),
                    sold_quantity,
                    item.get("benefit_total", 0),
                )

        payload = SaleController.build_sale_payload(
            normalized_cart,
            total,
            payment_type=payment_type,
            customer_id=customer_id,
            customer_name=customer_name,
            customer_phone=customer_phone,
            discount=discount,
            paid_amount=paid_amount,
            due_amount=due_amount,
            is_quote=is_quote,
        )
        SaleModel.create_sale(payload)
        filepath = generate_pdf_receipt(
            cart,
            total,
            customer_name=customer_name,
            customer_phone=customer_phone,
            paid_amount=paid_amount,
            due_amount=due_amount,
            remise_amount=discount,
            is_quote=is_quote,
            payment_type=payment_type,
        )

        return total, due_amount, filepath

    @staticmethod
    def total_paid_amount():
        """Return the total amount paid across all sales."""
        sales = SaleModel.get_sales()
        return sum(float(s.get("paid_amount", 0) or 0) for s in sales)

    @staticmethod
    def total_client_debt():
        """Return the total due amount across all sales."""
        sales = SaleModel.get_sales()
        return sum(float(s.get("due_amount", 0) or 0) for s in sales)

    @staticmethod
    def total_benefits():
        """Return the total benefits (profit) across all sales."""
        sales = SaleModel.get_sales()
        total_benefit = 0
        for sale in sales:
            items = sale.get("items", [])
            for item in items:
                total_benefit += float(item.get("benefit_total", 0) or 0)
        return total_benefit

    @staticmethod
    def daily_report():
        """Return total revenue across all sales."""
        sales = SaleModel.get_sales()
        return sum(s["total"] for s in sales)

    @staticmethod
    def sales_per_day():
        """Return a dict of {date_str: total_revenue} grouped by day."""
        sales = SaleModel.get_sales()
        data = defaultdict(int)
        for s in sales:
            day = s["date"][:10]  # YYYY-MM-DD
            data[day] += s["total"]
        return dict(data)

    @staticmethod
    def get_sales():
        """Return all sales records."""
        return SaleModel.get_sales()

    @staticmethod
    def sales_per_month():
        """Return a dict of {YYYY-MM: total_revenue} grouped by month."""
        sales = SaleModel.get_sales()
        data = defaultdict(int)
        for s in sales:
            month = s["date"][:7]  # YYYY-MM
            data[month] += s["total"]
        return dict(data)