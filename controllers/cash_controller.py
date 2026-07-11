"""
Cash controller — handles cash withdrawal operations.
"""

from models.cash_model import CashModel
from views.arparser import arparser
from views.translations import tr


class CashController:

    @staticmethod
    def record_withdrawal(amount, reason, taken_by):
        """Record a cash withdrawal with validation."""
        try:
            amount = float(amount)
        except (ValueError, TypeError):
            raise ValueError(arparser(tr("Amount must be a valid number")))

        if amount <= 0:
            raise ValueError(arparser(tr("Amount must be greater than 0")))

        if not reason or not reason.strip():
            raise ValueError(arparser(tr("Reason is required")))

        if not taken_by or not taken_by.strip():
            raise ValueError(arparser(tr("Name of person is required")))

        CashModel.add_withdrawal(amount, reason, taken_by)

    @staticmethod
    def get_all_withdrawals():
        """Return all cash withdrawals."""
        return CashModel.get_withdrawals()

    @staticmethod
    def get_withdrawals_today():
        """Return today's withdrawals."""
        return CashModel.get_withdrawals_today()

    @staticmethod
    def total_withdrawn_today():
        """Get total withdrawn today."""
        return CashModel.total_withdrawn_today()

    @staticmethod
    def total_withdrawn_all():
        """Get total withdrawn all time."""
        return CashModel.total_withdrawn_all()

    @staticmethod
    def delete_withdrawal(withdrawal_id):
        """Delete a withdrawal record."""
        CashModel.delete_withdrawal(withdrawal_id)
