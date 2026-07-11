"""
Fund View — Page for adding funds to the store (mirrors Cash Withdrawals UI).
"""

import calendar
import customtkinter as ctk
import tkinter as tk
from tkinter import ttk
from datetime import datetime

from controllers.fund_controller import FundController
from utils.notifications import success, error, confirm
from views.theme import COLORS, FONTS, ENTRY_STYLE
from views.arparser import arparser
from views.translations import tr


class FundView:

    def __init__(self, parent):
        self.frame = ctk.CTkFrame(parent, fg_color="transparent")
        self.frame.pack(fill="both", expand=True, padx=20, pady=20)

        self.amount_var = tk.StringVar(value="0")
        self.reason_var = tk.StringVar()
        self.taken_by_var = tk.StringVar()
        self.month_filter_var = tk.StringVar(value=arparser(tr("All Months")))

        self._build_header()
        self._build_form()
        self._build_history()
        self._refresh_history()

    def _build_header(self):
        header = ctk.CTkFrame(
            self.frame, fg_color=COLORS["bg_card"], corner_radius=12,
            border_width=2, border_color=COLORS["success"],
        )
        header.pack(fill="x", pady=(0, 16))

        left = ctk.CTkFrame(header, fg_color="transparent")
        left.pack(side="left", fill="x", expand=True, padx=16, pady=16)

        ctk.CTkLabel(
            left, text="💳 " + arparser(tr("Fund Store")),
            font=FONTS["heading"], text_color=COLORS["success"],
        ).pack(anchor="w")

        stats_frame = ctk.CTkFrame(left, fg_color="transparent")
        stats_frame.pack(anchor="w", pady=(8, 0))

        self.today_label = ctk.CTkLabel(
            stats_frame, text=arparser(tr("Today: 0 DZD")),
            font=FONTS["body"], text_color=COLORS["text_secondary"],
        )
        self.today_label.pack(side="left", padx=(0, 24))

        self.total_label = ctk.CTkLabel(
            stats_frame, text= f'{arparser(tr("Total: "))}0 DZD',
            font=FONTS["body"], text_color=COLORS["text_secondary"],
        )
        self.total_label.pack(side="left")

    def _build_form(self):
        form_card = ctk.CTkFrame(
            self.frame, fg_color=COLORS["bg_card"], corner_radius=12,
            border_width=2, border_color=COLORS["border"],
        )
        form_card.pack(fill="x", pady=(0, 16))

        form_header = ctk.CTkFrame(form_card, fg_color="transparent")
        form_header.pack(fill="x", padx=16, pady=(14, 10))
        ctk.CTkLabel(
            form_header, text="📝 " + arparser(tr("Record Fund")),
            font=FONTS["heading_md"], text_color=COLORS["accent"],
        ).pack(anchor="w")

        fields_frame = ctk.CTkFrame(form_card, fg_color="transparent")
        fields_frame.pack(fill="x", padx=16, pady=(0, 16))

        row1 = ctk.CTkFrame(fields_frame, fg_color="transparent")
        row1.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(row1, text=arparser(tr("Amount (DZD):")), font=FONTS["body_bold"], text_color=COLORS["text_secondary"]).pack(side="left", padx=(0, 8))
        ctk.CTkEntry(row1, textvariable=self.amount_var, width=140, **ENTRY_STYLE).pack(side="left", padx=(0, 32))

        ctk.CTkLabel(row1, text=arparser(tr("Reason:")), font=FONTS["body_bold"], text_color=COLORS["text_secondary"]).pack(side="left", padx=(0, 8))
        ctk.CTkEntry(row1, textvariable=self.reason_var, placeholder_text=arparser(tr("e.g., Investor, Loan, etc.")), width=280, **ENTRY_STYLE).pack(side="left", padx=(0, 32))

        row2 = ctk.CTkFrame(fields_frame, fg_color="transparent")
        row2.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(row2, text=arparser(tr("Taken by:")), font=FONTS["body_bold"], text_color=COLORS["text_secondary"]).pack(side="left", padx=(0, 8))
        ctk.CTkEntry(row2, textvariable=self.taken_by_var, placeholder_text=arparser(tr("Person name")), width=200, **ENTRY_STYLE).pack(side="left", padx=(0, 32))

        ctk.CTkButton(
            row2, text="✅ " + arparser(tr("Record")),
            width=120, height=36, fg_color=COLORS["success"], hover_color=COLORS["accent"],
            font=FONTS["body_bold"], corner_radius=8, command=self._record_fund,
        ).pack(side="left")

    def _build_history(self):
        history_card = ctk.CTkFrame(
            self.frame, fg_color=COLORS["bg_card"], corner_radius=12,
            border_width=2, border_color=COLORS["border"],
        )
        history_card.pack(fill="both", expand=True)

        history_header = ctk.CTkFrame(history_card, fg_color="transparent")
        history_header.pack(fill="x", padx=16, pady=(14, 10))
        ctk.CTkLabel(
            history_header, text="📊 " + arparser(tr("Fund History")),
            font=FONTS["heading_md"], text_color=COLORS["accent"],
        ).pack(anchor="w")

        filter_row = ctk.CTkFrame(history_card, fg_color="transparent")
        filter_row.pack(fill="x", padx=16, pady=(0, 10))

        ctk.CTkLabel(
            filter_row, text=arparser(tr("Filter by Month/Year:")),
            font=FONTS["body_bold"], text_color=COLORS["text_secondary"],
        ).pack(side="left", padx=(0, 8))

        self.month_menu = ctk.CTkOptionMenu(
            filter_row, values=[arparser(tr("All Months"))], variable=self.month_filter_var,
            width=170, fg_color=COLORS["bg_input"], button_color=COLORS["accent"],
            button_hover_color=COLORS["accent_hover"], text_color=COLORS["text_primary"],
            font=FONTS["body"], corner_radius=8, command=lambda *_: self._refresh_history(),
        )
        self.month_menu.set(self.month_filter_var.get())
        self.month_menu.pack(side="left")

        self.history_tree = ttk.Treeview(history_card, columns=("DateTime", "Amount", "Reason", "TakenBy"), show="headings", style="Dark.Treeview", height=14)
        self.history_tree.heading("DateTime", text=arparser(tr("Date & Time")))
        self.history_tree.heading("Amount", text=arparser(tr("Amount (DZD)")))
        self.history_tree.heading("Reason", text=arparser(tr("Reason")))
        self.history_tree.heading("TakenBy", text=arparser(tr("Taken By")))
        self.history_tree.column("DateTime", width=160, anchor="center")
        self.history_tree.column("Amount", width=120, anchor="center")
        self.history_tree.column("Reason", width=240, anchor="center")
        self.history_tree.column("TakenBy", width=150, anchor="center")

        scrollbar = ttk.Scrollbar(history_card, orient="vertical", command=self.history_tree.yview)
        self.history_tree.configure(yscrollcommand=scrollbar.set)
        self.history_tree.pack(side="left", fill="both", expand=True, padx=(12, 0), pady=12)
        scrollbar.pack(side="right", fill="y", pady=12, padx=(0, 8))

        self.history_tree.bind("<Button-3>", self._on_right_click)

    def _record_fund(self):
        amount = self.amount_var.get().strip()
        reason = self.reason_var.get().strip()
        taken_by = self.taken_by_var.get().strip()

        if not amount or not reason or not taken_by:
            error(arparser(tr("Please fill all fields")))
            return

        try:
            FundController.record_fund(amount, reason, taken_by)
            success(arparser(tr("✅ Fund recorded successfully")))
            self.amount_var.set("0")
            self.reason_var.set("")
            self.taken_by_var.set("")
            self._refresh_history()
        except ValueError as e:
            error(str(e))

    def _get_month_filter_values(self, funds):
        month_set = set()
        for f in funds:
            ts = f.get("timestamp")
            if isinstance(ts, datetime):
                month_set.add((ts.year, ts.month))

        sorted_months = sorted(month_set)
        month_labels = [arparser(tr("All Months"))]
        for year, month in sorted_months:
            month_labels.append(f"{year}-{month:02d}")
        return month_labels

    def _refresh_history(self):
        self.history_tree.delete(*self.history_tree.get_children())

        funds = FundController.get_all_funds()
        filter_values = self._get_month_filter_values(funds)
        self.month_menu.configure(values=filter_values)
        if self.month_filter_var.get() not in filter_values:
            self.month_filter_var.set(filter_values[0])

        selected_month = self.month_filter_var.get()
        if selected_month != arparser(tr("All Months")):
            year, month = selected_month.split("-")
            selected_year = int(year)
            selected_month_num = int(month)
            funds = [
                f for f in funds
                if isinstance(f.get("timestamp"), datetime)
                and f["timestamp"].year == selected_year
                and f["timestamp"].month == selected_month_num
            ]

        for f in funds:
            timestamp = f.get("timestamp", datetime.now())
            if isinstance(timestamp, datetime):
                dt_str = timestamp.strftime("%Y-%m-%d %H:%M")
            else:
                dt_str = str(timestamp)

            self.history_tree.insert("", "end", values=(dt_str, f"{f.get('amount', 0):.2f}", f.get("reason", ""), f.get("taken_by", "")))

        today_total = FundController.total_funds_today()
        all_total = FundController.total_funds_all()

        self.today_label.configure(text=arparser(tr("Today: {} DZD")).format(f"{today_total:.2f}"))
        self.total_label.configure(text=arparser(tr("Total: {} DZD")).format(f"{all_total:.2f}"))

    def _on_right_click(self, event):
        item = self.history_tree.selection()
        if not item:
            return

        menu = tk.Menu(self.frame, tearoff=False)
        menu.add_command(label=arparser(tr("Delete")), command=lambda: self._delete_fund(item[0]))
        menu.post(event.x_root, event.y_root)

    def _delete_fund(self, item_id):
        if not confirm(arparser(tr("Delete this fund record?"))):
            return

        funds = FundController.get_all_funds()
        index = list(self.history_tree.get_children()).index(item_id)
        if 0 <= index < len(funds):
            FundController.delete_fund(str(funds[index]["_id"]))
            success(arparser(tr("✅ Fund deleted")))
            self._refresh_history()
