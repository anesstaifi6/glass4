"""
Centralized theme configuration for the Glass Store POS System.
Supports Dark and Light modes with a toggle function.
"""

from tkinter import ttk
import customtkinter as ctk


# ============================================
# 🎨 DARK COLOR PALETTE
# ============================================
DARK_COLORS = {
    "bg_darkest":    "#0b0f14",
    "bg_dark":       "#0f1b24",
    "bg_sidebar":    "#0d1418",
    "bg_card":       "#122029",
    "bg_card_hover": "#15323b",
    "bg_input":      "#0f262b",
    "bg_header":     "#071018",
    "accent":        "#00BFA6",
    "accent_hover":  "#00a490",
    "accent_light":  "#66efd8",
    "success":       "#2dd4bf",
    "warning":       "#f59e0b",
    "danger":        "#ef4444",
    "info":          "#3b82f6",
    "text_primary":  "#e6f7f3",
    "text_secondary": "#a7d3cc",
    "text_muted":    "#7f9ea2",
    "border":        "#19353a",
    "border_light":  "#234a4f",
}

# ============================================
# ☀️ LIGHT COLOR PALETTE
# ============================================
LIGHT_COLORS = {
    "bg_darkest":    "#ffffff",
    "bg_dark":       "#f6f9fb",
    "bg_sidebar":    "#ffffff",
    "bg_card":       "#ffffff",
    "bg_card_hover": "#f3f7f8",
    "bg_input":      "#ffffff",
    "bg_header":     "#f0f7f6",
    "accent":        "#00796b",
    "accent_hover":  "#00695c",
    "accent_light":  "#66cfc1",
    "success":       "#059669",
    "warning":       "#d97706",
    "danger":        "#dc2626",
    "info":          "#2563eb",
    "text_primary":  "#04282b",
    "text_secondary": "#3b5a58",
    "text_muted":    "#6b7e7d",
    "border":        "#e6f4f2",
    "border_light":  "#f1f7f6",
}

# ============================================
# 🔄 ACTIVE COLORS (mutable — changes on toggle)
# ============================================
COLORS = dict(DARK_COLORS)

# Current mode tracker
_current_mode = "dark"


def get_mode():
    """Return the current theme mode ('dark' or 'light')."""
    return _current_mode


def toggle_mode():
    """Toggle between dark and light mode. Returns the new mode string."""
    global _current_mode
    if _current_mode == "dark":
        _current_mode = "light"
        COLORS.update(LIGHT_COLORS)
        ctk.set_appearance_mode("light")
    else:
        _current_mode = "dark"
        COLORS.update(DARK_COLORS)
        ctk.set_appearance_mode("dark")

    # Re-apply treeview styling for the new colors
    setup_treeview_style()
    return _current_mode


# ============================================
# 🔤 FONTS
# ============================================
# Moderate readable sizes to avoid layout overflow while remaining legible
FONTS = {
    # Use a highly legible system font common on Linux/Windows/macOS.
    # DejaVu Sans is usually available on Linux; fall back to Arial where needed.
    "heading_xl":   ("DejaVu Sans", 36, "bold"),
    "heading_lg":   ("DejaVu Sans", 28, "bold"),
    "heading":      ("DejaVu Sans", 20, "bold"),
    "heading_md":   ("DejaVu Sans", 16, "bold"),
    "heading_sm":   ("DejaVu Sans", 14, "bold"),
    "body":         ("DejaVu Sans", 16),
    "body_sm":      ("DejaVu Sans", 14),
    "body_bold":    ("DejaVu Sans", 16, "bold"),
    "caption":      ("DejaVu Sans", 13),
    "button":       ("DejaVu Sans", 15, "bold"),
    "mono":         ("DejaVu Sans Mono", 13),
}


# ============================================
# 🎨 COMMON ENTRY STYLE (reusable dict)
# ============================================
ENTRY_STYLE = {
    "height": 52,
    "fg_color": COLORS["bg_input"],
    "border_color": COLORS["border"],
    "text_color": COLORS["text_primary"],
    "font": FONTS["body"],
    "corner_radius": 10,
}


def setup_treeview_style():
    """Configure ttk Treeview to match the current theme."""
    style = ttk.Style()
    style.theme_use("clam")

    style.configure(
        "Dark.Treeview",
        background=COLORS["bg_card"],
        foreground=COLORS["text_primary"],
        fieldbackground=COLORS["bg_card"],
        borderwidth=0,
        rowheight=56,
        font=FONTS["body"],
        padding=12,
    )

    style.configure(
        "Dark.Treeview.Heading",
        background=COLORS["bg_header"],
        foreground=COLORS["accent_light"],
        borderwidth=0,
        font=FONTS["body_bold"],
        padding=(8, 6),
    )

    style.map(
        "Dark.Treeview",
        background=[("selected", COLORS["accent"])],
        foreground=[("selected", "#ffffff")],
    )

    style.layout("Dark.Treeview", [
        ("Dark.Treeview.treearea", {"sticky": "nswe"})
    ])

    style.configure(
        "Dark.Vertical.TScrollbar",
        background=COLORS["bg_card"],
        troughcolor=COLORS["bg_dark"],
        borderwidth=0,
        arrowsize=0,
    )

    return style
