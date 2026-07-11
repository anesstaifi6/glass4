"""
Receipt View — Sales history table with detail panel.
Uses the SaleController (MVC) instead of direct DB access.
"""

import os
import subprocess
import sys
import customtkinter as ctk
from tkinter import ttk
from controllers.sale_controller import SaleController
from models.product_model import ProductModel
from models.sale_model import SaleModel
from utils.receipt import generate_pdf_receipt
from utils.notifications import success, error, confirm
from views import translations
from views.theme import COLORS, FONTS, ENTRY_STYLE
from views.arparser import arparser
from views.translations import tr 


class ReceiptView:

    def __init__(self, parent):
        self.frame = ctk.CTkFrame(parent, fg_color="transparent")
        self.frame.pack(fill="both", expand=True, padx=25, pady=25)

        # ─── Header ───
        header = ctk.CTkFrame(self.frame, fg_color="transparent")
        header.pack(fill="x", pady=(0, 15))

        ctk.CTkLabel(
            header, text=arparser(tr("🧾  Sales History")),
            font=FONTS["heading_lg"],
            text_color=COLORS["accent"],
        ).pack(side="left")

        # Refresh button
        ctk.CTkButton(
            header, text=arparser(tr("🔄  Refresh")),
            width=100, height=36,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            font=FONTS["body_bold"],
            corner_radius=8,
            command=self._refresh,
        ).pack(side="right")

        # Month filter
        self.month_filter_var = ctk.StringVar()
        self.selected_month = None
        self.buyer_filter_var = ctk.StringVar()

        filter_row = ctk.CTkFrame(self.frame, fg_color="transparent")
        filter_row.pack(fill="x", pady=(0, 15))

        ctk.CTkLabel(
            filter_row,
            text=arparser(tr("Month:")),
            font=FONTS["body_bold"],
            text_color=COLORS["text_primary"],
        ).pack(side="left", padx=(0, 8))

        self.month_menu = ctk.CTkOptionMenu(
            filter_row,
            values=[arparser(tr("All Months"))],
            variable=self.month_filter_var,
            command=self._on_month_selected,
            width=150,
        )
        self.month_menu.pack(side="left", padx=(0, 20))

        ctk.CTkLabel(
            filter_row,
            text=arparser(tr("Buyer:")),
            font=FONTS["body_bold"],
            text_color=COLORS["text_primary"],
        ).pack(side="left", padx=(0, 8))

        self.buyer_search = ctk.CTkEntry(
            filter_row,
            placeholder_text=arparser(tr("Search by name...")),
            textvariable=self.buyer_filter_var,
            width=200,
        )
        self.buyer_search.pack(side="left")
        self.buyer_filter_var.trace_add("write", lambda *_: self._on_buyer_filter_changed())

        # ═══════════════════════════════════
        #  SALES TABLE
        # ═══════════════════════════════════
        table_card = ctk.CTkFrame(
            self.frame, fg_color=COLORS["bg_card"],
            corner_radius=12, border_width=1,
            border_color=COLORS["border"],
        )
        table_card.pack(fill="both", expand=True, pady=(0, 15))

        self.tree = ttk.Treeview(
            table_card,
            columns=("Date", "Buyer", "Items", "Total"),
            show="headings", style="Dark.Treeview",
        )

        self.tree.heading("Date", text=arparser(tr("Date & Time")))
        self.tree.heading("Buyer", text=arparser(tr("Buyer")))
        self.tree.heading("Items", text=arparser(tr("Items")))
        self.tree.heading("Total", text=arparser(tr("Total (DZD)")))

        self.tree.column("Date", width=200, minwidth=160)
        self.tree.column("Buyer", width=150, minwidth=120, anchor="center")
        self.tree.column("Items", width=70, anchor="center")
        self.tree.column("Total", width=120, anchor="center")

        scrollbar = ttk.Scrollbar(
            table_card, orient="vertical",
            command=self.tree.yview,
        )
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side="left", fill="both", expand=True, padx=(10, 0), pady=10)
        scrollbar.pack(side="right", fill="y", pady=10, padx=(0, 6))

        # ═══════════════════════════════════
        #  DETAIL PANEL
        # ═══════════════════════════════════
        self.detail_card = ctk.CTkFrame(
            self.frame, fg_color=COLORS["bg_card"],
            corner_radius=12, border_width=1,
            border_color=COLORS["border"],
        )
        self.detail_card.pack(fill="x")

        ctk.CTkLabel(
            self.detail_card,
            text=arparser(tr("👆  Select a sale to view details")),
            font=FONTS["body"],
            text_color=COLORS["text_muted"],
        ).pack(pady=20)

        # Bind selection
        self.tree.bind("<<TreeviewSelect>>", self._show_detail)

        # Track selected sale for printing
        self.selected_sale = None

        # Load data
        self.sales_data = []
        self.filtered_sales = []
        self._load_sales()

    # ─── Load sales into table (newest first) ───
    def _load_sales(self):
        self.tree.delete(*self.tree.get_children())
        self.sales_data = SaleController.get_sales()
        self._update_month_options()

        self.filtered_sales = self._apply_all_filters(self.sales_data)
        for i, s in enumerate(reversed(self.filtered_sales)):
            items_count = len(s.get("items", []))
            buyer_name = s.get("customer_name") or ""
            self.tree.insert(
                "", "end", iid=str(i),
                values=(
                    s.get("date", "N/A"),
                    buyer_name,
                    items_count,
                    f"{s.get('total', 0):.2f}",
                ),
            )

    def _apply_all_filters(self, sales):
        result = self._filter_sales_by_month(sales)
        result = self._filter_sales_by_buyer(result)
        return result

    def _filter_sales_by_month(self, sales):
        if not self.selected_month:
            return sales

        return [s for s in sales if str(s.get("date", "")).startswith(self.selected_month)]

    def _filter_sales_by_buyer(self, sales):
        search_term = self.buyer_filter_var.get().lower().strip()
        if not search_term:
            return sales

        return [
            s for s in sales
            if search_term in (s.get("customer_name") or "").lower()
        ]

    def _update_month_options(self):
        available_months = sorted({
            str(s.get("date", ""))[:7]
            for s in self.sales_data if s.get("date")
        }, reverse=True)

        options = [arparser(tr("All Months"))] + available_months
        self.month_menu.configure(values=options)

        # Preserve current selection if it still exists.
        current_value = self.month_filter_var.get()
        if current_value not in options:
            self.month_filter_var.set(arparser(tr("All Months")))
            self.selected_month = None

    def _on_month_selected(self, value):
        if value == arparser(tr("All Months")):
            self.selected_month = None
        else:
            self.selected_month = value
        self._load_sales()

    def _on_buyer_filter_changed(self):
        self._load_sales()

    # ─── Refresh ───
    def _refresh(self):
        self._load_sales()

        # Reset detail
        for w in self.detail_card.winfo_children():
            w.destroy()

        ctk.CTkLabel(
            self.detail_card,
            text=arparser(tr("👆  Select a sale to view details")),
            font=FONTS["body"],
            text_color=COLORS["text_muted"],
        ).pack(pady=20)

    # ─── Show sale detail ───
    def _show_detail(self, event=None):
        selected = self.tree.focus()
        if not selected:
            return

        # Reverse index since we display newest first
        idx = len(self.filtered_sales) - 1 - int(selected)
        if idx < 0 or idx >= len(self.filtered_sales):
            return

        sale = self.filtered_sales[idx]
        self.selected_sale = sale

        # Clear detail panel
        for w in self.detail_card.winfo_children():
            w.destroy()

        # Header
        buyer_info = ""
        if sale.get("customer_name"):
            buyer_info = f" — {tr('Buyer')}: {sale.get('customer_name')}"
        detail_title = arparser(tr("📋  Sale Details  —  ")) + str(sale.get('date', '')) + buyer_info
        ctk.CTkLabel(
            self.detail_card,
            text=detail_title,
            font=FONTS["heading_sm"],
            text_color=COLORS["text_primary"],
        ).pack(anchor="w", padx=18, pady=(14, 10))

        # Items list
        items = sale.get("items", [])
        if items:
            items_frame = ctk.CTkFrame(self.detail_card, fg_color="transparent")
            items_frame.pack(fill="x", padx=18)

            for item in items:
                qty = item.get("qty", item.get("quantity", 1))
                unit_price = item.get("unit_price", item.get("price", 0))
                line_total = item.get("line_total", item.get("total", unit_price * qty))
                text = arparser(
                    f"•  {item.get('name', 'Unknown')}"
                    f"   ×{qty}"
                    f"   @ {unit_price:.2f}"
                    f"   = {line_total:.2f} DZD"
                )
                ctk.CTkLabel(
                    items_frame, text=text,
                    font=FONTS["body"],
                    text_color=COLORS["text_secondary"],
                ).pack(anchor="w", pady=1)
        else:
            ctk.CTkLabel(
                self.detail_card, text=arparser(tr("No item details available")),
                font=FONTS["body"],
                text_color=COLORS["text_muted"],
            ).pack(anchor="w", padx=18)

        # Total + Print row
        bottom_row = ctk.CTkFrame(self.detail_card, fg_color="transparent")
        bottom_row.pack(fill="x", padx=18, pady=(12, 16))

        ctk.CTkLabel(
            bottom_row,
            text=arparser(f"{tr('Total: ')} {sale.get('total', 0):.2f} DZD"),
            font=FONTS["heading_sm"],
            text_color=COLORS["success"],
        ).pack(side="left")

        ctk.CTkButton(
            bottom_row, text=arparser(tr("✏️  Edit Sale")),
            width=120, height=36,
            fg_color=COLORS["warning"],
            hover_color=COLORS["accent_hover"],
            font=FONTS["body_bold"],
            corner_radius=8,
            command=self._open_edit_dialog,
        ).pack(side="right", padx=(0, 10))

        ctk.CTkButton(
            bottom_row, text=arparser(tr("🖨  Print Receipt")),
            width=140, height=36,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            font=FONTS["body_bold"],
            corner_radius=8,
            command=self._print_receipt,
        ).pack(side="right")

    # ─── Open edit dialog for the selected sale ───
    def _open_edit_dialog(self):
        if not self.selected_sale:
            error(arparser(tr("No sale selected")))
            return

        # Reverse the sale immediately: remove it from DB, restore stock, and update dashboard metrics.
        self._reverse_sale(self.selected_sale)

        dashboard = None
        parent = self.frame.master
        while parent is not None:
            if hasattr(parent, "_load_view") and hasattr(parent, "current_view"):
                dashboard = parent
                break
            parent = getattr(parent, "master", None)

        if dashboard is None:
            error(arparser(tr("Unable to navigate to sales page")))
            return

        if dashboard.current_view == "dashboard":
            dashboard._load_view("dashboard")
        else:
            dashboard.dashboard_refresh_pending = True

        sales_view = dashboard._load_view("sales")
        if hasattr(sales_view, "load_cart_from_sale"):
            sales_view.load_cart_from_sale(self.selected_sale)
        else:
            error(arparser(tr("Unable to preload sale into cart")))

    def _save_sale_edit(self, edit_window):
        """Save edited sale by reversing old and creating new one."""
        if not self.selected_sale:
            error(arparser(tr("No sale selected")))
            return

        try:
            from bson import ObjectId
            
            # Calculate old benefits and units per product to reverse metrics correctly
            old_benefits_by_product = {}
            old_units_by_product = {}
            for item in self.selected_sale.get("items", []):
                product_id = item.get("_id")
                old_benefit = float(item.get("benefit_total", 0) or 0)
                old_unit = float(item.get("unit", item.get("qty", 0) or 0))
                old_benefits_by_product[product_id] = old_benefits_by_product.get(product_id, 0.0) + old_benefit
                old_units_by_product[product_id] = old_units_by_product.get(product_id, 0.0) + old_unit

            # Collect edited items with proper benefit calculations
            edited_items = []
            new_benefits_by_product = {}
            new_units_by_product = {}
            
            for data in self.edit_items_data:
                orig_item = data["original_item"]
                qty = int(data["qty_var"].get() or 1)
                price = float(data["price_var"].get() or 0.0)
                
                # Get buying price from original item or product
                buying_price = orig_item.get("buying_price", 0)
                if not buying_price:
                    product = ProductModel.get_product_by_id(str(orig_item.get("_id", "")))
                    if product:
                        buying_price = float(product.get("buying_price", 0) or 0)
                
                benefit_per_unit = max(0.0, price - float(buying_price or 0))
                product_id = orig_item.get("_id")

                try:
                    new_length = float(data["length_var"].get() or 1)
                    new_width = float(data["width_var"].get() or 1)
                    new_qty = int(data["qty_var"].get() or 1)
                except ValueError:
                    new_length = float(orig_item.get("length", 1) or 1)
                    new_width = float(orig_item.get("width", 1) or 1)
                    new_qty = qty

                new_area = new_length * new_width * 1e-4
                new_unit = round(new_area * new_qty, 2)
                total = round(price * new_unit, 2)
                benefit_total = round(benefit_per_unit * new_unit, 2)

                new_benefits_by_product[product_id] = new_benefits_by_product.get(product_id, 0.0) + benefit_total
                new_units_by_product[product_id] = new_units_by_product.get(product_id, 0.0) + new_unit

                edited_items.append({
                    **orig_item,
                    "qty": qty,
                    "price": price,
                    "unit_price": price,
                    "selling_price": price,
                    "buying_price": float(buying_price or 0),
                    "benefit_per_unit": benefit_per_unit,
                    "benefit_total": benefit_total,
                    "total": total,
                    "line_total": total,
                    "unit": new_unit,
                    "length": new_length,
                    "width": new_width,
                })

            # Delete the original sale from database
            from config.db import sales_collection
            try:
                sale_id = ObjectId(str(self.selected_sale["_id"]))
            except Exception:
                sale_id = self.selected_sale["_id"]
            
            sales_collection.delete_one({"_id": sale_id})

            # Restore product quantities from original sale using the recorded unit quantity
            for item in self.selected_sale.get("items", []):
                product_id = item.get("_id")
                unit = float(item.get("unit", item.get("qty", 0) or 0))
                ProductModel.update_quantity(product_id, -unit)

            # Create new sale with edited items
            total = sum(item["line_total"] for item in edited_items)
            customer_name = self.selected_sale.get("customer_name")
            customer_id = self.selected_sale.get("customer_id")
            payment_type = self.selected_sale.get("payment_type", "cash")
            
            # Calculate paid amount proportionally based on new total
            original_total = self.selected_sale.get("total", total)
            original_paid = float(self.selected_sale.get("paid_amount", 0) or 0)
            
            # If the original total was 0 or paid was 0, use original; otherwise scale proportionally
            if original_total > 0 and original_paid > 0:
                proportion = total / original_total
                paid_amount = min(float(original_paid) * proportion, total)
            else:
                paid_amount = min(float(original_paid), total)
            
            due_amount = max(0.0, total - paid_amount)

            new_payload = SaleController.build_sale_payload(
                edited_items,
                total,
                payment_type=payment_type,
                customer_id=customer_id,
                customer_name=customer_name,
                discount=0.0,
                paid_amount=paid_amount,
                due_amount=due_amount,
                is_quote=self.selected_sale.get("is_quote", False),
            )

            SaleModel.create_sale(new_payload)

            # Update product stock and metrics
            # Stock calculation: restore original stock, then deduct edited new units
            all_product_ids = set(old_benefits_by_product.keys()) | set(new_benefits_by_product.keys())
            for product_id in all_product_ids:
                old_benefit = old_benefits_by_product.get(product_id, 0)
                new_benefit = new_benefits_by_product.get(product_id, 0)
                benefit_delta = new_benefit - old_benefit
                
                new_unit = new_units_by_product.get(product_id, 0.0)
                old_unit = old_units_by_product.get(product_id, 0.0)
                total_stock_deduction = new_unit
                sold_qty_delta = new_unit - old_unit
                
                ProductModel.update_quantity(product_id, total_stock_deduction)
                ProductModel.update_sales_metrics(product_id, sold_qty_delta, benefit_delta)

            success(arparser(tr("✅ Sale edited successfully!")))
            edit_window.destroy()
            self._load_sales()

        except Exception as e:
            error(arparser(f"Error saving edit: {e}"))

    def _reverse_sale(self, sale):
        """Reverse a sale by restoring stock and clearing debt."""
        try:
            items = sale.get("items", [])
            for item in items:
                product_id = item.get("_id")
                unit_amount = float(item.get("unit", item.get("qty", item.get("quantity", 1)) or 0))
                ProductModel.update_quantity(product_id, -unit_amount)

            # Delete the original sale record
            from bson import ObjectId
            sale_id = sale.get("_id")
            if isinstance(sale_id, str):
                sale_id = ObjectId(sale_id)
            from config.db import sales_collection
            sales_collection.delete_one({"_id": sale_id})

        except Exception as e:
            error(arparser(f"Error reversing sale: {e}"))
    def _print_receipt(self):
        if not self.selected_sale:
            error(arparser(tr("No sale selected")))
            return

        sale = self.selected_sale
        items = sale.get("items", [])
        total = sale.get("total", 0)

        if not items:
            error(arparser(tr("No items in this sale to print")))
            return
        
        from views import translations
        print("Receipt language:", translations.CURRENT_LANGUAGE)

        try:
            filepath = generate_pdf_receipt(
                items,
                total,
                customer_name=sale.get("customer_name"),
                customer_phone=sale.get("customer_phone"),
                paid_amount=sale.get("paid_amount", 0),
                remise_amount=sale.get("discount", 0),
                due_amount=sale.get("due_amount", 0),
                is_quote=sale.get("is_quote", False),
                payment_type=sale.get("payment_type", "cash"),
            )

            # Open in default PDF viewer (user can print from there)
            self._open_path(filepath)
        except OSError:
            # No PDF viewer — open the receipts folder instead
            folder = os.path.dirname(filepath)
            self._open_path(folder)
        except Exception as e:
            error(arparser(f"Error: {e}"))

    def _open_path(self, path):
        if hasattr(os, "startfile"):
            os.startfile(path)
            return

        if sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])
