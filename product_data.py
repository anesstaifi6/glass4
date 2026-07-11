products = [
# � Mirrors
{"name": "Classic Mirror 120x80", "category": "Mirrors", "price": 180000, "quantity": 15, "barcode": "300001", "description": "Elegant frameless mirror, ideal for bedrooms and living rooms"},
{"name": "Round Vanity Mirror", "category": "Mirrors", "price": 95000, "quantity": 22, "barcode": "300002", "description": "Decorative round mirror with a polished edge"},
{"name": "Slim Wall Mirror", "category": "Mirrors", "price": 120000, "quantity": 18, "barcode": "300003", "description": "Modern slim mirror for hallway and entryway styling"},

# 🪟 Glass Panels
{"name": "Tempered Glass Panel 8mm", "category": "Panels", "price": 240000, "quantity": 10, "barcode": "300004", "description": "Safety tempered panel for partitions and doors"},
{"name": "Frosted Glass Panel", "category": "Panels", "price": 260000, "quantity": 8, "barcode": "300005", "description": "Privacy glass with a soft frosted finish"},
{"name": "Tinted Glass Sheet", "category": "Panels", "price": 220000, "quantity": 12, "barcode": "300006", "description": "Stylish tinted glass for modern interiors"},

# 🚪 Doors & Partitions
{"name": "Sliding Glass Door", "category": "Doors", "price": 420000, "quantity": 7, "barcode": "300007", "description": "Premium sliding door for wardrobes and offices"},
{"name": "Shower Glass Door", "category": "Doors", "price": 380000, "quantity": 9, "barcode": "300008", "description": "Water-resistant frameless shower enclosure"},
{"name": "Office Glass Partition", "category": "Doors", "price": 350000, "quantity": 6, "barcode": "300009", "description": "Modern partition for private workspaces"},

# 🪞 Decorative Glass
{"name": "Crystal Shelf", "category": "Decor", "price": 85000, "quantity": 20, "barcode": "300010", "description": "Clear glass shelf with polished corners"},
{"name": "Glass Candle Holder", "category": "Decor", "price": 30000, "quantity": 35, "barcode": "300011", "description": "Handcrafted glass candle holder"},
{"name": "Decorative Glass Vase", "category": "Decor", "price": 55000, "quantity": 25, "barcode": "300012", "description": "Elegant vase for luxury interior decoration"},

# 🧰 Hardware
{"name": "Glass Clamp Set", "category": "Hardware", "price": 18000, "quantity": 40, "barcode": "300013", "description": "Stainless steel clamps for glass installations"},
{"name": "Silicone Sealant", "category": "Hardware", "price": 12000, "quantity": 50, "barcode": "300014", "description": "High-quality sealant for waterproof joints"},
{"name": "Glass Handle", "category": "Hardware", "price": 9000, "quantity": 60, "barcode": "300015", "description": "Minimalist handle for glass cabinets"},

# 🧽 Maintenance
{"name": "Glass Cleaner 1L", "category": "Maintenance", "price": 15000, "quantity": 30, "barcode": "300016", "description": "Professional cleaner for mirrors and windows"},
{"name": "Microfiber Cloth Pack", "category": "Maintenance", "price": 8000, "quantity": 45, "barcode": "300017", "description": "Lint-free cloths for polished glass surfaces"},
{"name": "Polishing Kit", "category": "Maintenance", "price": 25000, "quantity": 24, "barcode": "300018", "description": "Complete kit for scratch-free glass finishing"}
]
from models.product_model import ProductModel

for p in products:
    ProductModel.add_product(p)

print("✅ Glass store products inserted successfully")
