"""
Supplier View — Manage suppliers with add/delete and list view.
"""

import customtkinter as ctk
import tkinter as tk
from tkinter import ttk, messagebox
from controllers.supplier_controller import SupplierController
from utils.notifications import success, error, confirm
from views.theme import COLORS, FONTS
from views.arparser import arparser
from views.translations import tr


class SupplierView:

    def __init__(self, parent):
        self.frame = ctk.CTkFrame(parent, fg_color="transparent")
        self.frame.pack(fill="both", expand=True, padx=25, pady=25)

        ctk.CTkLabel(
            self.frame,
            text=arparser(tr("🏢  Suppliers")),
            font=FONTS["heading_lg"],
            text_color=COLORS["text_primary"],
        ).pack(anchor="w", pady=(0, 15))

        table_card = ctk.CTkFrame(
            self.frame,
            fg_color=COLORS["bg_card"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"],
        )
        table_card.pack(fill="both", expand=True, pady=(0, 15))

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
            columns=("Name", "Phone", "Description"),
            show="headings",
            style="Dark.Treeview",
        )

        self.tree.heading("Name", text=arparser(tr("Name")))
        self.tree.heading("Phone", text=arparser(tr("Phone")))
        self.tree.heading("Description", text=arparser(tr("Description")))

        self.tree.column("Name", width=220, minwidth=150)
        self.tree.column("Phone", width=180, anchor="center")
        self.tree.column("Description", width=360, anchor="center")
        self.tree.pack(fill="both", expand=True, padx=10, pady=10)

        form_card = ctk.CTkFrame(
            self.frame,
            fg_color=COLORS["bg_card"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"],
        )
        form_card.pack(fill="x", pady=(0, 15))

        ctk.CTkLabel(
            form_card,
            text=arparser(tr("➕  Add New Supplier")),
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
        self.phone_entry = ctk.CTkEntry(form_row, placeholder_text=arparser(tr("Phone")), width=180, **es)
        self.description_entry = ctk.CTkEntry(form_row, placeholder_text=arparser(tr("Description")), width=320, **es)

        self.name_entry.pack(side="left", padx=(0, 6))
        self.phone_entry.pack(side="left", padx=(0, 6))
        self.description_entry.pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            form_row,
            text=arparser(tr("✓  Add Supplier")),
            width=150,
            height=40,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            font=FONTS["body_bold"],
            corner_radius=8,
            command=self.add_supplier,
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            form_row,
            text=arparser(tr("✏️  Edit")),
            width=120,
            height=40,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            font=FONTS["body_bold"],
            corner_radius=8,
            command=self.edit_supplier,
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            form_row,
            text=arparser(tr("🗑  Delete")),
            width=120,
            height=40,
            fg_color=COLORS["danger"],
            hover_color="#d94040",
            font=FONTS["body_bold"],
            corner_radius=8,
            command=self.delete_supplier,
        ).pack(side="left")

        self.current_supplier_id = None
        self.tree.bind("<<TreeviewSelect>>", self._on_supplier_selected)
        self.load_suppliers()

    def _on_search_changed(self, event=None):
        self.load_suppliers(self.search_var.get())

    def load_suppliers(self, search_text=""):
        self.tree.delete(*self.tree.get_children())
        search_text = (search_text or "").strip()
        suppliers = (
            SupplierController.find_supplier_by_name(search_text)
            if search_text
            else SupplierController.get_suppliers()
        )

        for supplier in suppliers:
            self.tree.insert(
                "",
                "end",
                iid=str(supplier["_id"]),
                values=(
                    supplier.get("name", ""),
                    supplier.get("phone", ""),
                    supplier.get("description", ""),
                ),
            )

    def add_supplier(self):
        name = self.name_entry.get().strip()
        phone = self.phone_entry.get().strip()
        description = self.description_entry.get().strip()

        if not name:
            error(arparser(tr("Supplier name is required")))
            return

        if self.current_supplier_id:
            SupplierController.update_supplier(self.current_supplier_id, {
                "name": name,
                "phone": phone,
                "description": description,
            })
            success(arparser(tr("✅ Supplier updated successfully")))
        else:
            SupplierController.add_supplier({
                "name": name,
                "phone": phone,
                "description": description,
            })
            success(arparser(tr("✅ Supplier added successfully")))

        self._reset_form()
        self.load_suppliers(self.search_var.get())

    def edit_supplier(self):
        selected = self.tree.focus()
        if not selected:
            error(arparser(tr("Select a supplier to edit")))
            return

        supplier = SupplierController.find_supplier_by_id(selected)
        if not supplier:
            error(arparser(tr("Supplier not found")))
            return

        self.current_supplier_id = selected
        self.name_entry.delete(0, "end")
        self.phone_entry.delete(0, "end")
        self.description_entry.delete(0, "end")
        self.name_entry.insert(0, supplier.get("name", ""))
        self.phone_entry.insert(0, supplier.get("phone", ""))
        self.description_entry.insert(0, supplier.get("description", ""))

    def _on_supplier_selected(self, event=None):
        selected = self.tree.focus()
        if not selected:
            return

        supplier = SupplierController.find_supplier_by_id(selected)
        if not supplier:
            return

        self.current_supplier_id = selected
        self.name_entry.delete(0, "end")
        self.phone_entry.delete(0, "end")
        self.description_entry.delete(0, "end")
        self.name_entry.insert(0, supplier.get("name", ""))
        self.phone_entry.insert(0, supplier.get("phone", ""))
        self.description_entry.insert(0, supplier.get("description", ""))

    def _reset_form(self):
        self.current_supplier_id = None
        self.name_entry.delete(0, "end")
        self.phone_entry.delete(0, "end")
        self.description_entry.delete(0, "end")

    def delete_supplier(self):
        selected = self.tree.focus()
        if not selected:
            error(arparser(tr("Select a supplier to delete")))
            return

        supplier = SupplierController.find_supplier_by_id(selected)
        if not supplier:
            error(arparser(tr("Supplier not found")))
            return

        if confirm(arparser(tr("Are you sure you want to delete '{}'?")).format(supplier.get("name", ""))):
            SupplierController.delete_supplier(selected)
            success(arparser(tr("🗑  Supplier deleted")))
            self.load_suppliers(self.search_var.get())
