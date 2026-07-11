"""
Product controller — business logic for product operations.
"""

from models.product_model import ProductModel
from models.sale_model import SaleModel
from views.arparser import arparser
from views.translations import tr 

class ProductController:

    ALLOWED_CATEGORIES = [
        "Glass",
        "Baguette",
        "Motif",
    ]

    @staticmethod
    def calculate_profit(product):
        """Return selling profit based on price minus buying price."""
        price = product.get("price", 0)
        buying_price = product.get("buying_price", 0)
        if not isinstance(price, (int, float)):
            price = 0
        if not isinstance(buying_price, (int, float)):
            buying_price = 0
        return round(float(price) - float(buying_price), 2)

    @staticmethod
    def add_product(data):
        """Add a new product with validation."""
        if not data.get("name", "").strip():
            raise ValueError(arparser(tr("Product name is required")))
        if data.get("category") not in ProductController.ALLOWED_CATEGORIES:
            raise ValueError(arparser(tr("Category must be Glass, Baguette, Installation or Motif")))
        if not isinstance(data.get("price"), (int, float)) or data["price"] <= 0:
            raise ValueError(arparser(tr("Price must be a positive number")))
        if not isinstance(data.get("buying_price"), (int, float)) or data.get("buying_price") < 0:
            raise ValueError(arparser(tr("Buying price must be a non-negative number")))
        if not isinstance(data.get("quantity"), (int, float)) or data["quantity"] < 0:
            raise ValueError(arparser(tr("Quantity must be a non-negative number")))
        ProductModel.add_product(data)

    @staticmethod
    def get_products():
        """Return all products."""
        return ProductModel.get_products()

    @staticmethod
    def search(name):
        """Search products by name (case-insensitive)."""
        return ProductModel.find_by_name(name)

    @staticmethod
    def find_by_barcode(code):
        """Find a single product by barcode or reference."""
        return ProductModel.find_by_barcode(code)

    @staticmethod
    def get_product_by_id(product_id):
        """Return a single product by its ObjectId."""
        return ProductModel.get_product_by_id(product_id)

    @staticmethod
    def update_product(product_id, data):
        """Update an existing product with validation."""
        if not data.get("name", "").strip():
            raise ValueError(arparser(tr("Product name is required")))
        if data.get("category") not in ProductController.ALLOWED_CATEGORIES:
            raise ValueError(arparser(tr("Category must be Glass, Baguette, or Motif")))
        if not isinstance(data.get("price"), (int, float)) or data["price"] <= 0:
            raise ValueError(arparser(tr("Price must be a positive number")))
        if not isinstance(data.get("buying_price"), (int, float)) or data.get("buying_price") < 0:
            raise ValueError(arparser(tr("Buying price must be a non-negative number")))
        if not isinstance(data.get("quantity"), (int, float)) or data["quantity"] < 0:
            raise ValueError(arparser(tr("Quantity must be a non-negative number")))
        ProductModel.update_product(product_id, data)

    @staticmethod
    def filter_products(category=None, min_price=None, max_price=None, name=None):
        """Filter products by category, price range, and/or name."""
        return ProductModel.filter_products(category, min_price, max_price, name)

    @staticmethod
    def get_categories():
        """Return all distinct categories."""
        return ProductModel.get_categories()

    @staticmethod
    def get_sales_metrics(product):
        """Return sold quantity and total benefit for a product from stored product metrics or sales history."""
        stored_sold_qty = product.get("sold_quantity")
        stored_total_benefit = product.get("total_benefit")

        if stored_sold_qty is not None or stored_total_benefit is not None:
            return {
                "sold_qty": float(stored_sold_qty or 0),
                "total_benefit": round(float(stored_total_benefit or 0), 2),
            }

        product_id = str(product.get("_id") or "")
        sold_qty = 0
        total_benefit = 0.0

        for sale in SaleModel.get_sales():
            for item in sale.get("items", []) or []:
                item_id = str(item.get("_id") or "")
                if item_id != product_id:
                    continue

                qty = item.get("qty", item.get("quantity", item.get("unit", 1)))
                unit = item.get("unit", qty)
                try:
                    sold_quantity = float(unit or qty or 0)
                except Exception:
                    sold_quantity = 0.0

                sold_qty += sold_quantity

                benefit_total = item.get("benefit_total")
                if benefit_total is None:
                    benefit_per_unit = item.get("benefit_per_unit")
                    if benefit_per_unit is None:
                        price = item.get("price", product.get("price", 0))
                        buying_price = item.get("buying_price", product.get("buying_price", 0))
                        benefit_per_unit = float(price or 0) - float(buying_price or 0)
                    benefit_total = quantity * float(benefit_per_unit or 0)

                total_benefit += float(benefit_total or 0)

        return {
            "sold_qty": sold_qty,
            "total_benefit": round(total_benefit, 2),
        }