# Fin Dash CFO Portal - Financial Analytics Platform

Fin Dash is a professional financial analytics platform that allows users to upload spreadsheets (.xlsx, .xls, .csv), preview worksheets, and generate custom data visualizations (Bar, Line, Pie, Scatter, Histogram) with flexible single/dual axis options.

Additionally, Fin Dash automatically detects Odoo financial reports containing Profit & Loss (P&L) and Balance Sheet (BS) data to render a unified, interactive **CFO Dashboard**.

## Features

- **User Authentication:** Session-based user registration, sign in, and sign out to secure financial datasets and visualizations.
- **Dynamic Chart Builder:** Visualizes datasets using Matplotlib with customizable colors, layout settings, and single-axis (distribution) or dual-axis controls.
- **Unified CFO Dashboard:**
  - **Income Statement (P&L) Tab:** Display MTD/YTD revenue metrics with growth indicators, comparative P&L tables, expense YTD doughnut charts, and intercompany performance columns.
  - **Balance Sheet & Liquidity Tab:** Track critical cash ratios (Current Ratio, Quick Ratio, DSO, DPO), cash-at-bank monthly trends, receivables aging distribution, and net working capital.
- **History Log & Export:** View previously uploaded sheets and download generated visualizations directly as PNG images.

## Technology Stack

- **Backend:** Django 4.2.11, Python 3.12+
- **Database:** SQLite
- **Libraries:** Pandas, Matplotlib, OpenPyXL
- **Frontend:** HTML5, CSS3, Bootstrap 5 (Professional Office Corporate Light Theme), Chart.js (interactive client charts), FontAwesome

## Setup Instructions

### 1. Prerequisites
Ensure you have Python (version 3.10 or higher) installed on your system.

### 2. Navigate to Project Directory
Ensure you are in the project folder:
```bash
cd finpulse
```

### 3. Install Dependencies
Install the required packages using pip:
```bash
pip install -r ../requirements.txt
```

### 4. Create Database Tables
Run migrations to build the SQLite database schemas:
```bash
python manage.py migrate
```

### 5. Pre-populate the Database (Seeding)
Run the seeding script to create a default user account, upload the Odoo P&L spreadsheet, and add a sample chart to the history:
```bash
python seed_db.py
```
*Seeded user credentials:*
- **Username:** `cfo_user`
- **Password:** `password123`

### 6. Run the Local Server
Start the development server:
```bash
python manage.py runserver
```

Open your browser and navigate to:
[http://127.0.0.1:8000/](http://127.0.0.1:8000/)

## How to Test the CFO Dashboard
1. Sign in using the seeded credentials (`cfo_user` / `password123`).
2. The uploaded file `Odoo P&L (zonder analytics)_v2.xlsx` will already be active.
3. Click the prominent **Open CFO Dashboard** button at the top of the portal.
4. Toggle between the **Income Statement (P&L)** tab and the **Balance Sheet & Liquidity** tab to interact with tables, metrics, and animated Chart.js graphs.
