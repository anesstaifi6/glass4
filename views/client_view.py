"""
Client View — Manage customers with add/delete and list view.
"""

import os
import subprocess
import sys
import customtkinter as ctk
import tkinter as tk
from tkinter import ttk, simpledialog, messagebox
from controllers.client_controller import ClientController
from models.sale_model import SaleModel
from utils.notifications import success, error, confirm
from utils.receipt import generate_pdf_receipt
from views.theme import COLORS, FONTS
from views.arparser import arparser
from views.translations import tr


class ClientView:

    def __init__(self, parent):
        self.frame = ctk.CTkFrame(parent, fg_color="transparent")
        # reduce outer margins so more content fits on smaller screens
        self.frame.pack(fill="both", expand=True, padx=12, pady=12)

        ctk.CTkLabel(
            self.frame, text=arparser(tr("👥  Clients")),
            font=FONTS["heading_lg"],
            text_color=COLORS["text_primary"],
        ).pack(anchor="w", pady=(0, 15))

        table_card = ctk.CTkFrame(
            self.frame, fg_color=COLORS["bg_card"],
            corner_radius=12, border_width=1,
            border_color=COLORS["border"],
        )
        table_card.place(relx=0.0, rely=0.17, relwidth=1.0, relheight=0.22)

        search_frame = ctk.CTkFrame(table_card, fg_color="transparent")
        search_frame.pack(fill="x", padx=10, pady=(10, 0))

        self.search_var = tk.StringVar()
        self.search_entry = ctk.CTkEntry(
            search_frame,
            textvariable=self.search_var,
            placeholder_text=arparser(tr("Search by name")),
            width=280,
            height=40,
            fg_color=COLORS["bg_input"],
            border_color=COLORS["border"],
            text_color=COLORS["text_primary"],
            font=FONTS["body"],
            corner_radius=8,
        )
        self.search_entry.pack(side="left")
        self.search_entry.bind("<KeyRelease>", self._on_search_changed)

        self.tree = ttk.Treeview(
            table_card,
            columns=("Name", "Phone"),
            show="headings", style="Dark.Treeview",
        )

        self.tree.heading("Name", text=arparser(tr("Name")))
        self.tree.heading("Phone", text=arparser(tr("Phone")))

        self.tree.column("Name", width=220, minwidth=150, anchor="center")
        self.tree.column("Phone", width=140, anchor="center")
        self.tree.pack(fill="both", expand=True, padx=10, pady=10)

        self.tree.bind("<<TreeviewSelect>>", self._on_client_selected)

        form_card = ctk.CTkFrame(
            self.frame, fg_color=COLORS["bg_card"],
            corner_radius=12, border_width=1,
            border_color=COLORS["border"],
        )
        form_card.place(relx=0.0, rely=0.0, relwidth=1.0, relheight=0.14)

        ctk.CTkLabel(
            form_card, text=arparser(tr("➕  Add New Client")),
            font=FONTS["heading_sm"],
            text_color=COLORS["text_primary"],
        ).pack(anchor="w", padx=20, pady=(15, 10))

        form_row = ctk.CTkFrame(form_card, fg_color="transparent")
        form_row.pack(fill="x", padx=20, pady=(0, 18))

        es = {
            "height": 40,
            "fg_color": COLORS["bg_input"],
            "border_color": COLORS["border"],
            "text_color": COLORS["text_primary"],
            "font": FONTS["body"],
            "corner_radius": 8,
        }

        self.name_entry = ctk.CTkEntry(form_row, placeholder_text=arparser(tr("Name")), width=220, **es)
        self.phone_entry = ctk.CTkEntry(form_row, placeholder_text=arparser(tr("Phone")), width=160, **es)
        self.name_entry.pack(side="left", padx=(0, 6))
        self.phone_entry.pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            form_row, text=arparser(tr("✓  Add Client")),
            width=140, height=40,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            font=FONTS["body_bold"],
            corner_radius=8,
            command=self.add_client,
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            form_row, text=arparser(tr("🗑  Delete")),
            width=120, height=40,
            fg_color=COLORS["danger"],
            hover_color="#d94040",
            font=FONTS["body_bold"],
            corner_radius=8,
            command=self.delete_client,
        ).pack(side="left")

        self.history_card = ctk.CTkFrame(
            self.frame, fg_color=COLORS["bg_card"],
            corner_radius=12, border_width=1,
            border_color=COLORS["border"],
        )
        # place history directly below the clients table with the same gap as above
        self.history_card.place(relx=0.0, rely=0.42, relwidth=1.0, relheight=0.56)

        history_header = ctk.CTkFrame(self.history_card, fg_color="transparent")
        history_header.pack(fill="x", padx=20, pady=(15, 10))
        ctk.CTkLabel(
            history_header,
            text=arparser(tr("Client history")),
            font=FONTS["heading_sm"],
            text_color=COLORS["text_primary"],
        ).pack(side="left")
        self.client_balance_label = ctk.CTkLabel(
            history_header,
            text=arparser(tr("Balance: 0 DZD")),
            font=FONTS["body"],
            text_color=COLORS["text_secondary"],
        )
        self.client_balance_label.pack(side="right")

        # Payment input section
        payment_section = ctk.CTkFrame(self.history_card, fg_color="transparent")
        payment_section.pack(fill="x", padx=20, pady=(0, 15))

        self.payment_entry = ctk.CTkEntry(
            payment_section,
            placeholder_text=arparser(tr("Enter payment amount")),
            width=200,
            height=40,
            fg_color=COLORS["bg_input"],
            border_color=COLORS["border"],
            text_color=COLORS["text_primary"],
            font=FONTS["body"],
            corner_radius=8,
        )
        self.payment_entry.pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            payment_section,
            text=arparser(tr("💰  Pay Client")),
            width=140,
            height=40,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            font=FONTS["body_bold"],
            corner_radius=8,
            command=self._pay_client_amount,
        ).pack(side="left")

        self.history_tree = ttk.Treeview(
            self.history_card,
            columns=("Date", "Status", "Total", "Paid", "Due"),
            show="headings", style="Dark.Treeview",
        )
        self.history_tree.heading("Date", text=arparser(tr("Date & Time")))
        self.history_tree.heading("Status", text=arparser(tr("Status")))
        self.history_tree.heading("Total", text=arparser(tr("Total (DZD)")))
        self.history_tree.heading("Paid", text=arparser(tr("Paid")))
        self.history_tree.heading("Due", text=arparser(tr("Due")))
        self.history_tree.column("Date", width=200, minwidth=150)
        self.history_tree.column("Status", width=100, anchor="center")
        self.history_tree.column("Total", width=120, anchor="center")
        self.history_tree.column("Paid", width=120, anchor="center")
        self.history_tree.column("Due", width=120, anchor="center")
        self.history_tree.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.history_tree.bind("<<TreeviewSelect>>", self._on_history_selected)

        self.current_client_id = None
        self.history_sales_map = {}

        self.load_clients()

    def _on_search_changed(self, event=None):
        self.load_clients(self.search_var.get())

    def load_clients(self, search_text=""):
        self.tree.delete(*self.tree.get_children())
        self.history_tree.delete(*self.history_tree.get_children())
        self.client_balance_label.configure(text=arparser(tr("Balance: 0 DZD")))
        self.current_client_id = None
        self.history_sales_map = {}

        search_text = (search_text or "").strip()
        clients = (
            ClientController.find_client_by_name(search_text)
            if search_text
            else ClientController.get_clients()
        )

        for client in clients:
            self.tree.insert(
                "", "end",
                iid=str(client["_id"]),
                values=(
                    client.get("name", ""),
                    client.get("phone", ""),
                ),
            )

    def add_client(self):
        name = self.name_entry.get().strip()
        phone = self.phone_entry.get().strip()

        if not name:
            error(arparser(tr("Client name is required")))
            return

        existing = ClientController.find_client_by_name(name)
        if any((c.get("name", "").strip().casefold() == name.casefold()) for c in existing):
            error(arparser(tr("Client already exists. Please edit the existing client instead.")))
            return

        ClientController.add_client({
            "name": name,
            "phone": phone,
        })

        success(arparser(tr("✅ Client added successfully")))
        self.name_entry.delete(0, "end")
        self.phone_entry.delete(0, "end")
        self.load_clients(self.search_var.get())

    def delete_client(self):
        selected = self.tree.focus()
        if not selected:
            error(arparser(tr("Select a client to delete")))
            return

        client = ClientController.find_client_by_id(selected)
        if not client:
            error(arparser(tr("Client not found")))
            return

        if confirm(arparser(tr("Are you sure you want to delete '{}'?")).format(client.get("name", ""))):
            ClientController.delete_client(selected)
            success(arparser(tr("🗑  Client deleted")))
            self.load_clients(self.search_var.get())
    def _on_client_selected(self, event=None):
        selected = self.tree.focus()
        if not selected:
            return

        client = ClientController.find_client_by_id(selected)
        if not client:
            return

        self.current_client_id = selected
        self._load_history(selected)

    def _load_history(self, client_id):
        self.history_tree.delete(*self.history_tree.get_children())
        self.history_sales_map = {}
        sales = ClientController.get_client_sales(client_id)
        balance = ClientController.get_client_balance(client_id)
        self.client_balance_label.configure(text=arparser(tr("Balance: {} DZD")).format(int(balance)))

        for index, sale in enumerate(reversed(sales)):
            iid = str(sale.get("_id") or index)
            self.history_sales_map[iid] = sale
            
            # Add visual indicator for status
            status = sale.get("status", "N/A")
            if status == "completed":
                status_display = arparser(tr("✅ Completed"))
            elif status == "partial":
                status_display = arparser(tr("⏳ Partial"))
            else:
                status_display = f"⏳ {status}"
            
            self.history_tree.insert(
                "",
                "end",
                iid=iid,
                values=(
                    sale.get("date", "N/A"),
                    status_display,
                    f"{sale.get('total', 0):.2f}",
                    f"{sale.get('paid_amount', 0):.2f}",
                    f"{sale.get('due_amount', 0):.2f}",
                ),
            )

    def _on_history_selected(self, event=None):
        selected_items = self.history_tree.selection()
        selected = selected_items[0] if selected_items else self.history_tree.focus()
        if not selected:
            return

        sale = self.history_sales_map.get(selected)
        if not sale:
            return

        due_amount = float(sale.get("due_amount", 0) or 0)
        if due_amount > 0:
            action = messagebox.askquestion(
                "Receipt action",
                arparser(tr("Add payment to this receipt?\n\nYes = add money, No = print receipt")),
            )
            if action == "yes":
                self._add_payment_to_sale(sale)
            else:
                self._print_receipt(sale)
        else:
            self._print_receipt(sale)

    def _add_payment_to_sale(self, sale):
        if not sale:
            return

        amount = simpledialog.askfloat(
            "Add payment",
            arparser(tr("Enter the amount to add for this receipt:")),
            minvalue=0.01,
        )
        if amount is None or amount <= 0:
            return

        # If payment exceeds due, offer to keep as client credit or give change
        total = float(sale.get("total", 0) or 0)
        discount = float(sale.get("discount", 0) or 0)
        current_paid = float(sale.get("paid_amount", 0) or 0)
        due = max(0.0, total - discount - current_paid)

        if amount > due and due > 0:
            change = amount - due
            keep = False
            # Ask whether to give change or keep as client credit
            msg = arparser(tr("Change: {} DZD. Give change to client?\nYes = give change, No = keep as client credit")).format(f"{change:.2f}")
            keep = not (messagebox.askyesno(arparser(tr("Change")), msg))
            if keep:
                # Allow overpayment to be recorded as negative due
                updated_sale = SaleModel.add_payment_to_sale(str(sale.get("_id")), amount)
                # Manually adjust to allow credit: create client credit entry if needed
                # add_payment_to_sale currently caps payment and returns 'change'
                # If we want to store credit on this receipt, call add_payment_to_sale then
                # and create a credit record for the leftover change
                if updated_sale and updated_sale.get("change", 0) > 0:
                    leftover = updated_sale.get("change", 0)
                    # create a client credit record
                    from models.sale_model import SaleModel as SM
                    SM.add_client_credit(self.current_client_id, leftover, customer_name=sale.get("customer_name"))
            else:
                # Give change: only apply up to due
                updated_sale = SaleModel.add_payment_to_sale(str(sale.get("_id")), amount)

        else:
            updated_sale = SaleModel.add_payment_to_sale(str(sale.get("_id")), amount)

        if updated_sale:
            success(arparser(tr("✅ Payment added successfully")))
            if self.current_client_id:
                self._load_history(self.current_client_id)

    def _print_receipt(self, sale):
        if not sale:
            error(arparser(tr("No sale selected")))
            return

        items = sale.get("items", [])
        total = sale.get("total", 0)

        if not items:
            error(arparser(tr("No items in this sale to print")))
            return

        try:
            filepath = generate_pdf_receipt(
                items,
                total,
                customer_name=sale.get("customer_name") or sale.get("client_name"),
                customer_phone=sale.get("customer_phone") or sale.get("client_phone"),
                paid_amount=sale.get("paid_amount", 0),
                remise_amount=sale.get("discount", 0),
                due_amount=sale.get("due_amount", 0),
                is_quote=sale.get("is_quote", False),
                payment_type=sale.get("payment_type", "cash"),
            )

            if hasattr(os, "startfile"):
                os.startfile(filepath)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", filepath])
            else:
                subprocess.Popen(["xdg-open", filepath])

            success(arparser(tr("🖨  Receipt opened — use Ctrl+P to print!")))
        except OSError:
            error(arparser(tr("Error opening receipt file")))
        except Exception as e:
            error(arparser(f"Error: {e}"))

    def _pay_client_amount(self):
        if not self.current_client_id:
            error(arparser(tr("Select a client first")))
            return

        amount_str = self.payment_entry.get().strip()
        if not amount_str:
            error(arparser(tr("Enter a payment amount")))
            return

        try:
            amount = float(amount_str)
            if amount <= 0:
                error(arparser(tr("Amount must be greater than 0")))
                return
        except ValueError:
            error(arparser(tr("Invalid amount")))
            return

        client = ClientController.find_client_by_id(self.current_client_id)
        customer_name = client.get("name") if client else None
        result = SaleModel.distribute_client_payment(self.current_client_id, amount, customer_name=customer_name)
        if result:
            change = result.get("change", 0)
            paid_count = result.get("receipts_paid", 0)

            msg = arparser(tr("✅ Payment distributed successfully\n"))
            msg += arparser(tr("Receipts affected: {}")).format(paid_count)

            if change > 0:
                # If there's leftover change after paying receipts, record it as client credit
                credit_result = SaleModel.add_client_credit(self.current_client_id, change, customer_name=customer_name)
                if credit_result:
                    msg += arparser(tr("\nAdded client credit: {} DZD")).format(f"{change:.2f}")
                    # show updated balance (may be negative if we owe client)
                    new_balance = SaleModel.get_client_balance(self.current_client_id, customer_name=customer_name)
                    msg += arparser(tr("\nNew balance: {} DZD")).format(f"{new_balance:.2f}")
                else:
                    msg += arparser(tr("\nChange: {} DZD")).format(f"{change:.2f}")

            success(msg)
            self.payment_entry.delete(0, "end")
            self._load_history(self.current_client_id)
        else:
            error(arparser(tr("Error distributing payment")))

    def _show_sale_details(self, sale):
        print("SALE:")
        print(sale)
        if not sale:
            return

        def safe_int(value):
            try:
                return int(float(value or 0))
            except Exception:
                return 0

        def format_number(value):
            return f"{float(value or 0):.2f}"

        def safe_text(value):
            return str(value) if value is not None else "N/A"

        popup = ctk.CTkToplevel(self.frame.winfo_toplevel())
        popup.title(arparser(tr("Receipt details")))
        popup.geometry("580x520")
        popup.transient(self.frame.winfo_toplevel())
        popup.wait_visibility()
        popup.grab_set()
        popup.resizable(False, False)
        popup.configure(fg_color=COLORS["bg_card"])
        popup.lift()
        popup.focus_force()

        text_widget = ctk.CTkTextbox(
            popup,
            width=560,
            height=420,
            fg_color=COLORS["bg_card"],
            text_color=COLORS["text_primary"],
            corner_radius=10,
            border_width=0,
            font=FONTS["body"],
        )
        text_widget.pack(fill="both", expand=True, padx=10, pady=10)

        body_lines = [
            arparser(tr("📋  Receipt Details")),
            "",
            f"{arparser(tr('Date'))}: {safe_text(sale.get('date', 'N/A'))}",
            f"{arparser(tr('Status'))}: {safe_text(sale.get('status', 'N/A'))}",
            f"{arparser(tr('Total'))}: {format_number(sale.get('total', 0))} DZD",
            f"{arparser(tr('Paid'))}: {format_number(sale.get('paid_amount', 0))} DZD",
            f"{arparser(tr('Due'))}: {format_number(sale.get('due_amount', 0))} DZD",
        ]

        # Show overall client balance (may be negative if store owes the client)
        client_id = sale.get('customer_id') or sale.get('client_id')
        customer_name = sale.get('customer_name') or sale.get('client_name')
        balance = 0.0
        if client_id is not None:
            try:
                balance = ClientController.get_client_balance(client_id)
            except Exception:
                balance = 0.0
        elif customer_name:
            try:
                balance = SaleModel.get_client_balance(None, customer_name=customer_name)
            except Exception:
                balance = 0.0

        body_lines.append(f"{arparser(tr('Balance'))}: {format_number(balance)} DZD")
        body_lines.append("")
        body_lines.append(arparser(tr("Items")) + ":")

        items = sale.get("items")
        if not isinstance(items, list):
            items = []

        if items:
            for item in items:
                quantity = safe_int(item.get("qty", item.get("quantity", 1)))
                unit_price = safe_int(item.get("unit_price", item.get("price", 0)))
                item_total = safe_int(item.get("line_total", item.get("total", unit_price * quantity)))
                product_name = item.get("display_name") or item.get("name") or tr("Product")
                body_lines.append(
                    f"• {product_name} ×{quantity} @ {unit_price:.2f} = {item_total:.2f} DZD"
                )
        else:
            body_lines.append(arparser(tr("No item details available")))

        body_text = "\n".join(body_lines)
        text_widget.insert("1.0", body_text)
        text_widget.configure(state="disabled")

        close_button = ctk.CTkButton(
            popup,
            text=arparser(tr("Close")),
            command=popup.destroy,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            text_color="#ffffff",
            font=FONTS["body_bold"],
            corner_radius=8,
            height=40,
            width=100,
        )
        close_button.pack(pady=(0, 10))
