import unittest
from unittest.mock import patch

from controllers.product_controller import ProductController
from models.product_model import ProductModel


class ProductProfitTests(unittest.TestCase):
    def test_calculates_profit_from_price_and_buying_price(self):
        self.assertEqual(ProductController.calculate_profit({"price": 120, "buying_price": 85}), 35)

    def test_defaults_profit_to_price_when_buying_price_missing(self):
        self.assertEqual(ProductController.calculate_profit({"price": 120}), 120)

    def test_calculates_sold_quantity_and_total_benefit_from_sales(self):
        product = {"_id": "prod-1", "price": 200, "buying_price": 130}
        sales = [
            {"items": [{"_id": "prod-1", "qty": 2, "unit": 2, "benefit_per_unit": 35, "benefit_total": 70}]},
            {"items": [{"_id": "prod-1", "qty": 3, "unit": 3, "benefit_per_unit": 35, "benefit_total": 105}]},
        ]

        with patch("controllers.product_controller.SaleModel.get_sales", return_value=sales):
            metrics = ProductController.get_sales_metrics(product)

        self.assertEqual(metrics["sold_qty"], 5)
        self.assertEqual(metrics["total_benefit"], 175)

    def test_update_sales_metrics_increments_existing_totals(self):
        with patch("models.product_model.products_collection.update_one") as mock_update:
            ProductModel.update_sales_metrics("prod-1", 2, 6)

        mock_update.assert_called_once_with(
            {"_id": "prod-1"},
            {"$inc": {"sold_quantity": 2, "total_benefit": 6}},
            upsert=True,
        )


if __name__ == "__main__":
    unittest.main()
