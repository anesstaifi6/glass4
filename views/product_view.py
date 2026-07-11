"""
Product View — Product management with search, advanced filters,
table, add/edit form, and delete.
"""

import customtkinter as ctk
from tkinter import ttk
from controllers.product_controller import ProductController
from models.product_model import ProductModel
from utils.notifications import success, error, confirm
from views.theme import COLORS, FONTS
from views.arparser import arparser
from views.translations import tr 

CATEGORY_OPTIONS = [
    "Glass",
    "Baguette",
    "Motif",
]


class ProductView:

    def __init__(self, parent):
        self.frame = ctk.CTkFrame(parent, fg_color="transparent")
        self.frame.pack(fill="both", expand=True, padx=25, pady=25)

        # ═══════════════════════════════════
        #  HEADER
        # ═══════════════════════════════════
        header = ctk.CTkFrame(self.frame, fg_color="transparent")
        header.pack(fill="x", pady=(0, 15))

        ctk.CTkLabel(
            header, text=arparser(tr("📦  Product Management")),
            font=FONTS["heading_lg"],
            text_color=COLORS["text_primary"],
        ).pack(side="left")

        # ═══════════════════════════════════
        #  ADVANCED FILTERS ROW
        # ═══════════════════════════════════
        filter_card = ctk.CTkFrame(
            self.frame, fg_color=COLORS["bg_card"],
            corner_radius=12, border_width=1,
            border_color=COLORS["border"],
        )
        filter_card.pack(fill="x", pady=(0, 12))

        filter_inner = ctk.CTkFrame(filter_card, fg_color="transparent")
        filter_inner.pack(fill="x", padx=18, pady=12)

        ctk.CTkLabel(
            filter_inner, text=arparser(tr("🔍  Filters")),
            font=FONTS["body_bold"],
            text_color=COLORS["text_primary"],
        ).pack(side="left", padx=(0, 15))

        es = {
            "height": 36,
            "fg_color": COLORS["bg_input"],
            "border_color": COLORS["border"],
            "text_color": COLORS["text_primary"],
            "font": FONTS["body"],
            "corner_radius": 8,
        }

        # Name search
        self.search_var = ctk.StringVar()
        self.search_var.trace_add("write", lambda *_: self.apply_filters())

        ctk.CTkEntry(
            filter_inner,
            placeholder_text=arparser(tr("Product name...")),
            width=180, textvariable=self.search_var, **es,
        ).pack(side="left", padx=(0, 8))

        # Category filter
        ctk.CTkLabel(
            filter_inner, text=arparser(tr("Category:")),
            font=FONTS["body"],
            text_color=COLORS["text_secondary"],
        ).pack(side="left", padx=(5, 4))

        # Use a stable internal 'All' token (not localized) so comparisons
        # against categories from the DB remain stable.
        self.ALL_CATEGORY_LABEL = "All"
        categories = [self.ALL_CATEGORY_LABEL] + ProductController.get_categories()
        self.category_var = ctk.StringVar(value=self.ALL_CATEGORY_LABEL)
        self.category_var.trace_add("write", lambda *_: self.apply_filters())

        ctk.CTkOptionMenu(
            filter_inner, variable=self.category_var,
            values=categories if len(categories) > 1 else [self.ALL_CATEGORY_LABEL],
            width=140, height=36,
            fg_color=COLORS["bg_input"],
            button_color=COLORS["accent"],
            button_hover_color=COLORS["accent_hover"],
            text_color=COLORS["text_primary"],
            font=FONTS["body"],
            corner_radius=8,
            command=lambda _: self.apply_filters(),
        ).pack(side="left", padx=(0, 8))

        # Min price
        ctk.CTkLabel(
            filter_inner, text=arparser(tr("Price:")),
            font=FONTS["body"],
            text_color=COLORS["text_secondary"],
        ).pack(side="left", padx=(5, 4))

        self.min_price_entry = ctk.CTkEntry(
            filter_inner, placeholder_text=arparser(tr("Min")),
            width=80, **es,
        )
        self.min_price_entry.pack(side="left", padx=(0, 4))

        ctk.CTkLabel(
            filter_inner, text=arparser(tr("—")),
            font=FONTS["body"],
            text_color=COLORS["text_muted"],
        ).pack(side="left", padx=2)

        self.max_price_entry = ctk.CTkEntry(
            filter_inner, placeholder_text=arparser(tr("Max")),
            width=80, **es,
        )
        self.max_price_entry.pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            filter_inner, text=arparser(tr("Apply")),
            width=70, height=36,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            font=FONTS["body_bold"],
            corner_radius=8,
            command=self.apply_filters,
        ).pack(side="left", padx=(0, 4))

        ctk.CTkButton(
            filter_inner, text=arparser(tr("Reset")),
            width=70, height=36,
            fg_color=COLORS["bg_card_hover"],
            hover_color=COLORS["border_light"],
            text_color=COLORS["text_secondary"],
            font=FONTS["body"],
            corner_radius=8,
            command=self.reset_filters,
        ).pack(side="left")

        # ═══════════════════════════════════
        #  PRODUCT TABLE
        # ═══════════════════════════════════
        table_card = ctk.CTkFrame(
            self.frame, fg_color=COLORS["bg_card"],
            corner_radius=12, border_width=1,
            border_color=COLORS["border"],
        )
        table_card.pack(fill="both", expand=True, pady=(0, 12))

        columns = ("Name", "Category", "Buy Price", "Price", "Sold Qty", "Stock")
        self.tree = ttk.Treeview(
            table_card,
            columns=columns,
            show="headings",
            style="Dark.Treeview",
            selectmode="extended",   # allows Ctrl+Click and Shift+Click
        )

        self.tree.heading("Name", text=arparser(tr("Product Name")))
        self.tree.heading("Category", text=arparser(tr("Category")))
        self.tree.heading("Buy Price", text=arparser(tr("Buy Price (DZD)")))
        self.tree.heading("Price", text=arparser(tr("Price/m² (DZD)")))
        self.tree.heading("Sold Qty", text=arparser(tr("Sold Qty")))
        self.tree.heading("Stock", text=arparser(tr("Stock")))

        self.tree.column("Name", width=170, minwidth=120, anchor="center")
        self.tree.column("Category", width=110, minwidth=80, anchor="center")
        self.tree.column("Buy Price", width=95, anchor="center")
        self.tree.column("Price", width=90, anchor="center")
        self.tree.column("Sold Qty", width=80, anchor="center")
        self.tree.column("Stock", width=60, anchor="center")

        # Tags
        self.tree.tag_configure("low_stock", foreground=COLORS["danger"])
        self.tree.tag_configure("out_stock", foreground=COLORS["text_muted"])
        self.tree.tag_configure("normal", foreground=COLORS["text_primary"])

        # Scrollbar
        scrollbar = ttk.Scrollbar(
            table_card, orient="vertical",
            command=self.tree.yview,
        )
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side="left", fill="both", expand=True, padx=(10, 0), pady=10)
        scrollbar.pack(side="right", fill="y", pady=10, padx=(0, 6))

        self.load_products()

        # ═══════════════════════════════════
        #  ADD PRODUCT FORM
        # ═══════════════════════════════════
        form_card = ctk.CTkFrame(
            self.frame, fg_color=COLORS["bg_card"],
            corner_radius=12, border_width=1,
            border_color=COLORS["border"],
        )
        form_card.pack(fill="x")

        # Form header
        ctk.CTkLabel(
            form_card, text=arparser(tr("➕  Add New Product")),
            font=FONTS["heading_sm"],
            text_color=COLORS["text_primary"],
        ).pack(anchor="w", padx=20, pady=(15, 10))

        # Form row
        form_row = ctk.CTkFrame(form_card, fg_color="transparent")
        form_row.pack(fill="x", padx=20, pady=(0, 6))

        es_form = {
            "height": 40,
            "fg_color": COLORS["bg_input"],
            "border_color": COLORS["border"],
            "text_color": COLORS["text_primary"],
            "font": FONTS["body"],
            "corner_radius": 8,
        }

        name_label = ctk.CTkLabel(form_row, text=arparser(tr("Name:")), font=FONTS["body"], text_color=COLORS["text_secondary"])
        self.name_entry = ctk.CTkEntry(form_row, placeholder_text=arparser(tr("Name")), width=150, **es_form)
        self.new_product_category_var = ctk.StringVar(value=CATEGORY_OPTIONS[0])
        category_label = ctk.CTkLabel(form_row, text=arparser(tr("Category:")), font=FONTS["body"], text_color=COLORS["text_secondary"])
        self.category_entry = ctk.CTkOptionMenu(
            form_row,
            values=CATEGORY_OPTIONS,
            variable=self.new_product_category_var,
            width=110,
            fg_color=COLORS["bg_input"],
            button_color=COLORS["accent"],
            button_hover_color=COLORS["accent_hover"],
            text_color=COLORS["text_primary"],
            font=FONTS["body"],
            corner_radius=8,
        )
        price_label = ctk.CTkLabel(form_row, text=arparser(tr("Price (DZD):")), font=FONTS["body"], text_color=COLORS["text_secondary"])
        buy_label = ctk.CTkLabel(form_row, text=arparser(tr("Buy Price (DZD):")), font=FONTS["body"], text_color=COLORS["text_secondary"])
        qty_label = ctk.CTkLabel(form_row, text=arparser(tr("Qty:")), font=FONTS["body"], text_color=COLORS["text_secondary"])

        self.qty_var = ctk.StringVar(value="10")
        self.length_var = ctk.StringVar(value="100")
        self.width_var = ctk.StringVar(value="100")
        self.stock_var = ctk.StringVar(value="1")
        self.price_entry = ctk.CTkEntry(form_row, placeholder_text=arparser(tr("Price")), width=90, **es_form)
        self.buying_price_entry = ctk.CTkEntry(form_row, placeholder_text=arparser(tr("Buy Price")), width=90, **es_form)
        self.qty_entry = ctk.CTkEntry(form_row, textvariable=self.qty_var, placeholder_text=arparser(tr("Qty")), width=70, **es_form)
        self.length_entry = ctk.CTkEntry(form_row, textvariable=self.length_var, placeholder_text=arparser(tr("Length")), width=70, **es_form)
        self.width_entry = ctk.CTkEntry(form_row, textvariable=self.width_var, placeholder_text=arparser(tr("Width")), width=70, **es_form)
        self.stock_entry = ctk.CTkEntry(form_row, textvariable=self.stock_var, placeholder_text=arparser(tr("Stock")), width=90, state="disabled", **es_form)
        self.price_entry.insert(0, "0")
        self.buying_price_entry.insert(0, "0")

        # Pack label+field pairs so it's clear what each input represents
        name_label.pack(side="left", padx=(0, 4))
        self.name_entry.pack(side="left", padx=(0, 12))

        category_label.pack(side="left", padx=(0, 4))
        self.category_entry.pack(side="left", padx=(0, 12))

        buy_label.pack(side="left", padx=(0, 4))
        self.buying_price_entry.pack(side="left", padx=(0, 12))

        price_label.pack(side="left", padx=(0, 4))
        self.price_entry.pack(side="left", padx=(0, 12))

        qty_label.pack(side="left", padx=(0, 4))
        self.qty_entry.pack(side="left", padx=(0, 12))

        length_label = ctk.CTkLabel(form_row, text=arparser(tr("Length:")), font=FONTS["body"], text_color=COLORS["text_secondary"])
        width_label = ctk.CTkLabel(form_row, text=arparser(tr("Width:")), font=FONTS["body"], text_color=COLORS["text_secondary"])
        stock_label = ctk.CTkLabel(form_row, text=arparser(tr("Stock:")), font=FONTS["body"], text_color=COLORS["text_secondary"])

        length_label.pack(side="left", padx=(0, 4))
        self.length_entry.pack(side="left", padx=(0, 12))
        width_label.pack(side="left", padx=(0, 4))
        self.width_entry.pack(side="left", padx=(0, 12))
        stock_label.pack(side="left", padx=(0, 4))
        self.stock_entry.pack(side="left", padx=(0, 5))

        self.new_product_category_var.trace_add("write", lambda *_: self._on_new_product_category_changed())
        self.qty_var.trace_add("write", lambda *_: self._update_new_product_stock())
        self.length_var.trace_add("write", lambda *_: self._update_new_product_stock())
        self.width_var.trace_add("write", lambda *_: self._update_new_product_stock())

        self._on_new_product_category_changed()

        # Buttons
        form_row2 = ctk.CTkFrame(form_card, fg_color="transparent")
        form_row2.pack(fill="x", padx=20, pady=(0, 14))

        ctk.CTkButton(
            form_row2, text=arparser(tr("✓  Add")),
            width=100, height=40,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            font=FONTS["body_bold"],
            corner_radius=8,
            command=self.add_product,
        ).pack(side="left", padx=(0, 5))

        ctk.CTkButton(
            form_row2, text=arparser(tr("✏️  Edit")),
            width=100, height=40,
            fg_color=COLORS["warning"],
            hover_color="#d99520",
            font=FONTS["body_bold"],
            corner_radius=8,
            command=self.open_edit_dialog,
        ).pack(side="left", padx=(0, 5))

        ctk.CTkButton(
            form_row2, text=arparser(tr("🗑  Delete")),
            width=100, height=40,
            fg_color=COLORS["danger"],
            hover_color="#d94040",
            font=FONTS["body_bold"],
            corner_radius=8,
            command=self.delete_product,
        ).pack(side="left")

    # ─── Load / reload products ───
    def load_products(self, products=None):
        self.tree.delete(*self.tree.get_children())
        if products is None:
            products = ProductController.get_products()

        for p in products:
            stock = p.get("quantity", 0)
            if stock <= 0:
                tag = "out_stock"
            elif stock <= 5:
                tag = "low_stock"
            else:
                tag = "normal"

            metrics = ProductController.get_sales_metrics(p)
            self.tree.insert(
                "", "end",
                iid=str(p["_id"]),
                values=(
                    p.get("name", ""),
                    p.get("category", "N/A"),
                    f"{p.get('buying_price', 0):.2f}",
                    f"{p.get('price', 0):.2f}",
                    metrics["sold_qty"],
                    stock,
                ),
                tags=(tag,),
            )

    # ─── Apply advanced filters ───
    def apply_filters(self):
        name = self.search_var.get().strip() or None
        category = self.category_var.get()

        min_price = None
        max_price = None
        try:
            val = self.min_price_entry.get().strip()
            if val:
                min_price = float(val)
        except ValueError:
            pass
        try:
            val = self.max_price_entry.get().strip()
            if val:
                max_price = float(val)
        except ValueError:
            pass

        products = ProductController.filter_products(
            category=category if category != self.ALL_CATEGORY_LABEL else None,
            min_price=min_price,
            max_price=max_price,
            name=name,
        )
        self.load_products(products)

    # ─── Reset all filters ───
    def reset_filters(self):
        self.search_var.set("")
        self.category_var.set(self.ALL_CATEGORY_LABEL)
        self.min_price_entry.delete(0, "end")
        self.max_price_entry.delete(0, "end")
        self.load_products()

    # ─── Add product from form ───
    def add_product(self):
        try:
            name = self.name_entry.get().strip()
            if not name:
                error(arparser(tr("Product name is required")))
                return

            existing_products = ProductController.search(name)
            if any((p.get("name", "").strip().casefold() == name.casefold()) for p in existing_products):
                error(arparser(tr("Product already exists. Please edit the existing product instead.")))
                return

            length = float(self.length_var.get() or 0)
            width = float(self.width_var.get() or 0)
            qty = int(self.qty_var.get() or 0)
            stock = self._calculate_new_product_stock(length, width, qty, self.new_product_category_var.get())
            ProductController.add_product({
                "name": name,
                "category": self.new_product_category_var.get(),
                "buying_price": float(self.buying_price_entry.get()),
                "price": float(self.price_entry.get()),
                "quantity": stock,
                "length": length,
                "width": width,
                "item_qty": qty,
            })

            # Clear form fields
            self.name_entry.delete(0, "end")
            self.new_product_category_var.set(CATEGORY_OPTIONS[0])
            self.buying_price_entry.delete(0, "end")
            self.price_entry.delete(0, "end")
            self.qty_var.set("10")
            self.length_var.set("100")
            self.width_var.set("100")
            self.stock_var.set("1")
            self.price_entry.insert(0, "0")
            self.buying_price_entry.insert(0, "0")

            self.load_products()
            success(arparser(tr("✅ Product added successfully!")))

        except ValueError as e:
            error(arparser(tr("Invalid input:")) + f" {e}")
        except Exception as e:
            error(arparser(tr("Error:")) + f" {e}")

    def _calculate_new_product_stock(self, length, width, qty, category):
        category = (category or "").lower()
        if category == "motif":
            stock = qty
        elif category == "baguette":
            # length is entered in cm, convert to meters for stock if linear meters are used
            stock = length * qty * 1e-2
        else:
            # length and width entered in cm, compute area in m²
            stock = length * width * qty * 1e-4
        if isinstance(stock, float) and stock.is_integer():
            return int(stock)
        return round(stock, 2)

    def _update_new_product_stock(self):
        try:
            length = float(self.length_var.get() or 0)
        except ValueError:
            length = 0.0
        try:
            width = float(self.width_var.get() or 0)
        except ValueError:
            width = 0.0
        try:
            qty = int(self.qty_var.get() or 0)
        except ValueError:
            qty = 0
        stock = self._calculate_new_product_stock(length, width, qty, self.new_product_category_var.get())
        self.stock_var.set(str(stock))

    def _on_new_product_category_changed(self):
        category = (self.new_product_category_var.get() or "").lower()
        if category == "motif":
            self.length_entry.configure(state="disabled")
            self.width_entry.configure(state="disabled")
            self.length_var.set("100")
            self.width_var.set("100")
        elif category == "baguette":
            self.length_entry.configure(state="normal")
            self.width_entry.configure(state="disabled")
            self.width_var.set("100")
        else:
            self.length_entry.configure(state="normal")
            self.width_entry.configure(state="normal")
        self._update_new_product_stock()

    # ─── Open edit dialog for selected product ───
    def open_edit_dialog(self):
        selected_items = self.tree.selection()

        if len(selected_items) != 1:
            error(arparser(tr("Please select exactly one product to edit")))
            return

        selected = selected_items[0]

        # Fetch the current product data from the DB
        products = ProductController.get_products()
        product = next((p for p in products if str(p["_id"]) == selected), None)
        if not product:
            error(arparser(tr("Product not found")))
            return

        # Create edit dialog
        dialog = ctk.CTkToplevel()
        dialog.title(arparser(tr("✏️ Edit Product")))
        dialog.geometry("500x520")
        dialog.resizable(False, False)
        dialog.configure(fg_color=COLORS["bg_darkest"])
        dialog.grab_set()
        dialog.focus_set()

        # Center the dialog
        dialog.update_idletasks()
        sw = dialog.winfo_screenwidth()
        sh = dialog.winfo_screenheight()
        x = (sw // 2) - 250
        y = (sh // 2) - 260
        dialog.geometry(f"500x520+{x}+{y}")

        # Dialog content
        card = ctk.CTkFrame(
            dialog, fg_color=COLORS["bg_card"],
            corner_radius=14, border_width=1,
            border_color=COLORS["border"],
        )
        card.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(
            card, text=arparser(tr("✏️  Edit Product")),
            font=FONTS["heading"],
            text_color=COLORS["text_primary"],
        ).pack(pady=(20, 18))

        es = {
            "height": 40,
            "fg_color": COLORS["bg_input"],
            "border_color": COLORS["border"],
            "text_color": COLORS["text_primary"],
            "font": FONTS["body"],
            "corner_radius": 8,
        }

        fields = {}
        field_defs = [
            ("Name", "name", product.get("name", "")),
            ("Category", "category", product.get("category", CATEGORY_OPTIONS[0])),
            ("Buy Price (DZD)", "buying_price", str(product.get("buying_price", ""))),
            ("Price (DZD)", "price", str(product.get("price", ""))),
            ("Quantity", "quantity", str(product.get("quantity", ""))),
            ("Description", "description", product.get("description", "")),
        ]

        for label_text, key, default_val in field_defs:
            row = ctk.CTkFrame(card, fg_color="transparent")
            row.pack(fill="x", padx=30, pady=3)

            ctk.CTkLabel(
                row, text=arparser(tr(label_text)),
                font=FONTS["body"],
                text_color=COLORS["text_secondary"],
                width=100, anchor="w",
            ).pack(side="left")

            if key == "category":
                var = ctk.StringVar(value=default_val if default_val in CATEGORY_OPTIONS else CATEGORY_OPTIONS[0])
                entry = ctk.CTkOptionMenu(
                    row,
                    values=CATEGORY_OPTIONS,
                    variable=var,
                    width=280,
                    fg_color=COLORS["bg_input"],
                    button_color=COLORS["accent"],
                    button_hover_color=COLORS["accent_hover"],
                    text_color=COLORS["text_primary"],
                    font=FONTS["body"],
                    corner_radius=8,
                )
                entry.set(var.get())
                entry.pack(side="left", padx=(5, 0))
                fields[key] = entry
            else:
                entry = ctk.CTkEntry(row, width=280, **es)
                entry.insert(0, default_val)
                entry.pack(side="left", padx=(5, 0))
                fields[key] = entry

        # Buttons row
        btn_row = ctk.CTkFrame(card, fg_color="transparent")
        btn_row.pack(pady=(20, 20))

        def save_edit():
            try:
                data = {
                    "name": fields["name"].get().strip(),
                    "category": fields["category"].get().strip(),
                    "buying_price": float(fields["buying_price"].get()),
                    "price": float(fields["price"].get()),
                    "quantity": int(fields["quantity"].get()),
                    "description": fields["description"].get().strip(),
                }
                ProductController.update_product(selected, data)
                dialog.destroy()
                self.load_products()
                success(arparser(tr("✅ Product updated successfully!")))
            except ValueError as e:
                error(f"Invalid input: {e}")
            except Exception as e:
                error(f"Error: {e}")

        ctk.CTkButton(
            btn_row, text=arparser(tr("💾  Save Changes")),
            width=160, height=42,
            fg_color=COLORS["success"],
            hover_color="#2ea870",
            font=FONTS["button"],
            corner_radius=10,
            command=save_edit,
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            btn_row, text=arparser(tr("Cancel")),
            width=100, height=42,
            fg_color=COLORS["bg_card_hover"],
            hover_color=COLORS["border_light"],
            text_color=COLORS["text_secondary"],
            font=FONTS["body_bold"],
            corner_radius=10,
            command=dialog.destroy,
        ).pack(side="left")

    # ─── Delete selected product ───
    def delete_product(self):
        selected_items = self.tree.selection()

        if not selected_items:
            error(arparser(tr("Select one or more products to delete")))
            return

        if confirm(
            arparser(
                tr("Are you sure you want to delete {} selected product(s)?").format(len(selected_items))
            )
        ):
            for product_id in selected_items:
                ProductModel.delete_product(product_id)

            self.load_products()

            success(
                arparser(
                    tr("🗑 Deleted {} product(s)").format(len(selected_items))
                )
            )