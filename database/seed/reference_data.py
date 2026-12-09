"""
reference_data.py
-----------------
Static reference data for the EKBI seed (Phase 3).

Everything here is **fictional but realistic** South African wholesale data:
departments, employees, customers, suppliers, product catalogue and the
document library. Names, towns, provinces, prices and VAT numbers are
invented for portfolio purposes.

Prices are in South African Rand (ZAR) and reflect typical 2025/2026
wholesale price points. `cost_price` is what Kamal Wholesale pays the
supplier; `unit_price` is what the customer pays.
"""

# ---------------------------------------------------------------------------
# 1. DEPARTMENTS  (7)
# ---------------------------------------------------------------------------
DEPARTMENTS = [
    # (code, name, description)
    ("EXE", "Executive Management", "Company strategy, governance and executive reporting"),
    ("SAL", "Sales", "Customer relationships, order capture and sales analysis"),
    ("WHD", "Warehouse & Distribution", "Stock holding, order fulfilment and logistics"),
    ("PRO", "Procurement", "Supplier sourcing, purchase orders and supplier performance"),
    ("FIN", "Finance", "Financial transactions, budgets and management accounts"),
    ("HRM", "Human Resources", "People administration, training and compliance"),
    ("IT",  "Information Technology", "Systems, support and data governance"),
]

# ---------------------------------------------------------------------------
# 2. USERS / EMPLOYEES  (12)  — one account per role type
# ---------------------------------------------------------------------------
# (employee_number, first, last, email, role, dept_code, phone)
USERS = [
    ("KW-001", "Aisha",   "Kamal",         "aisha.kamal@kamal.co.za",         "Administrator",        "EXE", "+27 11 555 0101"),
    ("KW-002", "Thabo",   "Mokoena",       "thabo.mokoena@kamal.co.za",       "Management",           "SAL", "+27 11 555 0102"),
    ("KW-003", "Priya",   "Naidoo",        "priya.naidoo@kamal.co.za",        "Management",           "FIN", "+27 11 555 0103"),
    ("KW-004", "Sipho",   "Dlamini",       "sipho.dlamini@kamal.co.za",       "Management",           "WHD", "+27 11 555 0104"),
    ("KW-005", "Lerato",  "Molefe",        "lerato.molefe@kamal.co.za",       "Analyst",              "FIN", "+27 11 555 0105"),
    ("KW-006", "Johan",   "van der Merwe", "johan.vandermerwe@kamal.co.za",   "Analyst",              "SAL", "+27 11 555 0106"),
    ("KW-007", "Naledi",  "Khumalo",       "naledi.khumalo@kamal.co.za",      "Department Employee",  "SAL", "+27 11 555 0107"),
    ("KW-008", "Mandla",  "Ngcobo",        "mandla.ngcobo@kamal.co.za",       "Department Employee",  "SAL", "+27 11 555 0108"),
    ("KW-009", "Fatima",  "Patel",         "fatima.patel@kamal.co.za",        "Department Employee",  "PRO", "+27 11 555 0109"),
    ("KW-010", "Pieter",  "Botha",         "pieter.botha@kamal.co.za",        "Department Employee",  "WHD", "+27 11 555 0110"),
    ("KW-011", "Zanele",  "Mthembu",       "zanele.mthembu@kamal.co.za",      "Department Employee",  "HRM", "+27 11 555 0111"),
    ("KW-012", "Kagiso",  "Mabena",        "kagiso.mabena@kamal.co.za",       "Department Employee",  "IT",  "+27 11 555 0112"),
]

# Demo passwords per role (hashed before storage — never stored in plain text)
DEMO_PASSWORDS = {
    "Administrator":       "KamalAdmin@2026",
    "Management":          "KamalManage@2026",
    "Analyst":             "KamalAnalyst@2026",
    "Department Employee": "KamalStaff@2026",
}

# ---------------------------------------------------------------------------
# 3. CUSTOMERS  (48)  — spazas, retailers, wholesalers, hospitality, institutions
# ---------------------------------------------------------------------------
# (name, type, province, city, credit_limit, payment_terms_days)
CUSTOMERS = [
    # Gauteng (20)
    ("Soweto Spaza & General Dealer",      "Spaza Shop",  "Gauteng",        "Soweto",         15000,  30),
    ("Alexandra Mini Market",              "Spaza Shop",  "Gauteng",        "Alexandra",      12000,  30),
    ("Tembisa Cash & Carry",               "Wholesaler",  "Gauteng",        "Tembisa",        80000,  45),
    ("Diepsloot Trading Store",            "Spaza Shop",  "Gauteng",        "Diepsloot",      10000,  30),
    ("Katlehong Supermarket",              "Retailer",    "Gauteng",        "Katlehong",      35000,  30),
    ("Mofolo Fresh Market",                "Retailer",    "Gauteng",        "Soweto",         40000,  30),
    ("Rosebank Gourmet Foods",             "Retailer",    "Gauteng",        "Johannesburg",  120000,  45),
    ("Sandton City Deli",                  "Hospitality", "Gauteng",        "Sandton",        90000,  30),
    ("Melville Bistro",                    "Hospitality", "Gauteng",        "Johannesburg",   45000,  30),
    ("Pretoria Central Wholesale",         "Wholesaler",  "Gauteng",        "Pretoria",      150000,  45),
    ("Atteridgeville General Dealer",      "Spaza Shop",  "Gauteng",        "Atteridgeville", 18000,  30),
    ("Mamelodi Shop & Save",               "Retailer",    "Gauteng",        "Mamelodi",       38000,  30),
    ("Soshanguve Traders",                 "Spaza Shop",  "Gauteng",        "Soshanguve",     14000,  30),
    ("Boksburg Hospitality Supplies",      "Hospitality", "Gauteng",        "Boksburg",       60000,  30),
    ("Benoni Food Market",                 "Retailer",    "Gauteng",        "Benoni",         42000,  30),
    ("Germiston Cash & Carry",             "Wholesaler",  "Gauteng",        "Germiston",      95000,  45),
    ("Kempton Park Mini Market",           "Spaza Shop",  "Gauteng",        "Kempton Park",   16000,  30),
    ("Krugersdorp Wholesale",              "Wholesaler",  "Gauteng",        "Krugersdorp",   110000,  45),
    ("Randburg Catering Co.",              "Hospitality", "Gauteng",        "Randburg",       75000,  30),
    ("Roodepoort Supermarket",             "Retailer",    "Gauteng",        "Roodepoort",     48000,  30),
    # KwaZulu-Natal (8)
    ("Durban Central Cash & Carry",        "Wholesaler",  "KwaZulu-Natal",  "Durban",        130000,  45),
    ("Umlazi Spaza Shop",                  "Spaza Shop",  "KwaZulu-Natal",  "Umlazi",         13000,  30),
    ("Pietermaritzburg Traders",           "Retailer",    "KwaZulu-Natal",  "Pietermaritzburg", 44000, 30),
    ("Chatsworth Mini Market",             "Retailer",    "KwaZulu-Natal",  "Chatsworth",     39000,  30),
    ("KwaMashu General Dealer",            "Spaza Shop",  "KwaZulu-Natal",  "KwaMashu",       15000,  30),
    ("Ballito Hospitality",                "Hospitality", "KwaZulu-Natal",  "Ballito",        58000,  30),
    ("Ladysmith Wholesale",                "Wholesaler",  "KwaZulu-Natal",  "Ladysmith",      88000,  45),
    ("Richards Bay Food Market",           "Retailer",    "KwaZulu-Natal",  "Richards Bay",   36000,  30),
    # Western Cape (6)
    ("Cape Town Central Distributors",     "Wholesaler",  "Western Cape",   "Cape Town",     140000,  45),
    ("Gugulethu Spaza Shop",               "Spaza Shop",  "Western Cape",   "Gugulethu",      14000,  30),
    ("Khayelitsha Trading Centre",         "Retailer",    "Western Cape",   "Khayelitsha",    41000,  30),
    ("Stellenbosch Deli",                  "Hospitality", "Western Cape",   "Stellenbosch",   52000,  30),
    ("Paarl Food Market",                  "Retailer",    "Western Cape",   "Paarl",          34000,  30),
    ("George Wholesale",                   "Wholesaler",  "Western Cape",   "George",         78000,  45),
    # Eastern Cape (5)
    ("Gqeberha Cash & Carry",              "Wholesaler",  "Eastern Cape",   "Gqeberha",       92000,  45),
    ("Mdantsane Spaza Shop",               "Spaza Shop",  "Eastern Cape",   "Mdantsane",      12500,  30),
    ("East London Food Market",            "Retailer",    "Eastern Cape",   "East London",    40000,  30),
    ("Mthatha Traders",                    "Retailer",    "Eastern Cape",   "Mthatha",        30000,  30),
    ("Makhanda Hospitality",               "Hospitality", "Eastern Cape",   "Makhanda",       35000,  30),
    # Mpumalanga (3)
    ("Mbombela Wholesale",                 "Wholesaler",  "Mpumalanga",     "Mbombela",       72000,  45),
    ("eMalahleni Cash & Carry",            "Retailer",    "Mpumalanga",     "eMalahleni",     46000,  30),
    ("Mbombela Hospitality",               "Hospitality", "Mpumalanga",     "Mbombela",       41000,  30),
    # Limpopo (3)
    ("Polokwane Distributors",             "Wholesaler",  "Limpopo",        "Polokwane",      76000,  45),
    ("Thohoyandou Spaza Shop",             "Spaza Shop",  "Limpopo",        "Thohoyandou",    11000,  30),
    ("Tzaneen Food Market",                "Retailer",    "Limpopo",        "Tzaneen",        32000,  30),
    # Free State (2)
    ("Bloemfontein Wholesale",             "Wholesaler",  "Free State",     "Bloemfontein",   84000,  45),
    ("Welkom Mini Market",                 "Retailer",    "Free State",     "Welkom",         28000,  30),
    # North West (1)
    ("Rustenburg Cash & Carry",            "Wholesaler",  "North West",     "Rustenburg",     68000,  45),
]

# Contact-person name pool (South African)
SA_FIRST_NAMES = [
    "Nomsa", "Thandi", "Sipho", "Lindiwe", "Bongani", "Nokuthula", "Mandla", "Refilwe",
    "Kagiso", "Ayanda", "Sibusiso", "Palesa", "Tshepo", "Zanele", "Lucky", "Portia",
    "Mpho", "Nandi", "Vusi", "Funeka", "Themba", "Boitumelo", "Sello", "Kefilwe",
    "Annelie", "Pieter", "Marie", "Jaco", "Celeste", "Ruan", "Marna", "Dirk",
]
SA_LAST_NAMES = [
    "Dlamini", "Nkosi", "Mokoena", "Khumalo", "Mahlangu", "Ngcobo", "Botha", "Pretorius",
    "van Wyk", "Smit", "Naidoo", "Pillay", "Patel", "Moodley", "Govender", "Kader",
    "Molefe", "Mabena", "Mthembu", "Ndlovu", "Maseko", "Mokoatsi", "Radebe", "Sithole",
    "Jacobs", "Adams", "Fortuin", "Petersen", "Arendse", "Davids", "Meyer", "Kruger",
]

# ---------------------------------------------------------------------------
# 4. SUPPLIERS  (15)
# ---------------------------------------------------------------------------
# (name, category, province, city, lead_time_days, reliability_score)
SUPPLIERS = [
    ("Cape Beverages Distributors",  "Beverages",             "Western Cape",  "Cape Town",     5,  94.5),
    ("Highland Beverage Co.",        "Beverages",             "Free State",    "Bloemfontein",  7,  88.0),
    ("KZN Snack Wholesalers",        "Snacks & Confectionery","KwaZulu-Natal", "Durban",        4,  91.5),
    ("Gauteng Fresh Produce",        "Grocery & Foods",       "Gauteng",       "Johannesburg",  3,  86.0),
    ("Vaal Valley Foods",            "Grocery & Foods",       "Gauteng",       "Vereeniging",   5,  90.0),
    ("Household Essentials",         "Household",             "KwaZulu-Natal", "Pinetown",      6,  83.5),
    ("National Cleaning Supplies",   "Cleaning",              "Gauteng",       "Krugersdorp",   4,  92.0),
    ("Personal Care Africa",         "Personal Care",         "Gauteng",       "Midrand",       6,  89.0),
    ("Baby & Child Distributors",    "Baby & Child",          "Western Cape",  "Bellville",     8,  87.5),
    ("Pet Food Wholesalers SA",      "Pet Care",              "Gauteng",       "Boksburg",      5,  85.0),
    ("Stationery Direct",            "Stationery",            "Gauteng",       "Pretoria",      3,  95.0),
    ("Coastal FMCG",                 "Health & Wellness",     "Eastern Cape",  "Gqeberha",      9,  79.5),
    ("Limpopo Traders",              "Snacks & Confectionery","Limpopo",       "Polokwane",     8,  74.0),
    ("North West Agri Supply",       "Grocery & Foods",       "North West",    "Rustenburg",    7,  81.0),
    ("Silverline Wholesale",         "Household",             "Gauteng",       "Springs",       6,  90.5),
]

# ---------------------------------------------------------------------------
# 5. PRODUCT CATEGORIES  (10)
# ---------------------------------------------------------------------------
CATEGORIES = [
    ("Beverages",             "Soft drinks, juices, tea, coffee and adult beverages"),
    ("Snacks & Confectionery","Chips, chocolates, sweets and biscuits"),
    ("Grocery & Foods",       "Maize meal, rice, tinned goods, sauces and fresh foods"),
    ("Household",             "Cleaning-in-home consumables, laundry and kitchenware"),
    ("Cleaning",              "Commercial and household cleaning chemicals and equipment"),
    ("Personal Care",         "Toiletries, cosmetics and hygiene products"),
    ("Baby & Child",          "Nappies, formula and baby toiletries"),
    ("Pet Care",              "Pet food, litter and accessories"),
    ("Stationery",            "Paper, pens, books and office supplies"),
    ("Health & Wellness",     "Vitamins, first aid and sanitising products"),
]

# ---------------------------------------------------------------------------
# 6. PRODUCT CATALOGUE  (82 SKUs)
# ---------------------------------------------------------------------------
# (sku, product_name, category, unit_of_measure, unit_price, cost_price, shelf_life_days, base_weight)
# base_weight controls how often a product is picked relative to other products.
PRODUCTS = [
    # --- Beverages (10) ---
    ("KW-BEV-001", "Coca-Cola 340ml Can",              "Beverages", "Unit",   12.50,   8.95,  365, 9),
    ("KW-BEV-002", "Coca-Cola 2 Litre",                "Beverages", "Unit",   29.99,  21.50,  365, 8),
    ("KW-BEV-003", "Fanta Orange 2 Litre",             "Beverages", "Unit",   28.99,  20.75,  365, 6),
    ("KW-BEV-004", "Sprite 2 Litre",                   "Beverages", "Unit",   28.99,  20.75,  365, 6),
    ("KW-BEV-005", "Castle Lager 340ml (6-pack)",      "Beverages", "Box",    89.99,  68.00,  180, 7),
    ("KW-BEV-006", "Black Label 340ml (6-pack)",       "Beverages", "Box",    92.99,  70.50,  180, 6),
    ("KW-BEV-007", "Appletiser 1.25 Litre",            "Beverages", "Unit",   42.99,  32.00,  270, 5),
    ("KW-BEV-008", "100% Fruit Juice Blend 2 Litre",   "Beverages", "Unit",   39.99,  28.50,  180, 5),
    ("KW-BEV-009", "Bonaqua 500ml (24-pack)",          "Beverages", "Box",   119.99,  88.00,  365, 7),
    ("KW-BEV-010", "Five Roses Tea 100 Teabags",       "Beverages", "Unit",   54.99,  41.00,  540, 8),
    # --- Snacks & Confectionery (10) ---
    ("KW-SNK-001", "Simba Chips 125g",                 "Snacks & Confectionery", "Unit",  11.95,   8.20, 180, 10),
    ("KW-SNK-002", "Lay's Chips 125g",                 "Snacks & Confectionery", "Unit",  12.49,   8.60, 180,  9),
    ("KW-SNK-003", "NikNaks 135g",                     "Snacks & Confectionery", "Unit",  12.95,   8.95, 180,  8),
    ("KW-SNK-004", "Cadbury Dairy Milk 90g",           "Snacks & Confectionery", "Unit",  24.99,  18.50, 270,  8),
    ("KW-SNK-005", "Beacon Sweeties 150g",             "Snacks & Confectionery", "Unit",  19.99,  14.20, 300,  6),
    ("KW-SNK-006", "Oreo Biscuits 154g",               "Snacks & Confectionery", "Unit",  22.99,  16.50, 270,  7),
    ("KW-SNK-007", "Bakers Tennis Biscuits 200g",      "Snacks & Confectionery", "Unit",  21.99,  15.80, 180,  7),
    ("KW-SNK-008", "Manhattan Toffee Chews 200g",      "Snacks & Confectionery", "Unit",  18.49,  13.20, 270,  5),
    ("KW-SNK-009", "Jelly Tots 150g",                  "Snacks & Confectionery", "Unit",  17.99,  12.80, 300,  5),
    ("KW-SNK-010", "Snickers Bar 50g",                 "Snacks & Confectionery", "Unit",  16.99,  12.00, 270,  6),
    # --- Grocery & Foods (12) ---
    ("KW-FDS-001", "Ace Maize Meal 5kg",               "Grocery & Foods", "Kg",    64.99,  49.00, 365, 11),
    ("KW-FDS-002", "Iwisa Maize Meal 5kg",             "Grocery & Foods", "Kg",    69.99,  53.00, 365, 10),
    ("KW-FDS-003", "White Star Maize Meal 2.5kg",      "Grocery & Foods", "Kg",    39.99,  30.00, 365, 10),
    ("KW-FDS-004", "Tastic Rice 2kg",                  "Grocery & Foods", "Kg",    54.99,  42.00, 540,  9),
    ("KW-FDS-005", "Koo Baked Beans 420g",             "Grocery & Foods", "Unit",  19.99,  14.50, 730,  8),
    ("KW-FDS-006", "All Gold Tomato Sauce 700g",       "Grocery & Foods", "Unit",  32.99,  24.50, 540,  8),
    ("KW-FDS-007", "Knorrox Stock Cubes 48s",          "Grocery & Foods", "Unit",  26.99,  19.50, 540,  7),
    ("KW-FDS-008", "Sasko Cake Flour 2.5kg",           "Grocery & Foods", "Kg",    34.99,  26.00, 365,  8),
    ("KW-FDS-009", "Spekko Rice 5kg",                  "Grocery & Foods", "Kg",    89.99,  68.00, 540,  7),
    ("KW-FDS-010", "Ina Paarman Braai Spice 200g",     "Grocery & Foods", "Unit",  44.99,  33.00, 540,  5),
    ("KW-FDS-011", "Mrs Balls Chutney 470g",           "Grocery & Foods", "Unit",  36.99,  27.50, 540,  6),
    ("KW-FDS-012", "Rainbow Chicken Portions 2kg",     "Grocery & Foods", "Kg",    99.99,  76.00,  30,  7),
    # --- Household (10) ---
    ("KW-HHD-001", "Sunlight Soap Bar 250g",           "Household", "Unit",   14.95,  10.50, 730,  9),
    ("KW-HHD-002", "Handy Andy 750ml",                 "Household", "Unit",   32.99,  24.00, 730,  8),
    ("KW-HHD-003", "Domestos 750ml",                   "Household", "Unit",   34.99,  25.50, 730,  8),
    ("KW-HHD-004", "Jik Bleach 750ml",                 "Household", "Unit",   28.99,  21.00, 730,  7),
    ("KW-HHD-005", "Aluminium Foil 5m",                "Household", "Unit",   24.99,  18.00, 1095, 6),
    ("KW-HHD-006", "Cling Wrap 20m",                   "Household", "Unit",   29.99,  22.00, 1095, 6),
    ("KW-HHD-007", "Dishwashing Liquid 750ml",         "Household", "Unit",   27.99,  20.00, 730,  8),
    ("KW-HHD-008", "Scouring Sponges 3-pack",          "Household", "Unit",   16.99,  12.00, 1095, 6),
    ("KW-HHD-009", "Laundry Powder 2kg",               "Household", "Unit",   59.99,  45.00, 730,  9),
    ("KW-HHD-010", "Fabric Softener 2 Litre",          "Household", "Unit",   49.99,  37.50, 540,  6),
    # --- Cleaning (8) ---
    ("KW-CLN-001", "Multipurpose Cleaner 5 Litre",     "Cleaning", "Litre",  79.99,  60.00, 730,  8),
    ("KW-CLN-002", "Pine Gel 5 Litre",                 "Cleaning", "Litre",  89.99,  67.00, 730,  7),
    ("KW-CLN-003", "Bleach 5 Litre",                   "Cleaning", "Litre",  69.99,  52.00, 730,  7),
    ("KW-CLN-004", "Floor Polish 5 Litre",             "Cleaning", "Litre",  99.99,  75.00, 730,  5),
    ("KW-CLN-005", "Toilet Cleaner 1 Litre",           "Cleaning", "Unit",   34.99,  26.00, 730,  6),
    ("KW-CLN-006", "Dishwashing Liquid 5 Litre",       "Cleaning", "Litre",  89.99,  67.00, 730,  6),
    ("KW-CLN-007", "Mop & Bucket Set",                 "Cleaning", "Unit",  149.99, 112.00, 1095, 4),
    ("KW-CLN-008", "Black Refuse Bags 50-pack",        "Cleaning", "Unit",   49.99,  37.00, 1095, 7),
    # --- Personal Care (10) ---
    ("KW-PC-001",  "Lux Soap Bar 175g",                "Personal Care", "Unit",  16.99,  12.20, 730,  8),
    ("KW-PC-002",  "Palmolive Shower Gel 250ml",       "Personal Care", "Unit",  39.99,  29.00, 730,  7),
    ("KW-PC-003",  "Head & Shoulders Shampoo 400ml",   "Personal Care", "Unit",  79.99,  60.00, 730,  7),
    ("KW-PC-004",  "Colgate Toothpaste 100ml",         "Personal Care", "Unit",  34.99,  26.00, 730,  8),
    ("KW-PC-005",  "Toothbrush 2-pack",                "Personal Care", "Unit",  29.99,  22.00, 1095, 6),
    ("KW-PC-006",  "Nivea Body Lotion 400ml",          "Personal Care", "Unit",  59.99,  45.00, 730, 6),
    ("KW-PC-007",  "Gillette Razor 2-pack",            "Personal Care", "Unit",  89.99,  68.00, 1095, 5),
    ("KW-PC-008",  "Roll-On Deodorant 50ml",           "Personal Care", "Unit",  29.99,  22.00, 540, 7),
    ("KW-PC-009",  "Petroleum Jelly 250ml",            "Personal Care", "Unit",  34.99,  26.00, 1095, 6),
    ("KW-PC-010",  "Glycerine Soap 6-pack",            "Personal Care", "Box",   39.99,  29.50, 730,  5),
    # --- Baby & Child (6) ---
    ("KW-BAB-001", "Pampers Nappies Newborn 36s",      "Baby & Child", "Unit", 199.99, 152.00, 730,  6),
    ("KW-BAB-002", "Pampers Nappies Size 4 40s",       "Baby & Child", "Unit", 219.99, 168.00, 730,  7),
    ("KW-BAB-003", "Infant Formula Stage 1 400g",      "Baby & Child", "Unit", 179.99, 138.00, 540,  5),
    ("KW-BAB-004", "Baby Soap 100g",                   "Baby & Child", "Unit",  22.99,  17.00, 730,  5),
    ("KW-BAB-005", "Baby Lotion 500ml",                "Baby & Child", "Unit",  49.99,  37.50, 730,  5),
    ("KW-BAB-006", "Baby Wipes 80-pack",               "Baby & Child", "Unit",  44.99,  33.50, 730,  6),
    # --- Pet Care (6) ---
    ("KW-PET-001", "Dog Food 10kg",                    "Pet Care", "Kg",    159.99, 121.00, 365,  6),
    ("KW-PET-002", "Premium Dog Food 7.5kg",           "Pet Care", "Kg",    189.99, 145.00, 365,  5),
    ("KW-PET-003", "Cat Food 7kg",                     "Pet Care", "Kg",    199.99, 152.00, 365,  5),
    ("KW-PET-004", "Cat Litter 10kg",                  "Pet Care", "Kg",     89.99,  68.00, 1095, 5),
    ("KW-PET-005", "Dog Chew Bones 5-pack",            "Pet Care", "Unit",   59.99,  45.00, 540,  4),
    ("KW-PET-006", "Pet Shampoo 500ml",                "Pet Care", "Unit",   49.99,  37.50, 730,  4),
    # --- Stationery (6) ---
    ("KW-STN-001", "A4 Copier Paper 500 Sheets",       "Stationery", "Unit",  69.99,  52.00, 1825,  6),
    ("KW-STN-002", "Ballpoint Pens 10-pack",           "Stationery", "Unit",  34.99,  26.00, 1825,  5),
    ("KW-STN-003", "Exercise Books 72-page 10-pack",   "Stationery", "Unit",  79.99,  60.00, 1825,  5),
    ("KW-STN-004", "Highlighters 4-pack",              "Stationery", "Unit",  39.99,  29.50, 1825,  4),
    ("KW-STN-005", "Stapler & Staples Set",            "Stationery", "Unit",  59.99,  45.00, 1825,  4),
    ("KW-STN-006", "DL Envelopes 100-pack",            "Stationery", "Unit",  49.99,  37.00, 1825,  4),
    # --- Health & Wellness (4) ---
    ("KW-HLT-001", "Vitamin C 1000mg 30 Tablets",      "Health & Wellness", "Unit",  59.99,  45.00, 730, 4),
    ("KW-HLT-002", "Multivitamin 60 Capsules",         "Health & Wellness", "Unit", 129.99,  99.00, 730, 4),
    ("KW-HLT-003", "Assorted Plasters 20-pack",        "Health & Wellness", "Unit",  24.99,  18.50, 1095, 4),
    ("KW-HLT-004", "Hand Sanitiser 500ml",             "Health & Wellness", "Unit",  39.99,  29.50, 730,  5),
]

# ---------------------------------------------------------------------------
# 7. SEASONALITY & DEMAND PROFILE
# ---------------------------------------------------------------------------
# Monthly demand multiplier for a South African wholesaler.
# December is the peak (festive season), with a smaller Easter bump in April
# and a mid-winter dip in June/July.
SEASONALITY = {
    1: 0.92, 2: 0.90, 3: 0.98, 4: 1.06, 5: 0.97, 6: 0.94,
    7: 0.92, 8: 0.96, 9: 1.00, 10: 1.05, 11: 1.10, 12: 1.28,
}

# Year-on-year growth applied to the base volume (2025 -> 2026)
YOY_GROWTH = 1.08

# Base number of sales transactions per month (before seasonality/growth)
BASE_SALES_PER_MONTH = 470

# Weekday weights (Mon..Sun). Wholesalers trade mostly Mon-Fri, half-day Saturday.
WEEKDAY_WEIGHTS = [1.15, 1.10, 1.05, 1.10, 1.28, 0.55, 0.14]

# Trading period covered by the seed data
PERIOD_START = (2025, 1)
PERIOD_END = (2026, 11)   # inclusive — data runs to the last completed month

# ---------------------------------------------------------------------------
# 8. KNOWLEDGE MANAGEMENT LIBRARY
# ---------------------------------------------------------------------------
DOCUMENT_CATEGORIES = [
    ("Policies",        "Company-wide policies approved by executive management"),
    ("Procedures",      "Step-by-step operating procedures and work instructions"),
    ("Reports",         "Monthly, quarterly and annual performance reports"),
    ("Contracts",       "Signed supplier and customer agreements"),
    ("Training",        "Training material and induction packs"),
    ("Meeting Minutes", "Minutes of management and departmental meetings"),
    ("Templates",       "Reusable document templates and forms"),
]

DOCUMENT_TAGS = [
    "POPIA", "Compliance", "Finance", "Sales", "Warehouse", "Procurement",
    "Human Resources", "IT", "Governance", "Training", "Template", "Audit",
    "2025", "2026", "Restricted", "Festive Season",
]

# (title, category, dept_code, access_level, lifecycle_status, tags)
DOCUMENTS = [
    ("POPIA Data Protection Policy",                 "Policies",        "IT",   "Public",      "Approved", ["POPIA", "Compliance", "Governance"]),
    ("Information Retention & Disposal Schedule",    "Policies",        "IT",   "Public",      "Approved", ["POPIA", "Governance", "Compliance"]),
    ("Document Control Procedure",                   "Procedures",      "IT",   "Department",  "Approved", ["Governance", "Compliance"]),
    ("Information Security Policy",                  "Policies",        "IT",   "Restricted",  "Approved", ["IT", "Governance", "Restricted"]),
    ("Sales Order Processing Procedure",             "Procedures",      "SAL",  "Department",  "Approved", ["Sales"]),
    ("Customer Credit Policy",                       "Policies",        "FIN",  "Department",  "Approved", ["Finance", "Sales"]),
    ("Debtors Collection Procedure",                 "Procedures",      "FIN",  "Department",  "Approved", ["Finance"]),
    ("Warehouse Stock Count Procedure",              "Procedures",      "WHD",  "Department",  "Approved", ["Warehouse"]),
    ("Stock Replenishment & Reorder Procedure",      "Procedures",      "WHD",  "Department",  "Approved", ["Warehouse"]),
    ("Supplier Onboarding & Vetting Policy",         "Policies",        "PRO",  "Department",  "Approved", ["Procurement", "Compliance"]),
    ("Purchase Order Approval Procedure",            "Procedures",      "PRO",  "Department",  "Approved", ["Procurement", "Finance"]),
    ("Health & Safety Policy",                       "Policies",        "WHD",  "Public",      "Approved", ["Compliance", "Warehouse"]),
    ("Ethics & Anti-Fraud Policy",                   "Policies",        "HRM",  "Public",      "Approved", ["Governance", "Compliance"]),
    ("Social Media & Communications Policy",         "Policies",        "HRM",  "Public",      "Approved", ["Human Resources"]),
    ("Leave & Attendance Policy",                    "Policies",        "HRM",  "Department",  "Approved", ["Human Resources"]),
    ("Budget Variance Report - Q3 2026",             "Reports",         "FIN",  "Department",  "Approved", ["Finance", "2026", "Audit"]),
    ("Budget Variance Report - Q4 2025",             "Reports",         "FIN",  "Department",  "Approved", ["Finance", "2025", "Audit"]),
    ("Monthly Sales Performance Report - Dec 2025",  "Reports",         "SAL",  "Department",  "Approved", ["Sales", "2025", "Festive Season"]),
    ("Monthly Sales Performance Report - Nov 2026",  "Reports",         "SAL",  "Department",  "Approved", ["Sales", "2026"]),
    ("Year-End Financial Report 2025",               "Reports",         "FIN",  "Restricted",  "Approved", ["Finance", "2025", "Audit", "Restricted"]),
    ("Inventory Turnover Analysis - 2025",           "Reports",         "WHD",  "Department",  "Approved", ["Warehouse", "2025"]),
    ("Supplier Performance Scorecard - 2025",        "Reports",         "PRO",  "Department",  "Approved", ["Procurement", "2025"]),
    ("Customer Profitability Analysis - 2026",       "Reports",         "FIN",  "Restricted",  "Approved", ["Finance", "2026", "Restricted"]),
    ("Festive Season Trading Plan 2026",             "Reports",         "SAL",  "Department",  "Draft",    ["Sales", "2026", "Festive Season"]),
    ("Kamal Wholesale BEE Certificate",              "Contracts",       "HRM",  "Restricted",  "Approved", ["Compliance", "Restricted"]),
    ("Supplier Agreement - Cape Beverages",          "Contracts",       "PRO",  "Restricted",  "Approved", ["Procurement", "Restricted"]),
    ("Supplier Agreement - KZN Snack Wholesalers",   "Contracts",       "PRO",  "Restricted",  "Approved", ["Procurement", "Restricted"]),
    ("Confidentiality Agreement Template",           "Templates",       "HRM",  "Department",  "Approved", ["Human Resources", "Template"]),
    ("New Employee Induction Pack",                  "Training",        "HRM",  "Department",  "Approved", ["Human Resources", "Training"]),
    ("POPIA Awareness Training Material",            "Training",        "HRM",  "Public",      "Approved", ["POPIA", "Training"]),
    ("Warehouse Safety Training Material",           "Training",        "WHD",  "Department",  "Approved", ["Warehouse", "Training"]),
    ("Sales Team Product Knowledge Guide",           "Training",        "SAL",  "Department",  "Approved", ["Sales", "Training"]),
    ("Management Meeting Minutes - Jan 2026",        "Meeting Minutes", "EXE",  "Department",  "Approved", ["Governance", "2026"]),
    ("Management Meeting Minutes - Jun 2026",        "Meeting Minutes", "EXE",  "Department",  "Approved", ["Governance", "2026"]),
    ("Management Meeting Minutes - Nov 2026",        "Meeting Minutes", "EXE",  "Department",  "Draft",    ["Governance", "2026"]),
    ("Departmental Meeting Minutes - Sales Q3 2026", "Meeting Minutes", "SAL",  "Department",  "Approved", ["Sales", "2026"]),
    ("Standard Purchase Order Template",             "Templates",       "PRO",  "Department",  "Approved", ["Procurement", "Template"]),
    ("Stock Count Sheet Template",                   "Templates",       "WHD",  "Department",  "Approved", ["Warehouse", "Template"]),
    ("Sales Quote Template",                         "Templates",       "SAL",  "Department",  "Approved", ["Sales", "Template"]),
    ("Incident Report Form Template",                "Templates",       "IT",   "Public",      "Approved", ["IT", "Template"]),
    ("Data Quality Policy",                          "Policies",        "IT",   "Public",      "Draft",    ["Governance", "IT", "Compliance"]),
    ("Kamal Wholesale Annual Report 2025",           "Reports",         "EXE",  "Public",      "Approved", ["Governance", "2025", "Audit"]),
]
