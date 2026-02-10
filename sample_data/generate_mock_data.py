"""
Generate 8 mock CSV files with intentional data quality errors.
Each file contains realistic PE portfolio data with:
  - Missing values
  - Duplicate records
  - Format inconsistencies (dates, casing, codes)
  - Outliers (extreme numeric values)
  - Misclassified / wrong-column data
  - Stale dates (>18 months old)
  - Referential gaps (IDs that don't resolve)
"""

import csv
import random
import os
from datetime import datetime, timedelta

random.seed(42)
OUT_DIR = os.path.dirname(os.path.abspath(__file__))

def rand_date(start_year=2024, end_year=2025):
    d = datetime(start_year, 1, 1) + timedelta(days=random.randint(0, (end_year - start_year) * 365))
    return d.strftime("%Y-%m-%d")

def stale_date():
    d = datetime(2022, 1, 1) + timedelta(days=random.randint(0, 180))
    return d.strftime("%Y-%m-%d")

def bad_date_format(d_str):
    """Convert YYYY-MM-DD to MM/DD/YYYY"""
    parts = d_str.split("-")
    return f"{parts[1]}/{parts[2]}/{parts[0]}"

COMPANIES = [
    "Acme Corp", "Beta LLC", "Gamma Holdings", "Delta Systems", "Epsilon Tech",
    "Zeta Industries", "Theta Partners", "Iota Group", "Kappa Ventures", "Lambda Co",
    "Sigma Dynamics", "Omega Solutions", "Alpha Services", "Nu Manufacturing", "Rho Energy",
    "Phi Logistics", "Chi Analytics", "Psi Healthcare", "Tau Retail", "Upsilon Foods"
]
SEGMENTS = ["Enterprise", "Mid-Market", "SMB", "Startup", "Government"]
STATES = ["CA", "NY", "TX", "FL", "IL", "WA", "MA", "CO", "GA", "OH", "PA", "NC", "AZ", "VA", "NJ"]
CITIES = ["San Francisco", "New York", "Austin", "Miami", "Chicago", "Seattle", "Boston", "Denver",
          "Atlanta", "Columbus", "Philadelphia", "Charlotte", "Phoenix", "Richmond", "Newark"]


# ─────────────────────────────────────────────
# 1. Customer Accounts
# ─────────────────────────────────────────────
def gen_customer_accounts():
    rows = []
    for i in range(1, 151):
        cid = f"CUST-{i:04d}"
        name = random.choice(COMPANIES) + f" #{i}"
        segment = random.choice(SEGMENTS)
        ltv = round(random.uniform(5000, 500000), 2)
        churn_risk = round(random.uniform(0, 1), 3)
        acct_open = rand_date(2020, 2024)
        last_activity = rand_date(2024, 2025)
        revenue_ytd = round(random.uniform(10000, 2000000), 2)
        state = random.choice(STATES)
        status = random.choice(["Active", "Active", "Active", "Churned", "Suspended"])

        # --- Inject errors ---
        # Missing values (~8% of rows)
        if i in (3, 17, 29, 44, 58, 73, 91, 105, 122, 138, 145):
            ltv = ""
        if i in (8, 33, 67, 99, 130):
            segment = ""
        if i in (12, 55, 88, 140):
            last_activity = ""

        # Duplicates: rows 20 and 21 are identical
        if i == 21:
            rows.append(rows[-1].copy())
            continue
        # Rows 80 and 81
        if i == 81:
            rows.append(rows[-1].copy())
            continue

        # Outlier: absurd LTV
        if i == 47:
            ltv = 99999999.99
        if i == 112:
            revenue_ytd = 875000000.00  # $875M for a single customer

        # Format inconsistency: date format
        if i in (5, 22, 36, 61, 78, 103, 119, 142):
            acct_open = bad_date_format(acct_open)
        if i in (14, 40, 90, 125):
            last_activity = bad_date_format(last_activity) if last_activity else ""

        # Casing inconsistency
        if i in (10, 50, 95):
            segment = segment.upper()
        if i in (25, 70):
            status = status.lower()

        # Stale dates
        if i in (15, 60, 100, 135):
            last_activity = stale_date()

        # Misclassified: numeric value in segment
        if i == 77:
            segment = "42"

        # Referential gap: invalid state
        if i in (30, 85):
            state = "ZZ"

        rows.append([cid, name, segment, ltv, churn_risk, acct_open, last_activity, revenue_ytd, state, status])

    with open(os.path.join(OUT_DIR, "customer_accounts.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["customer_id", "customer_name", "customer_segment", "customer_ltv",
                     "churn_risk_score", "account_open_date", "last_activity_date",
                     "revenue_ytd", "state", "account_status"])
        w.writerows(rows)


# ─────────────────────────────────────────────
# 2. Facilities
# ─────────────────────────────────────────────
def gen_facilities():
    types = ["Office", "Warehouse", "Retail", "Data Center", "Manufacturing"]
    rows = []
    for i in range(1, 101):
        fid = f"FAC-{i:03d}"
        name = f"Facility {random.choice(['Alpha','Bravo','Charlie','Delta','Echo','Foxtrot','Golf'])} {i}"
        ftype = random.choice(types)
        city = random.choice(CITIES)
        state = random.choice(STATES)
        sqft = random.randint(2000, 150000)
        lease_monthly_rent = round(random.uniform(5000, 200000), 2)
        lease_start = rand_date(2019, 2023)
        lease_end = rand_date(2025, 2028)
        occupancy_pct = round(random.uniform(40, 100), 1)
        property_tax_annual = round(random.uniform(10000, 500000), 2)

        # --- Inject errors ---
        # Missing values
        if i in (4, 19, 38, 57, 74, 92):
            lease_monthly_rent = ""
        if i in (11, 45, 78):
            sqft = ""
        if i in (23, 66):
            occupancy_pct = ""

        # Outlier: absurd sqft
        if i == 33:
            sqft = 98000000  # 98M sqft
        if i == 67:
            lease_monthly_rent = 45000000.00  # $45M/month

        # Duplicates
        if i == 51:
            rows.append(rows[-1].copy())
            continue

        # Date format inconsistency
        if i in (7, 28, 55, 83):
            lease_start = bad_date_format(lease_start)
        if i in (15, 42, 70):
            lease_end = bad_date_format(lease_end)

        # Stale lease_start
        if i in (9, 36, 88):
            lease_start = "2018-03-15"

        # Occupancy > 100% (error)
        if i == 44:
            occupancy_pct = 112.5
        if i == 71:
            occupancy_pct = -5.0

        # Misclassified: text in numeric column
        if i == 60:
            property_tax_annual = "N/A"

        # Referential gap: invalid state
        if i in (25, 80):
            state = "XX"

        # Casing
        if i in (12, 47, 90):
            ftype = ftype.lower()

        rows.append([fid, name, ftype, city, state, sqft, lease_monthly_rent,
                     lease_start, lease_end, occupancy_pct, property_tax_annual])

    with open(os.path.join(OUT_DIR, "facilities.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["facility_id", "facility_name", "facility_type", "city", "state",
                     "sqft_area", "lease_monthly_rent", "lease_start_date", "lease_end_date",
                     "occupancy_pct", "property_tax_annual"])
        w.writerows(rows)


# ─────────────────────────────────────────────
# 3. Invoices
# ─────────────────────────────────────────────
def gen_invoices():
    rows = []
    for i in range(1, 201):
        inv_id = f"INV-{i:05d}"
        cust_id = f"CUST-{random.randint(1, 150):04d}"
        invoice_date = rand_date(2024, 2025)
        due_date = rand_date(2024, 2025)
        amount = round(random.uniform(500, 250000), 2)
        sales_tax = round(amount * random.uniform(0.05, 0.12), 2)
        total = round(amount + sales_tax, 2)
        status = random.choice(["Paid", "Paid", "Outstanding", "Overdue", "Voided"])
        payment_date = rand_date(2024, 2025) if status == "Paid" else ""
        sales_rep = random.choice(["J. Smith", "A. Johnson", "M. Williams", "R. Brown", "L. Davis", "K. Wilson"])

        # --- Inject errors ---
        # Missing values
        if i in (5, 23, 47, 89, 134, 167, 188):
            amount = ""
            sales_tax = ""
            total = ""
        if i in (12, 56, 101, 155):
            cust_id = ""
        if i in (30, 78, 145):
            due_date = ""

        # Duplicates
        if i == 71:
            rows.append(rows[-1].copy())
            continue
        if i == 142:
            rows.append(rows[-1].copy())
            continue

        # Outlier
        if i == 38:
            amount = 78500000.00
            total = 85465000.00
        if i == 163:
            sales_tax = -5000.00  # negative tax

        # Date format inconsistency
        if i in (8, 33, 66, 99, 128, 175):
            invoice_date = bad_date_format(invoice_date)
        if i in (18, 52, 110, 190):
            due_date = bad_date_format(due_date) if due_date else ""

        # Stale
        if i in (15, 80, 120, 180):
            invoice_date = stale_date()

        # Referential gap: customer doesn't exist
        if i in (22, 95, 160):
            cust_id = f"CUST-{random.randint(500, 999):04d}"

        # Misclassified: text in amount
        if i == 55:
            amount = "TBD"
            total = "TBD"

        # Casing inconsistency
        if i in (10, 50, 130):
            status = status.upper()

        rows.append([inv_id, cust_id, invoice_date, due_date, amount, sales_tax, total,
                     status, payment_date, sales_rep])

    with open(os.path.join(OUT_DIR, "invoices.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["invoice_id", "customer_id", "invoice_date", "due_date", "sales_amount",
                     "sales_tax", "invoice_total", "invoice_status", "payment_date", "sales_rep"])
        w.writerows(rows)


# ─────────────────────────────────────────────
# 4. Orders
# ─────────────────────────────────────────────
def gen_orders():
    products = ["Widget A", "Widget B", "Service Plan Pro", "Service Plan Basic",
                "License Enterprise", "License Standard", "Hardware Kit", "Consulting Package",
                "Support Annual", "Add-on Module"]
    rows = []
    for i in range(1, 181):
        oid = f"ORD-{i:05d}"
        cust_id = f"CUST-{random.randint(1, 150):04d}"
        order_date = rand_date(2024, 2025)
        product = random.choice(products)
        qty = random.randint(1, 500)
        unit_cost = round(random.uniform(10, 5000), 2)
        order_total = round(qty * unit_cost, 2)
        revenue_recognized = round(order_total * random.uniform(0.5, 1.0), 2)
        status = random.choice(["Completed", "Completed", "Pending", "Shipped", "Cancelled", "Returned"])
        ship_date = rand_date(2024, 2025) if status in ("Completed", "Shipped") else ""

        # --- Inject errors ---
        if i in (6, 28, 54, 87, 123, 156):
            qty = ""
            order_total = ""
        if i in (14, 62, 110):
            cust_id = ""
        if i in (35, 95, 145):
            product = ""

        # Duplicates
        if i == 90:
            rows.append(rows[-1].copy())
            continue
        if i == 170:
            rows.append(rows[-1].copy())
            continue

        # Outliers
        if i == 42:
            unit_cost = 999999.99
            order_total = qty * 999999.99 if qty else 999999.99
        if i == 130:
            qty = -50  # negative quantity

        # Date inconsistency
        if i in (10, 40, 75, 115, 160):
            order_date = bad_date_format(order_date)
        if i in (20, 55, 100, 150):
            ship_date = bad_date_format(ship_date) if ship_date else ""

        # Stale
        if i in (18, 70, 140):
            order_date = stale_date()

        # Referential gap
        if i in (25, 80, 135):
            cust_id = f"CUST-{random.randint(500, 999):04d}"

        # Casing
        if i in (8, 48, 98):
            status = status.lower()

        # Misclassified
        if i == 60:
            revenue_recognized = "see_notes"

        rows.append([oid, cust_id, order_date, product, qty, unit_cost, order_total,
                     revenue_recognized, status, ship_date])

    with open(os.path.join(OUT_DIR, "orders.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["order_id", "customer_id", "order_date", "product_name", "quantity",
                     "unit_cost", "order_total", "revenue_recognized", "order_status", "ship_date"])
        w.writerows(rows)


# ─────────────────────────────────────────────
# 5. Employees
# ─────────────────────────────────────────────
def gen_employees():
    first_names = ["James", "Mary", "Robert", "Patricia", "John", "Jennifer", "Michael", "Linda",
                   "David", "Elizabeth", "William", "Barbara", "Richard", "Susan", "Joseph", "Jessica",
                   "Thomas", "Sarah", "Christopher", "Karen"]
    last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
                  "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson",
                  "Thomas", "Taylor", "Moore", "Jackson", "Martin"]
    departments = ["Engineering", "Sales", "Marketing", "Finance", "Operations", "HR", "Legal", "Product"]
    titles = ["Analyst", "Associate", "Manager", "Senior Manager", "Director", "VP", "SVP"]
    rows = []
    for i in range(1, 121):
        eid = f"EMP-{i:04d}"
        fname = random.choice(first_names)
        lname = random.choice(last_names)
        dept = random.choice(departments)
        title = random.choice(titles)
        hire_date = rand_date(2018, 2024)
        salary = round(random.uniform(45000, 250000), 2)
        comp_bonus = round(salary * random.uniform(0, 0.3), 2)
        headcount_status = random.choice(["Active", "Active", "Active", "Terminated", "On Leave"])
        turnover_risk = round(random.uniform(0, 1), 2)
        manager_id = f"EMP-{random.randint(1, 20):04d}" if i > 20 else ""

        # --- Inject errors ---
        if i in (3, 22, 45, 68, 89, 105):
            salary = ""
        if i in (10, 37, 74, 100):
            dept = ""
        if i in (15, 55, 88):
            hire_date = ""

        # Duplicates
        if i == 31:
            rows.append(rows[-1].copy())
            continue
        if i == 91:
            rows.append(rows[-1].copy())
            continue

        # Outliers
        if i == 50:
            salary = 12500000.00  # $12.5M salary
        if i == 78:
            comp_bonus = -15000.00  # negative bonus

        # Date inconsistency
        if i in (7, 30, 56, 80, 110):
            hire_date = bad_date_format(hire_date) if hire_date else ""

        # Stale
        if i in (12, 42, 95):
            hire_date = "2015-01-15"

        # Misclassified
        if i == 63:
            turnover_risk = "HIGH"

        # Casing
        if i in (8, 40, 85):
            headcount_status = headcount_status.upper()
        if i in (18, 60):
            dept = dept.lower()

        # Referential gap: manager doesn't exist
        if i in (35, 70, 115):
            manager_id = f"EMP-{random.randint(500, 999):04d}"

        rows.append([eid, fname, lname, dept, title, hire_date, salary, comp_bonus,
                     headcount_status, turnover_risk, manager_id])

    with open(os.path.join(OUT_DIR, "employees.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["employee_id", "first_name", "last_name", "department", "title",
                     "hire_date", "salary_annual", "comp_bonus", "headcount_status",
                     "turnover_risk_score", "manager_employee_id"])
        w.writerows(rows)


# ─────────────────────────────────────────────
# 6. Inventory
# ─────────────────────────────────────────────
def gen_inventory():
    categories = ["Raw Materials", "Finished Goods", "Work in Progress", "Packaging", "Spare Parts"]
    warehouses = ["WH-East", "WH-West", "WH-Central", "WH-South", "WH-North"]
    rows = []
    for i in range(1, 161):
        sku = f"SKU-{i:05d}"
        name = f"Item {random.choice(['Alpha','Beta','Gamma','Delta','Epsilon','Zeta','Eta','Theta'])} {i}"
        category = random.choice(categories)
        warehouse = random.choice(warehouses)
        qty_on_hand = random.randint(0, 10000)
        unit_cost_inventory = round(random.uniform(1, 500), 2)
        inventory_value = round(qty_on_hand * unit_cost_inventory, 2)
        reorder_point = random.randint(10, 500)
        last_count_date = rand_date(2024, 2025)
        supplier_id = f"SUP-{random.randint(1, 80):03d}"
        days_on_hand = random.randint(5, 180)

        # --- Inject errors ---
        if i in (5, 25, 52, 80, 110, 143):
            qty_on_hand = ""
            inventory_value = ""
        if i in (15, 48, 95, 135):
            unit_cost_inventory = ""
        if i in (30, 72, 120):
            supplier_id = ""

        # Duplicates
        if i == 61:
            rows.append(rows[-1].copy())
            continue
        if i == 131:
            rows.append(rows[-1].copy())
            continue

        # Outliers
        if i == 40:
            qty_on_hand = 9999999  # 10M units
        if i == 100:
            unit_cost_inventory = 450000.00  # $450K per unit
        if i == 150:
            days_on_hand = -30  # negative

        # Date inconsistency
        if i in (8, 35, 65, 105, 145):
            last_count_date = bad_date_format(last_count_date)

        # Stale
        if i in (20, 58, 88, 140):
            last_count_date = stale_date()

        # Referential gap
        if i in (33, 77, 115):
            supplier_id = f"SUP-{random.randint(500, 999):03d}"

        # Casing
        if i in (12, 55, 90):
            category = category.upper()

        # Misclassified
        if i == 70:
            reorder_point = "AUTO"

        rows.append([sku, name, category, warehouse, qty_on_hand, unit_cost_inventory,
                     inventory_value, reorder_point, last_count_date, supplier_id, days_on_hand])

    with open(os.path.join(OUT_DIR, "inventory.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["sku", "item_name", "inventory_category", "warehouse_location",
                     "quantity_on_hand", "unit_cost_inventory", "inventory_value",
                     "reorder_point", "last_count_date", "supplier_id", "days_on_hand"])
        w.writerows(rows)


# ─────────────────────────────────────────────
# 7. Suppliers
# ─────────────────────────────────────────────
def gen_suppliers():
    supplier_names = [
        "Global Parts Inc", "FastShip Logistics", "Precision Metals Co", "EcoPackaging Ltd",
        "Summit Electronics", "Apex Chemical Supply", "CoreTech Components", "Atlas Raw Materials",
        "ProSource Industrial", "Vertex Solutions", "Northstar Fabrication", "Pacific Trading Co",
        "Continental Supply", "Titan Warehousing", "Oakwood Materials", "ClearView Optics",
        "RapidFill Services", "Evergreen Supplies", "Coastal Commodities", "Metro Industrial"
    ]
    payment_terms = ["Net 30", "Net 45", "Net 60", "Net 90", "COD"]
    rows = []
    for i in range(1, 81):
        sid = f"SUP-{i:03d}"
        name = supplier_names[i % len(supplier_names)] + (f" #{i}" if i > len(supplier_names) else "")
        contact = f"{random.choice(['John','Jane','Mike','Sara','Tom','Lisa'])} {random.choice(['Doe','Roe','Moe','Lee','Kim'])}"
        email = contact.lower().replace(" ", ".") + f"@{name.split()[0].lower()}.com"
        state = random.choice(STATES)
        terms = random.choice(payment_terms)
        cogs_ytd = round(random.uniform(50000, 5000000), 2)
        on_time_delivery_pct = round(random.uniform(70, 99.5), 1)
        contract_start = rand_date(2021, 2024)
        contract_end = rand_date(2025, 2027)
        risk_rating = random.choice(["Low", "Low", "Medium", "Medium", "High"])
        ap_balance = round(random.uniform(0, 500000), 2)

        # --- Inject errors ---
        if i in (4, 18, 33, 52, 68):
            cogs_ytd = ""
        if i in (9, 30, 55):
            email = ""
        if i in (14, 44, 72):
            on_time_delivery_pct = ""

        # Duplicates
        if i == 41:
            rows.append(rows[-1].copy())
            continue

        # Outliers
        if i == 25:
            cogs_ytd = 890000000.00  # $890M
        if i == 60:
            on_time_delivery_pct = 145.0  # >100%
        if i == 75:
            ap_balance = -250000.00  # negative

        # Date inconsistency
        if i in (6, 22, 48, 70):
            contract_start = bad_date_format(contract_start)
        if i in (11, 38, 65):
            contract_end = bad_date_format(contract_end)

        # Stale
        if i in (8, 35, 58):
            contract_end = "2023-06-30"  # expired

        # Invalid email format
        if i == 20:
            email = "not-an-email"
        if i == 50:
            email = "missing@"

        # Casing
        if i in (7, 28, 62):
            terms = terms.upper()
        if i in (15, 45):
            risk_rating = risk_rating.lower()

        # Referential gap: invalid state
        if i in (12, 56):
            state = "QQ"

        rows.append([sid, name, contact, email, state, terms, cogs_ytd,
                     on_time_delivery_pct, contract_start, contract_end, risk_rating, ap_balance])

    with open(os.path.join(OUT_DIR, "suppliers.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["supplier_id", "supplier_name", "contact_name", "contact_email", "state",
                     "payment_terms", "cogs_ytd", "on_time_delivery_pct", "contract_start_date",
                     "contract_end_date", "risk_rating", "ap_balance_outstanding"])
        w.writerows(rows)


# ─────────────────────────────────────────────
# 8. Receivables
# ─────────────────────────────────────────────
def gen_receivables():
    rows = []
    for i in range(1, 141):
        ar_id = f"AR-{i:05d}"
        inv_id = f"INV-{random.randint(1, 200):05d}"
        cust_id = f"CUST-{random.randint(1, 150):04d}"
        invoice_amount = round(random.uniform(1000, 300000), 2)
        amount_paid = round(invoice_amount * random.uniform(0, 1), 2)
        ar_balance = round(invoice_amount - amount_paid, 2)
        invoice_date = rand_date(2024, 2025)
        due_date = rand_date(2024, 2025)
        days_outstanding = random.randint(0, 120)
        aging_bucket = random.choice(["Current", "1-30 Days", "31-60 Days", "61-90 Days", "90+ Days"])
        collection_status = random.choice(["On Track", "On Track", "At Risk", "In Collections", "Written Off"])

        # --- Inject errors ---
        if i in (4, 22, 48, 75, 102, 128):
            ar_balance = ""
        if i in (11, 40, 85, 115):
            amount_paid = ""
        if i in (18, 58, 95):
            aging_bucket = ""

        # Duplicates
        if i == 51:
            rows.append(rows[-1].copy())
            continue
        if i == 111:
            rows.append(rows[-1].copy())
            continue

        # Outliers
        if i == 30:
            invoice_amount = 65000000.00  # $65M
            ar_balance = 65000000.00
        if i == 90:
            days_outstanding = -15  # negative
        if i == 120:
            amount_paid = invoice_amount * 2.5  # paid more than owed
            ar_balance = round(invoice_amount - amount_paid, 2)

        # Date inconsistency
        if i in (7, 33, 60, 88, 125):
            invoice_date = bad_date_format(invoice_date)
        if i in (14, 45, 72, 100):
            due_date = bad_date_format(due_date)

        # Stale
        if i in (10, 55, 105):
            invoice_date = stale_date()
            due_date = stale_date()

        # Referential gap
        if i in (20, 65, 130):
            inv_id = f"INV-{random.randint(500, 999):05d}"
        if i in (25, 70, 135):
            cust_id = f"CUST-{random.randint(500, 999):04d}"

        # Casing
        if i in (8, 42, 98):
            collection_status = collection_status.upper()
        if i in (15, 62):
            aging_bucket = aging_bucket.lower()

        # Misclassified
        if i == 78:
            days_outstanding = "pending"

        rows.append([ar_id, inv_id, cust_id, invoice_amount, amount_paid, ar_balance,
                     invoice_date, due_date, days_outstanding, aging_bucket, collection_status])

    with open(os.path.join(OUT_DIR, "receivables.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ar_record_id", "invoice_id", "customer_id", "invoice_amount",
                     "amount_paid", "ar_balance_receivable", "invoice_date", "due_date",
                     "days_outstanding", "aging_bucket", "collection_status"])
        w.writerows(rows)


# ─────────────────────────────────────────────
if __name__ == "__main__":
    gen_customer_accounts()
    gen_facilities()
    gen_invoices()
    gen_orders()
    gen_employees()
    gen_inventory()
    gen_suppliers()
    gen_receivables()
    print("Generated 8 CSV files in", OUT_DIR)
