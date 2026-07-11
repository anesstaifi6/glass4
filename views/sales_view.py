"""
Sales View — Point of Sale with product dropdown, client selection, auto-calculated area,
price filling from product, and a cleaner properties form.
"""

from logging import root

import customtkinter as ctk
import tkinter as tk
from tkinter import ttk
from datetime import datetime
import os
import subprocess
import sys

from controllers.product_controller import ProductController
from controllers.sale_controller import SaleController
from controllers.client_controller import ClientController
from models.product_model import ProductModel
from utils.notifications import success, error, confirm
from views.theme import COLORS, FONTS, ENTRY_STYLE
from views.arparser import arparser
from views.translations import tr


class SalesView:

    def __init__(self, parent):
        self.frame = ctk.CTkFrame(parent, fg_color="transparent")
        self.frame.pack(fill="both", expand=True, padx=12, pady=0)

        self.cart = []
        self.editing_cart_index = None
        self.products = ProductController.get_products()
        self.clients = ClientController.get_clients()

        # build product map by name and gather categories
        self.product_map = {}
        self.product_values = []
        categories = set()
        for product in self.products:
            name = product.get('name', '')
            self.product_map[name] = product
            self.product_values.append(name)
            categories.add(product.get('category', '') or "")
        self.category_values = [c for c in sorted(categories) if c]
        self.category_var = tk.StringVar(
            value=self.category_values[0] if self.category_values else ""
)

        self.client_map = {"Walk-in": None}
        self.client_values = ["Walk-in"]
        for client in self.clients:
            label = client.get("name", "")
            self.client_map[label] = client
            self.client_values.append(label)

        self.invoice_var = tk.StringVar(value=f"BC{datetime.now().strftime('%H%M%S')}")
        self.client_select_var = tk.StringVar(value="Walk-in")
        self.client_name_var = tk.StringVar()
        self.guest_name_var = tk.StringVar()
        self.client_balance_var = tk.StringVar(value=arparser(tr("Client owes: 0 DZD")))
        self.product_var = tk.StringVar()
        self.price_var = tk.StringVar(value="0.00")
        self.width_var = tk.StringVar(value="100")
        self.length_var = tk.StringVar(value="100")
        self.area_var = tk.StringVar(value="1.00")
        self.unit_var = tk.StringVar(value="1.00")
        self.dv_type_var = tk.StringVar(value="Simple")
        self.qty_var = tk.StringVar(value="1")
        self.unit_display_var = tk.StringVar(value=f"Unit: {self.unit_var.get()}")
        self.payment_type = tk.StringVar(value="Cash")
        self.paid_var = tk.StringVar(value="0.00")
        self.remise_var = tk.StringVar(value="0.00")
        self.line_total_var = tk.StringVar(value="0.00 DZD")
        self.total_var = tk.StringVar(value="0.00")
        self.total_override = False
        self.selected_item_total_var = tk.StringVar(value="0.00")

        self._build_header()
        self._build_product_row_called = False
        self._build_body()
        self._bind_calculation_traces()
        self._update_clock()
        self._apply_dimension_rules()
        self._on_category_selected()
        self._update_line_preview()

        root = self.frame.winfo_toplevel()
        root.bind("<F12>", lambda e: self._save_sale())
        root.bind("<F11>", lambda e: self._new_sale())

        # keep unit display in sync with unit_var
        try:
            self.unit_var.trace_add("write", lambda *_: self.unit_display_var.set(f"Unit: {self.unit_var.get()}"))
        except Exception:
            pass

    # ─── UI BUILDERS ───
    def _build_header(self):
        header = ctk.CTkFrame(self.frame, fg_color="transparent")
        # hide header to allow product details to sit at the extreme top
        header.pack_forget()

        header.columnconfigure(0, weight=55, uniform="panel")
        header.columnconfigure(1, weight=0)
        header.columnconfigure(2, weight=45, uniform="panel")
        header.rowconfigure(0, weight=1)

        # header left empty (content moved into the product details card)

    def _build_product_row(self, parent=None):
        if parent is None:
            parent = self.frame
        article_card = ctk.CTkFrame(
            parent, fg_color=COLORS["bg_card"], corner_radius=12,
            border_width=2, border_color=COLORS["border"],
        )
        parent.rowconfigure(0, weight=1)
        parent.columnconfigure(0, weight=1)
        article_card.grid(row=0, column=0, sticky="nsew", padx=0, pady=0)

        # Header label


        # Move client/guest/balance/DV controls into the product card
        info_frame = ctk.CTkFrame(article_card, fg_color="transparent")
        info_frame.pack(fill="x", padx=8, pady=(6, 4))
        info_frame.columnconfigure(0, weight=1)
        info_frame.columnconfigure(1, weight=1)

        client_area = ctk.CTkFrame(info_frame, fg_color="transparent")
        client_area.grid(row=0, column=0, sticky="ew", pady=(0, 6), padx=(0, 10))
        ctk.CTkLabel(client_area, text="👤 " + arparser(tr("Client:")), font=FONTS["body_bold"], text_color=COLORS["text_secondary"]).pack(side="left", padx=(0, 8))
        self.client_combo = ttk.Combobox(client_area, values=self.client_values, textvariable=self.client_select_var, width=20)
        self.client_combo.pack(side="left", padx=(0, 10))
        self.client_combo.bind("<KeyRelease>", self._filter_clients)
        self.client_combo.bind("<<ComboboxSelected>>", lambda _: self._on_client_selected())

        guest_area = ctk.CTkFrame(info_frame, fg_color="transparent")
        guest_area.grid(row=0, column=1, sticky="ew", pady=(0, 6), padx=(10, 0))
        ctk.CTkLabel(guest_area, text=arparser(tr("Guest:")), font=FONTS["body_bold"], text_color=COLORS["text_secondary"]).pack(side="left", padx=(0, 8))
        ctk.CTkEntry(guest_area, textvariable=self.guest_name_var, placeholder_text=arparser(tr("Name")), width=180, **ENTRY_STYLE).pack(side="left")

        balance_area = ctk.CTkFrame(article_card, fg_color=COLORS["bg_input"], corner_radius=12)
        balance_area.pack(fill="x", padx=8, pady=(0, 6))
        ctk.CTkLabel(balance_area, textvariable=self.client_balance_var, font=FONTS["body_bold"], text_color=COLORS["success"]).pack(side="left", padx=14, pady=8)

        fields = ctk.CTkFrame(article_card, fg_color="transparent")
        fields.pack(fill="both", expand=True, padx=12, pady=(6, 10))

        # Row 1: Category and Product
        row1 = ctk.CTkFrame(fields, fg_color="transparent")
        row1.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(row1, text=arparser(tr("Category:")), font=FONTS["body_bold"], text_color=COLORS["text_secondary"]).pack(side="left", padx=(0, 8))
        self.category_combo = ttk.Combobox(row1, state="readonly", values=self.category_values, textvariable=self.category_var, width=20)
        self.category_combo.pack(side="left", padx=(0, 18))
        self.category_combo.bind("<<ComboboxSelected>>", lambda _: self._on_category_selected())

        ctk.CTkLabel(row1, text=arparser(tr("Product:")), font=FONTS["body_bold"], text_color=COLORS["text_secondary"]).pack(side="left", padx=(6, 8))
        self.product_combo = ttk.Combobox(row1, values=self.product_values, textvariable=self.product_var, width=28)
        self.product_combo.pack(side="left", padx=(0, 18))

        self.product_combo.bind("<KeyRelease>", self._filter_products)
        self.product_combo.bind(
            "<<ComboboxSelected>>",
            lambda _: self._on_product_selected()
        )

        ctk.CTkLabel(row1, text=arparser(tr("Price/m²:")), font=FONTS["body_bold"], text_color=COLORS["text_secondary"]).pack(side="left", padx=(6, 8))
        ctk.CTkEntry(row1, textvariable=self.price_var, width=160, **ENTRY_STYLE).pack(side="left", padx=(0, 12), fill="x", expand=True)

        # Row 2: Dimensions
        row2 = ctk.CTkFrame(fields, fg_color="transparent")
        row2.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(row2, text=arparser(tr("Width (cm):")), font=FONTS["body_bold"], text_color=COLORS["text_secondary"]).pack(side="left", padx=(0, 8))
        self.width_entry = ctk.CTkEntry(row2, textvariable=self.width_var, width=110, **ENTRY_STYLE)
        self.width_entry.pack(side="left", padx=(0, 18))

        ctk.CTkLabel(row2, text=arparser(tr("Length (cm):")), font=FONTS["body_bold"], text_color=COLORS["text_secondary"]).pack(side="left", padx=(6, 8))
        self.length_entry = ctk.CTkEntry(row2, textvariable=self.length_var, width=110, **ENTRY_STYLE)
        self.length_entry.pack(side="left", padx=(0, 18))

        ctk.CTkLabel(row2, text=arparser(tr("Area (m²):")), font=FONTS["body_bold"], text_color=COLORS["text_secondary"]).pack(side="left", padx=(6, 8))
        ctk.CTkLabel(row2, textvariable=self.area_var, width=90, font=FONTS["body_bold"], text_color=COLORS["accent"], fg_color=COLORS["bg_input"], corner_radius=8).pack(side="left", padx=(0, 18))

        ctk.CTkLabel(row2, text=arparser(tr("Qty:")), font=FONTS["body_bold"], text_color=COLORS["text_secondary"]).pack(side="left", padx=(6, 8))
        ctk.CTkEntry(row2, textvariable=self.qty_var, width=80, **ENTRY_STYLE).pack(side="left", padx=(0, 12))

        ctk.CTkLabel(row2, text=arparser(tr("Unit: ")), font=FONTS["body_bold"], text_color=COLORS["text_secondary"]).pack(side="left", padx=(0, 8))
        self.unit_entry = ctk.CTkEntry(row2, textvariable=self.unit_var, width=100, **ENTRY_STYLE)
        self.unit_entry.pack(side="left", padx=(0, 12))

        ctk.CTkLabel(row2, text=arparser(tr("Type: ")), font=FONTS["body_bold"], text_color=COLORS["text_secondary"]).pack(side="left", padx=(0, 8))
        ctk.CTkOptionMenu(
            row2,
            variable=self.dv_type_var,
            values=("Simple", "Double"),
            width=110,
            height=28,
            fg_color=COLORS["accent"],
            button_color=COLORS["accent_hover"],
            button_hover_color=COLORS["accent_light"],
            text_color=COLORS["bg_darkest"],
            font=FONTS["body"],
            corner_radius=8,
        ).pack(side="left", padx=(0, 18))

        ctk.CTkLabel(row2, text=arparser(tr("Total: ")), font=FONTS["body_bold"], text_color=COLORS["text_secondary"]).pack(side="left", padx=(0, 8))
        ctk.CTkEntry(
            row2,
            textvariable=self.line_total_var,
            width=160,
            font=FONTS["body_bold"],
            fg_color=COLORS["bg_input"],
            corner_radius=8,
            state="disabled",
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            row2, text="➕ " + arparser(tr("Ajouter")),
            width=120, height=34,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            font=FONTS["body_bold"],
            corner_radius=10,
            command=self._add_item,
        ).pack(side="left", padx=(0, 12))

        spacer_row2 = ctk.CTkFrame(row2, fg_color="transparent")
        spacer_row2.pack(side="left", fill="x", expand=True)


    def _build_body(self):
        body = ctk.CTkFrame(self.frame, fg_color="transparent")
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=3)
        body.columnconfigure(1, weight=1)
        # reserve a fixed area for the product/details container so it is always visible
        body.rowconfigure(0, weight=0, minsize=280)
        # cart and summary share remaining space
        body.rowconfigure(1, weight=1)
        body.rowconfigure(2, weight=0)

        # Top full-width product details container
        top_full = ctk.CTkFrame(body, fg_color="transparent")
        top_full.grid(row=0, column=0, columnspan=2, sticky="nsew", padx=(0, 0), pady=(0, 6))
        top_full.columnconfigure(0, weight=1)
        # Fix the visible height so product details remain shown and push other containers down
        try:
            top_full.configure(height=280)
            top_full.grid_propagate(False)
        except Exception:
            pass
        # Build product details in the full-width container
        self._build_product_row(parent=top_full)

        # CART TABLE
        table_card = ctk.CTkFrame(
            body, fg_color=COLORS["bg_card"], corner_radius=12,
            border_width=2, border_color=COLORS["border"],
        )
        table_card.grid(row=1, column=0, sticky="nsew", padx=(0, 8), pady=(0, 6))

        # Cart header
        cart_header = ctk.CTkFrame(table_card, fg_color="transparent")
        cart_header.pack(fill="x", padx=12, pady=(12, 8))
        ctk.CTkLabel(cart_header, text="🛒 " + arparser(tr("Cart Items")), font=FONTS["heading_md"], text_color=COLORS["accent"]).pack(anchor="w")

        # Reordered columns: move Price/m² between Unit and Total for clarity
        self.cart_tree = ttk.Treeview(
            table_card,
            columns=("Designation", "Area", "Qty", "UNT", "DV", "Price", "Total"),
            show="headings",
            style="Dark.Treeview",
            height=12,
        )

        self.cart_tree.heading("Designation", text=arparser(tr("Designation")))
        self.cart_tree.heading("Area", text=arparser(tr("Area")))
        self.cart_tree.heading("Qty", text=arparser(tr("Qty")))
        self.cart_tree.heading("UNT", text=arparser(tr("Unit")))
        self.cart_tree.heading("DV", text="SV / DV")
        self.cart_tree.heading("Price", text=arparser(tr("Price/m²")))
        self.cart_tree.heading("Total", text=arparser(tr("Total")))

        self.cart_tree.column("Designation", width=220, minwidth=140)
        self.cart_tree.column("Area", width=80, anchor="center")
        self.cart_tree.column("Qty", width=60, anchor="center")
        self.cart_tree.column("UNT", width=80, anchor="center")
        self.cart_tree.column("DV", width=50, anchor="center")
        self.cart_tree.column("Price", width=90, anchor="center")
        self.cart_tree.column("Total", width=110, anchor="e")

        scrollbar = ttk.Scrollbar(table_card, orient="vertical", command=self.cart_tree.yview)
        self.cart_tree.configure(yscrollcommand=scrollbar.set)
        self.cart_tree.pack(side="left", fill="both", expand=True, padx=(12, 0), pady=(0, 12))
        scrollbar.pack(side="right", fill="y", pady=12, padx=(0, 8))

        action_frame = ctk.CTkFrame(body, fg_color="transparent")
        action_frame.grid(row=2, column=0, sticky="ew", padx=(0, 8), pady=(6, 0))
        self.delete_cart_item_btn = ctk.CTkButton(
            action_frame,
            text="🗑️ " + arparser(tr("Delete Selected")),
            width=150,
            height=28,
            fg_color=COLORS["warning"],
            hover_color=COLORS["accent_hover"],
            font=FONTS["body_bold"],
            corner_radius=8,
            command=self._delete_selected_cart_item,
            state="disabled",
        )
        self.delete_cart_item_btn.pack(side="left", padx=(0, 8))

        self.edit_cart_item_btn = ctk.CTkButton(
            action_frame,
            text="✏️ " + arparser(tr("Apply Changes")),
            width=170,
            height=28,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            font=FONTS["body_bold"],
            corner_radius=8,
            command=self._apply_cart_item_changes,
            state="disabled",
        )
        self.edit_cart_item_btn.pack(side="left", padx=(0, 8), pady=(6, 0))
        # Inline item total editor (for selected cart row)
        item_total_row = ctk.CTkFrame(action_frame, fg_color="transparent")
        item_total_row.pack(side="left", pady=(8, 0))
        ctk.CTkLabel(item_total_row, text=arparser(tr("Item Total:")), font=FONTS["body"], text_color=COLORS["text_secondary"]).pack(side="left", padx=(0, 8))
        self.item_total_entry = ctk.CTkEntry(item_total_row, textvariable=self.selected_item_total_var, width=120, **ENTRY_STYLE)
        self.item_total_entry.pack(side="left")
        self.apply_item_total_btn = ctk.CTkButton(item_total_row, text=arparser(tr("Apply Item Total")), width=150, height=28, fg_color=COLORS["accent"], hover_color=COLORS["accent_hover"], font=FONTS["body_bold"], corner_radius=8, command=self._apply_selected_item_total, state="disabled")
        self.apply_item_total_btn.pack(side="left", padx=(8, 0))
        self.cart_tree.bind("<<TreeviewSelect>>", lambda *_: self._on_cart_item_selected())

        # SUMMARY PANEL
        summary_card = ctk.CTkFrame(
            body, fg_color=COLORS["bg_card"], corner_radius=12,
            border_width=2, border_color=COLORS["accent"],
        )
        summary_card.grid(row=1, column=1, sticky="nsew", pady=(0, 6))
        summary_card.pack_propagate(False)

        # Summary header
        ctk.CTkLabel(
            summary_card, text="📊 " + arparser(tr("Order Summary")),
            font=FONTS["heading"], text_color=COLORS["accent"],
        ).pack(anchor="n", pady=(16, 12))

        total_row = ctk.CTkFrame(summary_card, fg_color="transparent")
        total_row.pack(anchor="n", pady=(0, 20))
        ctk.CTkLabel(
            total_row, text=arparser(tr("Total:")),
            font=FONTS["body_bold"], text_color=COLORS["text_secondary"],
        ).pack(side="left", padx=(0, 8))
        self.total_entry = ctk.CTkEntry(
            total_row,
            textvariable=self.total_var,
            width=180,
            font=FONTS["heading_xl"],
            fg_color=COLORS["bg_input"],
            corner_radius=8,
        )
        self.total_entry.pack(side="left")
        self.total_entry.bind("<KeyRelease>", lambda *_: self._set_total_override())

        # Stats section
        stats_frame = ctk.CTkFrame(summary_card, fg_color=COLORS["bg_card_hover"], corner_radius=8)
        stats_frame.pack(fill="x", padx=14, pady=(0, 16))
        self.lines_count_label = ctk.CTkLabel(stats_frame, text=arparser(tr("Items: 0")), text_color=COLORS["text_secondary"], font=FONTS["body"])
        self.lines_count_label.pack(anchor="w", padx=12, pady=(8, 4))
        self.units_count_label = ctk.CTkLabel(stats_frame, text=arparser(tr("Units: 0")), text_color=COLORS["text_secondary"], font=FONTS["body"])
        self.units_count_label.pack(anchor="w", padx=12, pady=(0, 8))

        # Payment section
        pay_card = ctk.CTkFrame(summary_card, fg_color=COLORS["bg_input"], corner_radius=10)
        pay_card.pack(fill="x", padx=14, pady=(0, 14))

        ctk.CTkLabel(pay_card, text="💳 " + arparser(tr("Payment")), font=FONTS["body_bold"], text_color=COLORS["accent"]).pack(anchor="w", padx=12, pady=(12, 8))
        # Payment type is always cash; no selector needed.
        def _build_payment_row(label_text, var, width=140):
            row = ctk.CTkFrame(pay_card, fg_color="transparent")
            row.pack(fill="x", padx=12, pady=(0, 10))
            ctk.CTkLabel(row, text=arparser(tr(label_text)), font=FONTS["body"], text_color=COLORS["text_secondary"]).pack(side="left")
            ctk.CTkEntry(row, textvariable=var, width=width, **ENTRY_STYLE).pack(side="right")
            return row

        _build_payment_row("Paid", self.paid_var)
        _build_payment_row("Remise", self.remise_var)

        self.balance_label = ctk.CTkLabel(pay_card, text=arparser(tr("Balance: 0 DZD")), font=FONTS["body_bold"], text_color=COLORS["success"])
        self.balance_label.pack(anchor="w", padx=12, pady=(0, 8))
        self.due_label = ctk.CTkLabel(pay_card, text=arparser(tr("Due: 0 DZD")), font=FONTS["body_bold"], text_color=COLORS["warning"])
        self.due_label.pack(anchor="w", padx=12, pady=(0, 12))

        # Action buttons
        btn_frame = ctk.CTkFrame(summary_card, fg_color="transparent")
        btn_frame.pack(fill="x", padx=14, pady=(0, 14))

        ctk.CTkButton(
            btn_frame, text="✅ " + arparser(tr("Save Sale")), width=160, height=44,
            fg_color=COLORS["success"],
            hover_color=COLORS["accent"],
            font=FONTS["button"],
            corner_radius=10,
            command=self._save_sale
        ).pack(fill="x", pady=(0, 10))
        
        ctk.CTkButton(
            btn_frame, text="🔄 " + arparser(tr("New Sale")), width=160, height=40,
            fg_color=COLORS["bg_card_hover"],
            hover_color=COLORS["border_light"],
            text_color=COLORS["text_secondary"],
            font=FONTS["button"],
            corner_radius=10,
            command=self._new_sale
        ).pack(fill="x")

        ctk.CTkButton(
            btn_frame, text="🖨 " + arparser(tr("Print Receipt")), width=160, height=36,
            fg_color=COLORS["bg_card_hover"],
            hover_color=COLORS["border_light"],
            text_color=COLORS["text_secondary"],
            font=FONTS["button"],
            corner_radius=10,
            command=self._print_receipt
        ).pack(fill="x", pady=(8, 0))

        self.paid_var.trace_add("write", lambda *_: self._update_totals())
        self.remise_var.trace_add("write", lambda *_: self._update_totals())
        self.total_var.trace_add("write", lambda *_: self._update_totals())

    # ─── Helpers ───
    def _bind_calculation_traces(self):
        for var in (self.width_var, self.length_var, self.qty_var, self.price_var):
            var.trace_add("write", lambda *_: self._update_line_preview())

    def _apply_dimension_rules(self):
        category = (self.category_var.get() or "").strip().lower()

        if category == "baguette":
            self.width_var.set("100")
            self.width_entry.configure(state="disabled")
            self.length_entry.configure(state="normal")
        elif category == "motif":
            self.width_var.set("100")
            self.length_var.set("100")
            self.width_entry.configure(state="disabled")
            self.length_entry.configure(state="disabled")
        else:
            self.width_entry.configure(state="normal")
            self.length_entry.configure(state="normal")

        self.unit_entry.configure(state="disabled")
        self._update_line_preview()

    def _update_clock(self):
        now = datetime.now()
        if hasattr(self, "date_label") and self.date_label:
            try:
                self.date_label.configure(text=now.strftime("%Y-%m-%d"))
            except Exception:
                pass
        if hasattr(self, "time_label") and self.time_label:
            try:
                self.time_label.configure(text=now.strftime("%H:%M:%S"))
            except Exception:
                pass
        self.frame.after(1000, self._update_clock)

    
    def _filter_clients(self, event):
        typed = event.widget.get().strip().lower()

        if typed:
            values = [
                client
                for client in self.client_values
                if typed in client.lower()
            ]
        else:
            values = self.client_values

        event.widget.configure(values=values)

    def _on_client_selected(self):
        selected = self.client_select_var.get().strip()
        client = self.client_map.get(selected)

        if not client and selected:
            lower_selected = selected.lower()
            exact_matches = [c for label, c in self.client_map.items() if label.lower() == lower_selected]
            if exact_matches:
                client = exact_matches[0]
            else:
                partial_matches = [c for label, c in self.client_map.items() if lower_selected in label.lower()]
                if len(partial_matches) == 1:
                    client = partial_matches[0]

        if client:
            self.client_select_var.set(client.get("name", ""))
            self.client_name_var.set(client.get("name", ""))
            balance = ClientController.get_client_balance(str(client.get("_id")))
            self.client_balance_var.set(arparser(tr("Client owes: {} DZD")).format(int(balance)))
        elif selected == "Walk-in" or not selected:
            self.client_select_var.set("Walk-in")
            self.client_name_var.set("")
            self.client_balance_var.set(arparser(tr("Client owes: 0 DZD")))
        else:
            # Keep typed client names in the dropdown for cases where the user is entering a guest.
            self.client_name_var.set(selected)
            self.client_balance_var.set(arparser(tr("Client owes: 0 DZD")))

        self._update_totals()
        self.client_combo["values"] = self.client_values

    
    def _filter_products(self, event):
        typed = event.widget.get().lower()
        selected_category = self.category_var.get()

        values = [
            p.get("name", "")
            for p in self.products
            if p.get("category") == selected_category
        ]

        if typed:
            values = [
                name
                for name in values
                if typed in name.lower()
            ]

        event.widget.configure(values=values)

    def _on_product_selected(self):
        selected = self.product_var.get()
        product = self.product_map.get(selected)
        if not product:
            return
        self.price_var.set(f"{float(product.get('price', 0)):.2f}")
        self._update_line_preview()
        self._on_category_selected()

    def _on_category_selected(self):
        selected_cat = self.category_var.get()

        values = [
            p.get("name", "")
            for p in self.products
            if p.get("category") == selected_cat
        ]

        self.product_combo.configure(values=values)
        self._apply_dimension_rules()

    def _update_line_preview(self):
        try:
            width = float(self.width_var.get() or 0)
        except ValueError:
            width = 0.0
        try:
            length = float(self.length_var.get() or 0)
        except ValueError:
            length = 0.0
        try:
            price = float(self.price_var.get() or 0)
        except ValueError:
            price = 0.0
        try:
            qty = int(self.qty_var.get() or 0)
        except ValueError:
            qty = 0

        # Treat length and width as cm in all inputs; calculate area in m².
        area = max(0.0, width * length * 1e-4)
        self.area_var.set(f"{area:.2f}")
        unit_value = max(0.0, area * qty)
        self.unit_var.set(f"{unit_value:.2f}")
        line_total = max(0.0, price * area * qty)
        self.line_total_var.set(f"{line_total:.2f} DZD")

    # ─── Cart operations ───
    def _add_item(self):
        selected = self.product_var.get()
        if not selected or selected not in self.product_map:
            error(arparser(tr("Please select a product from the list")))
            return

        product = self.product_map[selected]
        try:
            price = float(self.price_var.get())
            width = float(self.width_var.get())
            length = float(self.length_var.get())
            qty = int(self.qty_var.get())
            unit_count = float(self.unit_var.get())
        except ValueError:
            error(arparser(tr("Please enter valid numbers")))
            return

        # Treat inputs as cm and compute area in m².
        if price < 0 or width <= 0 or length <= 0 or qty <= 0 or unit_count <= 0:
            error(arparser(tr("Please enter valid values")))
            return
        available = product.get("quantity", 0)
        if unit_count > available:
            error(arparser(tr("Not available — only {} in stock!")).format(available))
            return

        dv_type = (self.dv_type_var.get() or "Simple").strip()
        dv_label = {"Simple": "SV", "Double": "DV"}.get(dv_type, "SV")
        area = width * length * 1e-4
        line_total = round(price * area * qty, 2)
        cart_key = f"{product['_id']}::{width}::{length}::{price}::{dv_label}"

        for item in self.cart:
            if item["cart_key"] == cart_key:
                if self.total_override:
                    try:
                        current_override_total = float(self.total_var.get() or 0)
                    except ValueError:
                        current_override_total = 0.0
                    self.total_var.set(f"{current_override_total + line_total:.2f}")
                item["qty"] += qty
                item["unit"] = round(item["area"] * item["qty"], 2)
                item["total"] = round(item["price"] * item["area"] * item["qty"], 2)
                self._refresh_cart()
                # reset inputs to defaults after merging into existing cart row
                self.product_var.set("")
                self.price_var.set("0.00")
                self.width_var.set("100")
                self.length_var.set("100")
                self.area_var.set("1.00")
                self.unit_var.set("1.00")
                self.dv_type_var.set("Simple")
                self.qty_var.set("1")
                self.line_total_var.set("0.00 DZD")
                return

        if self.total_override:
            try:
                current_override_total = float(self.total_var.get() or 0)
            except ValueError:
                current_override_total = 0.0
            self.total_var.set(f"{current_override_total + line_total:.2f}")

        self.cart.append({
            "_id": product["_id"],
            "name": product.get("name", ""),
            "price": price,
            "area": area,
            "qty": qty,
            "unit": unit_count,
            "dv": dv_label,
            "total": line_total,
            "length": length,
            "width": width,
            "cart_key": cart_key,
        })
        self._refresh_cart()
        # reset inputs to defaults after adding an item
        self.product_var.set("")
        self.price_var.set("0.00")
        self.width_var.set("100")
        self.length_var.set("100")
        self.area_var.set("1.00")
        self.unit_var.set("1.00")
        self.dv_type_var.set("Simple")
        self.qty_var.set("1")
        self.line_total_var.set("0.00 DZD")

    def _refresh_cart(self):
        self.cart_tree.delete(*self.cart_tree.get_children())
        total = 0
        total_units = 0.0

        if self.editing_cart_index is not None and self.editing_cart_index >= len(self.cart):
            self.editing_cart_index = None

        for idx, item in enumerate(self.cart):
            # represent area in the cart as "length  *  width" (cm) per user request
            length = item.get("length", "")
            width = item.get("width", "")
            area_display = f"{length}  *  {width}"

            self.cart_tree.insert(
                "", "end", iid=str(idx),
                values=(
                    item.get("name", ""),
                    area_display,
                    item.get("qty", ""),
                    f"{item.get('unit', 0):.2f}",
                    item.get("dv", ""),
                    f"{item.get('price', 0):.2f}",
                    f"{item.get('total', 0):.2f}",
                ),
            )
            total += item.get("total", 0)
            # sum exact unit values (may be fractional) instead of integer qty
            try:
                total_units += float(item.get("unit", 0))
            except Exception:
                total_units += 0.0

        base_total = total
        if not self.total_override:
            self.total_var.set(f"{base_total:.2f}")
        self.lines_count_label.configure(text=arparser(tr("Items: {}")).format(len(self.cart)))
        self.units_count_label.configure(text=arparser(tr("Units: {}")).format(f"{total_units:.2f}"))
        self._update_cart_action_buttons()
        self._update_totals()

    def _update_cart_action_buttons(self):
        selected = self.cart_tree.selection()
        has_selection = bool(selected)
        self.delete_cart_item_btn.configure(state="normal" if has_selection else "disabled")
        self.edit_cart_item_btn.configure(state="normal" if has_selection else "disabled")
        # enable/disable item total apply button as well
        try:
            self.apply_item_total_btn.configure(state="normal" if has_selection else "disabled")
        except Exception:
            pass

    def _on_cart_item_selected(self):
        selected = self.cart_tree.selection()
        if not selected:
            self.editing_cart_index = None
            self._update_cart_action_buttons()
            return

        try:
            index = int(selected[0])
        except (TypeError, ValueError):
            self.editing_cart_index = None
            self._update_cart_action_buttons()
            return

        if index < 0 or index >= len(self.cart):
            self.editing_cart_index = None
            self._update_cart_action_buttons()
            return

        self.editing_cart_index = index
        self._load_selected_cart_item(index)
        self._update_cart_action_buttons()

    def _load_selected_cart_item(self, index):
        item = self.cart[index]
        self.product_var.set(item.get("name", ""))
        self.price_var.set(f"{float(item.get('price', 0)):.2f}")
        self.width_var.set(str(item.get("width", "100")))
        self.length_var.set(str(item.get("length", "100")))
        self.qty_var.set(str(item.get("qty", 1)))
        self.dv_type_var.set("Simple" if item.get("dv", "SV") == "SV" else "Double")
        self._update_line_preview()
        # populate the inline item total editor
        try:
            self.selected_item_total_var.set(f"{float(item.get('total', 0)):.2f}")
        except Exception:
            self.selected_item_total_var.set("0.00")

    def _delete_selected_cart_item(self):
        selected = self.cart_tree.selection()
        if not selected:
            error(arparser(tr("Please select an item from the cart first")))
            return

        try:
            index = int(selected[0])
        except (TypeError, ValueError):
            error(arparser(tr("Please select a valid cart item")))
            return

        if 0 <= index < len(self.cart):
            del self.cart[index]
            self._refresh_cart()
            success(arparser(tr("Item removed from cart")))
        else:
            error(arparser(tr("Please select a valid cart item")))

    def _apply_cart_item_changes(self):
        if self.editing_cart_index is None:
            error(arparser(tr("Please select a cart item to update")))
            return

        selected = self.product_var.get()
        if not selected or selected not in self.product_map:
            error(arparser(tr("Please select a valid product from the list")))
            return

        product = self.product_map[selected]
        try:
            price = float(self.price_var.get())
            width = float(self.width_var.get())
            length = float(self.length_var.get())
            qty = int(self.qty_var.get())
            unit_count = float(self.unit_var.get())
        except ValueError:
            error(arparser(tr("Please enter valid numbers")))
            return

        if price < 0 or width <= 0 or length <= 0 or qty <= 0 or unit_count <= 0:
            error(arparser(tr("Please enter valid values")))
            return

        current_item = self.cart[self.editing_cart_index]
        available = product.get("quantity", 0)
        max_allowed = available + current_item.get("unit", 0)
        if unit_count > max_allowed:
            error(arparser(tr("Not available — only {} in stock!" )).format(int(max_allowed)))
            return

        dv_type = (self.dv_type_var.get() or "Simple").strip()
        dv_label = {"Simple": "SV", "Double": "DV"}.get(dv_type, "SV")
        area = width * length * 1e-4
        total = round(price * area * qty, 2)
        cart_key = f"{product['_id']}::{width}::{length}::{price}::{dv_label}"

        unit_count = round(area * qty, 2)
        current_item.update({
            "_id": product["_id"],
            "name": product.get("name", ""),
            "price": price,
            "area": area,
            "qty": qty,
            "unit": unit_count,
            "dv": dv_label,
            "total": total,
            "length": length,
            "width": width,
            "cart_key": cart_key,
        })

        # merge duplicate cart entry if same key exists elsewhere
        for idx, item in enumerate(self.cart):
            if idx != self.editing_cart_index and item.get("cart_key") == cart_key:
                current_item["qty"] += item.get("qty", 0)
                current_item["unit"] = round(current_item["area"] * current_item["qty"], 2)
                current_item["total"] = round(current_item["price"] * current_item["area"] * current_item["qty"], 2)
                del self.cart[idx]
                if idx < self.editing_cart_index:
                    self.editing_cart_index -= 1
                break

        self._refresh_cart()
        success(arparser(tr("✅ Cart item updated")))
        self.editing_cart_index = None
        self._update_cart_action_buttons()

    def _apply_selected_item_total(self):
        """Apply a manual total for the currently selected cart item."""
        if self.editing_cart_index is None:
            error(arparser(tr("Please select a cart item to update")))
            return

        try:
            value = float(self.selected_item_total_var.get())
        except ValueError:
            error(arparser(tr("Please enter a valid amount")))
            return

        if value < 0:
            error(arparser(tr("Please enter a non-negative amount")))
            return

        # Set the manual total on the cart item and refresh totals.
        self.cart[self.editing_cart_index]["total"] = round(value, 2)
        # After manual per-item edits, let the global total derive from cart totals
        self.total_override = False
        self._refresh_cart()
        success(arparser(tr("✅ Item total updated")))

    def _new_sale(self):
        self.cart.clear()
        self.product_var.set("")
        self.price_var.set("0.00")
        self._apply_dimension_rules()
        self.total_var.set("0.00")
        self.remise_var.set("0.00")
        self.paid_var.set("0.00")
        self.lines_count_label.configure(text=arparser(tr("Items: 0")))
        self.units_count_label.configure(text=arparser(tr("Units: 0")))
        self.balance_label.configure(text=arparser(tr("Balance: 0.00 DZD")))
        self.due_label.configure(text=arparser(tr("Due: 0.00 DZD")))
        self.cart_tree.delete(*self.cart_tree.get_children())
        self.width_var.set("100")
        self.length_var.set("100")
        self.unit_var.set("1.00")
        self.qty_var.set("1")
        self.client_select_var.set("Walk-in")
        self.client_name_var.set("")
        self.dv_type_var.set("Simple")
        self.total_var.set("0.00")
        self.total_override = False
        self._refresh_cart()

    def load_cart_from_sale(self, sale):
        """Load an existing sale into the sales cart as if the user re-added it."""
        if not sale:
            return

        self._new_sale()
        self.client_select_var.set(sale.get("customer_name") or "Walk-in")
        self.guest_name_var.set(sale.get("customer_name") or "")

        for item in sale.get("items", []):
            try:
                qty = int(item.get("qty", item.get("quantity", 1)))
            except Exception:
                qty = 1
            price = float(item.get("price", item.get("unit_price", 0) or 0))
            length = float(item.get("length", 100) or 100)
            width = float(item.get("width", 100) or 100)
            area = float(item.get("unit", item.get("qty", 1))) / max(1, qty) if qty else 0
            line_total = float(item.get("total", 0) or item.get("line_total", 0) or 0)
            dv = item.get("dv", "SV")
            cart_key = f"{item.get('_id')}::{length}::{width}::{price}::{dv}"

            self.cart.append({
                "_id": item.get("_id"),
                "name": item.get("name", ""),
                "price": price,
                "area": area,
                "qty": qty,
                "unit": float(item.get("unit", qty)),
                "dv": dv,
                "total": line_total,
                "length": length,
                "width": width,
                "cart_key": cart_key,
            })

        self._refresh_cart()

    # ─── Totals & payment helpers ───
    def _set_total_override(self):
        self.total_override = True
        self._update_totals()

    def _get_summary_total(self):
        try:
            return max(0.0, float(self.total_var.get() or 0))
        except ValueError:
            return max(0.0, sum(item.get("total", 0) for item in self.cart))

    def _get_remise_amount(self):
        try:
            return max(0.0, float(self.remise_var.get() or 0))
        except ValueError:
            return 0.0

    def _update_totals(self):
        paid = 0.0

        try:
            paid = float(self.paid_var.get() or 0)
        except ValueError:
            paid = 0.0

        effective_total = max(0.0, self._get_summary_total() - self._get_remise_amount())
        self.balance_label.configure(text=arparser(tr("Balance: {} DZD")).format(f"{max(0, paid - effective_total):.2f}"))
        self.due_label.configure(text=arparser(tr("Due: {} DZD")).format(f"{max(0.0, effective_total - paid):.2f}"))

        selected = self.client_select_var.get()
        client = self.client_map.get(selected)
        if client:
            balance = ClientController.get_client_balance(str(client.get("_id")))
            self.client_balance_var.set(arparser(tr("Client owes: {} DZD")).format(int(balance)))
        else:
            self.client_balance_var.set(arparser(tr("Client owes: 0 DZD")))

    def _process_cart(self, is_quote=False):
        if not self.cart:
            error(arparser(tr("Cart is empty!")))
            return False, None

        # Validate stock before processing
        for item in self.cart:
            product = ProductModel.get_product_by_id(str(item["_id"]))
            if product:
                available = product.get("quantity", 0)
                unit_required = item.get("unit", item.get("qty", 1))
                if unit_required > available:
                    error(arparser(tr("Insufficient stock for {} — only {} available!")).format(item.get("name", "Product"), available))
                    return False, None

        customer = self.client_map.get(self.client_select_var.get())
        selected_guest_name = self.guest_name_var.get().strip()
        customer_name = None
        customer_id = None

        if customer and customer.get("_id") is not None:
            customer_name = customer.get("name")
            customer_id = str(customer.get("_id"))
        elif selected_guest_name:
            # If guest name matches an existing client, link the sale to that client.
            existing_client = next(
                (c for label, c in self.client_map.items() if c and c.get("name") == selected_guest_name),
                None,
            )
            if existing_client and existing_client.get("_id") is not None:
                customer_name = existing_client.get("name")
                customer_id = str(existing_client.get("_id"))
            else:
                customer_name = selected_guest_name

        gross_total = max(0.0, self._get_summary_total())
        gross_total = round(gross_total, 2)
        remise_amount = self._get_remise_amount()
        paid = 0.0
        try:
            paid = float(self.paid_var.get() or 0)
        except ValueError:
            paid = 0.0

        effective_total = max(0.0, gross_total - remise_amount)
        due_amount = max(0.0, effective_total - paid)

        if not is_quote and not customer_id:
            # Walk-in or non-client purchases require full payment.
            if paid < effective_total:
                error(arparser(tr("Not enough cash! Need {} DZD")).format(int(effective_total)))
                return False, None

        # Handle overpayment: offer to give change or keep as store/client credit
        allow_overpay = False
        if paid > effective_total:
            change = paid - effective_total
            # Ask user: give change to client? Yes => give change (do not record overpay)
            # No => keep in store / client account (record negative due)
            msg = arparser(tr("Change: {} DZD. Give change to client?\nYes = give change, No = keep in store/client account")).format(f"{change:.2f}")
            give_change = confirm(msg)
            if give_change:
                # reduce recorded paid to effective_total
                paid = effective_total
                allow_overpay = False
            else:
                allow_overpay = True

        result = SaleController.process_sale(
            self.cart,
            total=gross_total,
            payment_type=self.payment_type.get().lower(),
            customer_id=customer_id,
            customer_name=customer_name,
            customer_phone=None,
            discount=remise_amount,
            paid_amount=paid,
            is_quote=is_quote,
            allow_overpay=allow_overpay,
        )

        if result[2] is None:
            return False, None

        self.products = ProductController.get_products()
        self.paid_var.set("0.00")
        self.remise_var.set("0.00")
        self.total_var.set("0.00")
        self.total_override = False
        self._update_totals()

        # Calculate and show change if applicable
        return True, result[2]

    def _open_path(self, path):
        if hasattr(os, "startfile"):
            os.startfile(path)
            return

        if sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])

    def _print_receipt(self):
        """Open the most recent receipt PDF in the receipts folder (or open folder)."""
        receipts_dir = os.path.join(os.getcwd(), "receipts")
        if not os.path.isdir(receipts_dir):
            error(arparser(tr("No receipts folder found")))
            return

        files = [os.path.join(receipts_dir, f) for f in os.listdir(receipts_dir) if os.path.isfile(os.path.join(receipts_dir, f))]
        if not files:
            # open folder even if empty
            try:
                self._open_path(receipts_dir)
                success(arparser(tr("Receipts folder opened")))
            except Exception:
                error(arparser(tr("Unable to open receipts folder")))
            return

        latest = max(files, key=os.path.getmtime)
        try:
            self._open_path(latest)
        except Exception as e:
            error(arparser(f"Error opening receipt: {e}"))

    def _save_sale(self):
        success_flag, receipt_path = self._process_cart(is_quote=False)
        if not success_flag or not receipt_path:
            return
        # Receipt is saved by the processing step; printing handled by dedicated button.
        self.cart.clear()
        self.editing_cart_index = None
        self.total_override = False
        self._refresh_cart()

