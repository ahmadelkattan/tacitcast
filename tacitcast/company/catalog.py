"""Operational master data. Quantities in the simulator are whole cases."""

DEPOTS = ("North", "South", "East", "West")
# ERP code, WMS bin code, description, storage, pack, lost sale, leftover, relative demand
ITEMS = (
    ("J01", "CX-37", "Orange press", "chilled", 12, 9.40, 4.20, 1.65),
    ("J02", "CX-18", "Apple press", "chilled", 12, 8.90, 3.80, 1.34),
    ("J03", "CX-51", "Berry blend", "chilled", 8, 10.50, 5.10, 0.96),
    ("J04", "CX-26", "Pear and ginger", "chilled", 8, 10.10, 4.90, 0.85),
    ("J05", "DS-40", "Mango juice", "ambient", 24, 8.50, 1.40, 1.20),
    ("J06", "DS-93", "Apple juice", "ambient", 24, 8.10, 1.35, 1.15),
    ("S01", "DR-54", "Oat bites", "ambient", 16, 5.40, 0.80, 0.91),
    ("S02", "DR-28", "Crisp squares", "ambient", 20, 5.10, 0.75, 0.84),
    ("S03", "DR-66", "Seed crackers", "ambient", 20, 5.60, 0.90, 0.73),
    ("S04", "DR-12", "Fruit strips", "ambient", 16, 5.80, 0.95, 0.71),
)
SKUS = [row[0] for row in ITEMS]
CUSTOMERS = [d[0] + f"{n:02}" for d in DEPOTS for n in range(1, 16)]
LINES = [
    "Fill A" if item[3] == "chilled" else "Fill B" if item[0].startswith("J") else "Pack"
    for item in ITEMS
]


def stores():
    for i, customer in enumerate(CUSTOMERS):
        region, local = divmod(i, 15)
        if local < 7:
            banner = "Orvinne" if local < 5 else "Drellio"
            yield customer, DEPOTS[region], "supermarket", banner
        else:
            kind = "grocery" if local < 11 else "kiosk"
            yield customer, DEPOTS[region], kind, ""
