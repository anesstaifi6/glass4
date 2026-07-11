"""
Fund controller — handles store funding operations.
"""

from models.fund_model import FundModel
from views.arparser import arparser
from views.translations import tr


class FundController:

    @staticmethod
    def record_fund(amount, reason, taken_by):
        try:
            amount = float(amount)
        except (ValueError, TypeError):
            raise ValueError(arparser(tr("Amount must be a valid number")))

        if amount == 0:
            raise ValueError(arparser(tr("Amount must be non-zero")))

        if not reason or not reason.strip():
            raise ValueError(arparser(tr("Reason is required")))

        if not taken_by or not taken_by.strip():
            raise ValueError(arparser(tr("Name of person is required")))

        FundModel.add_fund(amount, reason, taken_by)

    @staticmethod
    def get_all_funds():
        return FundModel.get_funds()

    @staticmethod
    def total_funds_today():
        return FundModel.total_funds_today()

    @staticmethod
    def total_funds_all():
        return FundModel.total_funds_all()

    @staticmethod
    def delete_fund(fund_id):
        FundModel.delete_fund(fund_id)
