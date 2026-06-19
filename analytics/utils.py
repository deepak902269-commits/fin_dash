import pandas as pd
import openpyxl
import os
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
import io

def get_sheets_and_columns(file_path):
    ext = os.path.splitext(file_path)[1].lower()
    if ext == '.csv':
        try:
            df = pd.read_csv(file_path, nrows=5)
            cols = [str(c) for c in df.columns]
            return {'sheets': ['CSV'], 'columns': cols}
        except Exception as e:
            return {'sheets': [], 'columns': [], 'error': str(e)}
    elif ext in ['.xlsx', '.xls']:
        try:
            xl = pd.ExcelFile(file_path)
            sheets = xl.sheet_names
            df = pd.read_excel(file_path, sheet_name=sheets[0], nrows=5)
            cols = [str(c) for c in df.columns]
            return {'sheets': sheets, 'columns': cols}
        except Exception as e:
            return {'sheets': [], 'columns': [], 'error': str(e)}
    return {'sheets': [], 'columns': [], 'error': 'Unsupported file extension'}

def get_sheet_preview(file_path, sheet_name=None, nrows=10):
    ext = os.path.splitext(file_path)[1].lower()
    try:
        if ext == '.csv':
            df = pd.read_csv(file_path, nrows=nrows)
        elif ext in ['.xlsx', '.xls']:
            if not sheet_name:
                xl = pd.ExcelFile(file_path)
                sheet_name = xl.sheet_names[0]
            df = pd.read_excel(file_path, sheet_name=sheet_name, nrows=nrows)
        else:
            return None, "Unsupported file format"
            
        df = df.fillna('')
        headers = [str(c) for c in df.columns]
        rows = df.values.tolist()
        return {'headers': headers, 'rows': rows, 'columns': headers}, None
    except Exception as e:
        return None, str(e)

def generate_chart_image(file_path, sheet_name, chart_type, x_col, y_col=None, single_axis=False):
    ext = os.path.splitext(file_path)[1].lower()
    try:
        if ext == '.csv':
            df = pd.read_csv(file_path)
        elif ext in ['.xlsx', '.xls']:
            df = pd.read_excel(file_path, sheet_name=sheet_name)
        else:
            return None, "Unsupported file format"
    except Exception as e:
        return None, f"Error reading file: {str(e)}"
    
    if x_col not in df.columns:
        return None, f"Column '{x_col}' not found in sheet."
    if not single_axis and y_col and y_col not in df.columns:
        return None, f"Column '{y_col}' not found in sheet."

    plt.close('all')
    plt.style.use('seaborn-v0_8-whitegrid' if 'seaborn-v0_8-whitegrid' in plt.style.available else 'default')
    
    fig, ax = plt.subplots(figsize=(10, 6), dpi=150)
    colors = ['#1e3a8a', '#3b82f6', '#475569', '#0284c7', '#0f766e', '#d97706', '#64748b', '#4f46e5']
    
    title = f"{chart_type.capitalize()} Chart - {x_col}"
    if not single_axis and y_col:
        title += f" vs {y_col}"
        
    ax.set_title(title, fontsize=14, fontweight='bold', pad=15, color='#0f172a')
    
    try:
        if chart_type == 'histogram':
            col_data = pd.to_numeric(df[x_col], errors='coerce').dropna()
            if col_data.empty:
                return None, f"Selected column '{x_col}' does not contain numeric data required for Histogram."
            ax.hist(col_data, bins=15, color='#1e3a8a', edgecolor='#ffffff', alpha=0.85)
            ax.set_ylabel('Frequency', fontsize=11, fontweight='semibold')
            ax.set_xlabel(x_col, fontsize=11, fontweight='semibold')
            
        elif chart_type == 'pie':
            if single_axis or not y_col:
                counts = df[x_col].value_counts().head(10)
                ax.pie(counts, labels=counts.index, autopct='%1.1f%%', colors=colors, startangle=140, 
                       wedgeprops={'edgecolor': 'white', 'linewidth': 1})
            else:
                df_grouped = df.groupby(x_col)[y_col].sum().head(10)
                ax.pie(df_grouped, labels=df_grouped.index, autopct='%1.1f%%', colors=colors, startangle=140,
                       wedgeprops={'edgecolor': 'white', 'linewidth': 1})
            ax.axis('equal')
            
        elif chart_type == 'bar':
            if single_axis or not y_col:
                counts = df[x_col].value_counts().head(15)
                ax.bar(counts.index.astype(str), counts.values, color='#1e3a8a', edgecolor='#ffffff', width=0.6)
                ax.set_ylabel('Count', fontsize=11, fontweight='semibold')
            else:
                y_data = pd.to_numeric(df[y_col], errors='coerce')
                df_temp = pd.DataFrame({x_col: df[x_col].astype(str), y_col: y_data})
                df_grouped = df_temp.groupby(x_col)[y_col].sum().reset_index().head(15)
                ax.bar(df_grouped[x_col], df_grouped[y_col], color='#3b82f6', edgecolor='#ffffff', width=0.6)
                ax.set_ylabel(y_col, fontsize=11, fontweight='semibold')
                
            ax.set_xlabel(x_col, fontsize=11, fontweight='semibold')
            plt.xticks(rotation=45, ha='right')
            
        elif chart_type == 'line':
            if single_axis or not y_col:
                y_data = pd.to_numeric(df[x_col], errors='coerce').dropna()
                if y_data.empty:
                    return None, f"Selected column '{x_col}' does not contain numeric data."
                ax.plot(y_data.index, y_data.values, color='#1e3a8a', linewidth=2.5, marker='o', markersize=4)
                ax.set_xlabel('Index', fontsize=11, fontweight='semibold')
                ax.set_ylabel(x_col, fontsize=11, fontweight='semibold')
            else:
                y_data = pd.to_numeric(df[y_col], errors='coerce')
                df_sorted = pd.DataFrame({x_col: df[x_col], y_col: y_data}).dropna().sort_values(by=x_col)
                ax.plot(df_sorted[x_col].astype(str), df_sorted[y_col], color='#3b82f6', linewidth=2.5, marker='o', markersize=4)
                ax.set_xlabel(x_col, fontsize=11, fontweight='semibold')
                ax.set_ylabel(y_col, fontsize=11, fontweight='semibold')
                plt.xticks(rotation=45, ha='right')
                
        elif chart_type == 'scatter':
            if single_axis or not y_col:
                return None, "Scatter plot requires both X and Y axis columns."
            y_data = pd.to_numeric(df[y_col], errors='coerce')
            ax.scatter(df[x_col], y_data, color='#1e3a8a', alpha=0.75, edgecolors='none', s=50)
            ax.set_xlabel(x_col, fontsize=11, fontweight='semibold')
            ax.set_ylabel(y_col, fontsize=11, fontweight='semibold')
            plt.xticks(rotation=45, ha='right')
            
        else:
            return None, f"Unsupported chart type: {chart_type}"
            
    except Exception as e:
        plt.close(fig)
        return None, f"Plotting error: {str(e)}"

    plt.tight_layout()
    buf = io.BytesIO()
    plt.savefig(buf, format='png')
    plt.close(fig)
    buf.seek(0)
    return buf.getvalue(), None

def get_avail_years_months(file_path):
    ext = os.path.splitext(file_path)[1].lower()
    if ext not in ['.xlsx', '.xls']:
        return [2025], ['december']
    try:
        df = pd.read_excel(file_path, sheet_name='P&L Overall')
        years = df.iloc[2].values
        months = df.iloc[3].values
        
        avail_years = set()
        avail_months = []
        month_order = ['januari', 'februari', 'maart', 'april', 'mei', 'juni', 'juli', 'augustus', 'september', 'oktober', 'november', 'december']
        
        for idx in range(3, df.shape[1]):
            y = years[idx]
            m = str(months[idx]).strip().lower()
            if pd.isna(y) or pd.isna(m):
                continue
            try:
                avail_years.add(int(float(y)))
            except:
                continue
            if m in month_order and m not in avail_months:
                avail_months.append(m)
                
        avail_months.sort(key=lambda m: month_order.index(m))
        return sorted(list(avail_years)), avail_months
    except Exception as e:
        print("Error getting dynamics:", e)
        return [2025], ['december']

def calculate_cfo_data(file_path, year=2025, month='december'):
    try:
        xl = pd.ExcelFile(file_path)
        if 'P&L Overall' not in xl.sheet_names or 'Balance Sheet Overall' not in xl.sheet_names:
            return None
        df_pnl = pd.read_excel(file_path, sheet_name='P&L Overall')
        df_bs = pd.read_excel(file_path, sheet_name='Balance Sheet Overall')
    except Exception as e:
        print("Error loading sheets for P&L/BS:", e)
        return None
        
    years_pnl = df_pnl.iloc[2].values
    months_pnl = df_pnl.iloc[3].values
    
    month_order = ['januari', 'februari', 'maart', 'april', 'mei', 'juni', 'juli', 'augustus', 'september', 'oktober', 'november', 'december']
    try:
        selected_month_idx = month_order.index(month.lower())
    except ValueError:
        selected_month_idx = 11
        month = 'december'
        
    # Map column indices chronologically for current and prior years
    month_cols_curr = []
    month_cols_prio = []
    
    for idx in range(3, df_pnl.shape[1]):
        y = years_pnl[idx]
        m = str(months_pnl[idx]).strip().lower()
        if pd.isna(y) or pd.isna(m):
            continue
        try:
            y_int = int(float(y))
        except:
            continue
            
        if m in month_order:
            m_idx = month_order.index(m)
            if y_int == year:
                if m_idx <= selected_month_idx:
                    month_cols_curr.append((m_idx, idx))
            elif y_int == year - 1:
                if m_idx <= selected_month_idx:
                    month_cols_prio.append((m_idx, idx))
                    
    month_cols_curr.sort()
    month_cols_prio.sort()
    
    if not month_cols_curr:
        return None
        
    curr_mtd_cols = [idx for m_idx, idx in month_cols_curr if m_idx == selected_month_idx]
    if not curr_mtd_cols:
        return None
    mtd_col_curr = curr_mtd_cols[0]
    ytd_cols_curr = [idx for m_idx, idx in month_cols_curr]
    
    prio_mtd_cols = [idx for m_idx, idx in month_cols_prio if m_idx == selected_month_idx]
    mtd_col_prio = prio_mtd_cols[0] if prio_mtd_cols else None
    ytd_cols_prio = [idx for m_idx, idx in month_cols_prio]

    # Helper function to find row by label in column 1 (Unnamed: 1) or column 0
    def find_row_idx(df, label):
        for idx, val in enumerate(df.iloc[:, 1]):
            if pd.notna(val) and str(val).strip().lower() == label.lower():
                return idx
        for idx, val in enumerate(df.iloc[:, 1]):
            if pd.notna(val) and label.lower() in str(val).strip().lower():
                return idx
        for idx, val in enumerate(df.iloc[:, 0]):
            if pd.notna(val) and label.lower() in str(val).strip().lower():
                return idx
        return None
        
    def get_val(df, row_idx, col_idx):
        if row_idx is None or col_idx is None:
            return 0.0
        val = df.iloc[row_idx, col_idx]
        try:
            return float(val) if pd.notna(val) else 0.0
        except:
            return 0.0
            
    def get_sum(df, row_idx, col_indices):
        return sum(get_val(df, row_idx, c) for c in col_indices)

    # Map P&L Rows
    pnl_rows = {
        'TURNOVER': find_row_idx(df_pnl, 'TURNOVER'),
        'PURCHASE MATERIALS': find_row_idx(df_pnl, 'PURCHASE MATERIALS'),
        'MARGIN': find_row_idx(df_pnl, 'MARGIN'),
        'OPERATIONAL REVENUE': find_row_idx(df_pnl, 'OPERATIONAL REVENUE'),
        'GOODS AND SERVICES': find_row_idx(df_pnl, 'GOODS AND SERVICES'),
        'TOTAL REMUNERATIONS': find_row_idx(df_pnl, 'TOTAL REMUNERATIONS'),
        'OTHER OPERATING COSTS': find_row_idx(df_pnl, 'OTHER OPERATING COSTS'),
        'EBITDA': find_row_idx(df_pnl, 'EBITDA'),
        'AMORTISATIONS AND DEPRECIATIONS': find_row_idx(df_pnl, 'AMORTISATIONS AND DEPRECIATIONS'),
        'EBIT': find_row_idx(df_pnl, 'EBIT'),
        'NET RESULT': find_row_idx(df_pnl, 'NET RESULT')
    }
    
    pnl_mtd = {}
    pnl_ytd = {}
    pnl_mtd_prio = {}
    pnl_ytd_prio = {}
    
    for key, r_idx in pnl_rows.items():
        pnl_mtd[key] = get_val(df_pnl, r_idx, mtd_col_curr)
        pnl_ytd[key] = get_sum(df_pnl, r_idx, ytd_cols_curr)
        pnl_mtd_prio[key] = get_val(df_pnl, r_idx, mtd_col_prio) if mtd_col_prio else 0.0
        pnl_ytd_prio[key] = get_sum(df_pnl, r_idx, ytd_cols_prio) if ytd_cols_prio else 0.0
        
    # Re-calculate margins and EBITDA percentages
    pnl_mtd['MARGIN %'] = (pnl_mtd['MARGIN'] / pnl_mtd['TURNOVER']) if pnl_mtd['TURNOVER'] != 0 else 0.0
    pnl_ytd['MARGIN %'] = (pnl_ytd['MARGIN'] / pnl_ytd['TURNOVER']) if pnl_ytd['TURNOVER'] != 0 else 0.0
    pnl_mtd['EBITDA %'] = (pnl_mtd['EBITDA'] / pnl_mtd['TURNOVER']) if pnl_mtd['TURNOVER'] != 0 else 0.0
    pnl_ytd['EBITDA %'] = (pnl_ytd['EBITDA'] / pnl_ytd['TURNOVER']) if pnl_ytd['TURNOVER'] != 0 else 0.0

    # Calculate growth rates
    revenue_mtd_growth = (pnl_mtd['TURNOVER'] - pnl_mtd_prio['TURNOVER']) / pnl_mtd_prio['TURNOVER'] if pnl_mtd_prio['TURNOVER'] != 0 else 0.0
    revenue_ytd_growth = (pnl_ytd['TURNOVER'] - pnl_ytd_prio['TURNOVER']) / pnl_ytd_prio['TURNOVER'] if pnl_ytd_prio['TURNOVER'] != 0 else 0.0

    # Operating Expenses (GOODS AND SERVICES sub-rows)
    expenses_rows = {
        'RENT BUILDING AND MATERIALS': find_row_idx(df_pnl, 'RENT BUILDING AND MATERIALS'),
        'MAINTENANCE BUILDINGS AND EQUIPMENT': find_row_idx(df_pnl, 'MAINTENANCE BUILDINGS AND EQUIPMENT'),
        'OFFICE COSTS & UTILITIES': find_row_idx(df_pnl, 'OFFICE COSTS & UTILITIES'),
        'FUEL COSTS': find_row_idx(df_pnl, 'FUEL COSTS'),
        'INSURANCE': find_row_idx(df_pnl, 'INSURANCE'),
        'COMMISSIONS': find_row_idx(df_pnl, 'COMMISSIONS'),
        'THIRD PARTY COSTS': find_row_idx(df_pnl, 'THIRD PARTY COSTS'),
        'OTHER COST': find_row_idx(df_pnl, 'OTHER COST'),
        'MARKETING': find_row_idx(df_pnl, 'MARKETING')
    }
    
    expenses_ytd = {}
    for name, r_idx in expenses_rows.items():
        val = abs(get_sum(df_pnl, r_idx, ytd_cols_curr))
        expenses_ytd[name] = {'value': val}
        
    # Turnover/sales breakdowns
    sales_rows = {
        'Intercompany performance services': find_row_idx(df_pnl, 'Intercompany performance services'),
        'Sales Intercompany material': find_row_idx(df_pnl, 'Sales Intercompany material'),
        'Sales Projects general': find_row_idx(df_pnl, 'Sales Projects general'),
        'Sales - Other invoices': find_row_idx(df_pnl, 'Sales - Other invoices'),
        'Projects in progress': find_row_idx(df_pnl, 'Projects in progress'),
        'Produced Fixed Assets': find_row_idx(df_pnl, 'Produced Fixed Assets')
    }
    
    intercompany_sales = {}
    for name, r_idx in sales_rows.items():
        if r_idx is not None:
            val = get_sum(df_pnl, r_idx, ytd_cols_curr)
            intercompany_sales[name] = {'value': val}

    # Balance Sheet Calculations
    years_bs = df_bs.iloc[2].values
    months_bs = df_bs.iloc[3].values
    
    month_cols_bs_curr = []
    for idx in range(3, df_bs.shape[1]):
        y = years_bs[idx]
        m = str(months_bs[idx]).strip().lower()
        if pd.isna(y) or pd.isna(m):
            continue
        try:
            y_int = int(float(y))
        except:
            continue
        if m in month_order and y_int == year:
            m_idx = month_order.index(m)
            if m_idx <= selected_month_idx:
                month_cols_bs_curr.append((m_idx, idx))
                
    month_cols_bs_curr.sort()
    
    if not month_cols_bs_curr:
        return None
        
    bs_mtd_cols = [idx for m_idx, idx in month_cols_bs_curr if m_idx == selected_month_idx]
    if not bs_mtd_cols:
        return None
    mtd_col_bs = bs_mtd_cols[0]
    
    # Locate Balance Sheet rows
    bs_rows = {
        'CURRENT_ASSETS': find_row_idx(df_bs, '29/58 - Current Assets'),
        'CASH': find_row_idx(df_bs, '54/58 - Cash at Bank and in Hand'),
        'DEBTORS': find_row_idx(df_bs, '40 - Trade Debtors'),
        'PAYABLES': find_row_idx(df_bs, '42/48 - Amounts Payable Within One Year'),
        'DEBTS': find_row_idx(df_bs, '44 - Trade Debts'),
        'STOCKS': find_row_idx(df_bs, '30/36 - Stocks')
    }
    
    bs_vals = {}
    for key, r_idx in bs_rows.items():
        bs_vals[key] = get_val(df_bs, r_idx, mtd_col_bs)
        
    # Liquidity Calculations
    current_ratio = bs_vals['CURRENT_ASSETS'] / bs_vals['PAYABLES'] if bs_vals['PAYABLES'] != 0 else 0.0
    quick_ratio = (bs_vals['CASH'] + bs_vals['DEBTORS']) / bs_vals['PAYABLES'] if bs_vals['PAYABLES'] != 0 else 0.0
    dso = (bs_vals['DEBTORS'] / pnl_ytd['TURNOVER']) * 365 if pnl_ytd['TURNOVER'] != 0 else 0.0
    
    all_bs_col_indices = [idx for m_idx, idx in month_cols_bs_curr]
    avg_debts = sum(get_val(df_bs, bs_rows['DEBTS'], c) for c in all_bs_col_indices) / len(all_bs_col_indices)
    avg_stocks = sum(get_val(df_bs, bs_rows['STOCKS'], c) for c in all_bs_col_indices) / len(all_bs_col_indices)
    avg_cogs = sum(abs(get_val(df_pnl, pnl_rows['PURCHASE MATERIALS'], c)) for c in ytd_cols_curr) / len(ytd_cols_curr)
    
    dpo = avg_debts / (avg_stocks + avg_cogs) * 365 if (avg_stocks + avg_cogs) != 0 else 0.0
    
    # Cash month-by-month balance list
    cash_trend = []
    for m_idx, idx in month_cols_bs_curr:
        month_name = month_order[m_idx]
        short_name = month_name[:3] + "/" + str(year)[2:]
        val = get_val(df_bs, bs_rows['CASH'], idx)
        cash_trend.append((short_name, val))
        
    # Receivables Aging (pulled from AR sheet)
    aging = []
    try:
        df_ar = pd.read_excel(file_path, sheet_name='AR')
        ar_row_idx = None
        for idx in range(2, df_ar.shape[0]):
            y_val = df_ar.iloc[idx, 1]
            m_val = str(df_ar.iloc[idx, 2]).strip().lower()
            if pd.isna(y_val) or pd.isna(m_val):
                continue
            try:
                y_val_int = int(float(y_val))
            except:
                continue
            if y_val_int == year and m_val == month.lower():
                ar_row_idx = idx
                break
                
        if ar_row_idx is not None:
            buckets = [('At Date', 9), ('1-30', 10), ('31-60', 11), ('61-90', 12), ('91-120', 13), ('Older', 14)]
            for label, col_idx in buckets:
                val = df_ar.iloc[ar_row_idx, col_idx]
                val_float = float(val) if pd.notna(val) else 0.0
                aging.append((label, val_float))
        else:
            aging = [('At Date', 0.0), ('1-30', 0.0), ('31-60', 0.0), ('61-90', 0.0), ('91-120', 0.0), ('Older', 0.0)]
    except Exception as e:
        print("Error reading AR sheet:", e)
        aging = [('At Date', 0.0), ('1-30', 0.0), ('31-60', 0.0), ('61-90', 0.0), ('91-120', 0.0), ('Older', 0.0)]
        
    return {
        'revenue_mtd': pnl_mtd['TURNOVER'],
        'revenue_mtd_growth': revenue_mtd_growth,
        'revenue_ytd': pnl_ytd['TURNOVER'],
        'revenue_ytd_growth': revenue_ytd_growth,
        'pnl_mtd': pnl_mtd,
        'pnl_ytd': pnl_ytd,
        'expenses_ytd': expenses_ytd,
        'intercompany_sales': intercompany_sales,
        'quick_ratio': quick_ratio,
        'current_ratio': current_ratio,
        'dso': dso,
        'dpo': dpo,
        'cash_trend': cash_trend,
        'aging_receivables': aging,
        'bs_vals': bs_vals
    }

def generate_financial_chart_image(file_path, sheet_name, year, chart_type, target_metric):
    try:
        wb = openpyxl.load_workbook(file_path, data_only=True)
        if sheet_name not in wb.sheetnames:
            return None, f"Sheet '{sheet_name}' not found."
            
        ws = wb[sheet_name]
        
        def get_val(r, c):
            return ws.cell(row=r, column=c).value
            
        metric_row_idx = None
        # Clean query label
        search_metric = target_metric.replace('_', ' ')
        
        for r in range(1, 300):
            for col in [1, 2, 3]:
                val = ws.cell(row=r, column=col).value
                if val and str(val).strip().lower() == search_metric.lower():
                    metric_row_idx = r
                    break
            if metric_row_idx:
                break
        
        if not metric_row_idx:
            for r in range(1, 300):
                for col in [1, 2, 3]:
                    val = ws.cell(row=r, column=col).value
                    if val and search_metric.lower() in str(val).strip().lower():
                        metric_row_idx = r
                        break
                if metric_row_idx:
                    break
                    
        month_order = ['januari', 'februari', 'maart', 'april', 'mei', 'juni', 'juli', 'augustus', 'september', 'oktober', 'november', 'december']
        month_cols = []
        for c in range(4, 45):
            y_val = ws.cell(row=4, column=c).value
            m_val = str(ws.cell(row=5, column=c).value).strip().lower()
            if not y_val or not m_val:
                continue
            try:
                y_val_int = int(float(y_val))
            except:
                continue
            if y_val_int == year and m_val in month_order:
                month_cols.append((month_order.index(m_val), c, m_val))
                
        month_cols.sort()
        
        if not month_cols:
            return None, f"No month columns resolved for Year {year}."

        plt.close('all')
        plt.style.use('seaborn-v0_8-whitegrid' if 'seaborn-v0_8-whitegrid' in plt.style.available else 'default')
        fig, ax = plt.subplots(figsize=(10, 6), dpi=150)
        
        if target_metric.endswith('breakdown'):
            labels = []
            values = []
            if 'p&l' in sheet_name.lower():
                if 'turnover' in target_metric.lower() or 'revenue' in target_metric.lower():
                    sales_names = [
                        'Intercompany performance services', 'Sales Intercompany material',
                        'Sales Projects general', 'Sales - Other invoices',
                        'Projects in progress', 'Produced Fixed Assets'
                    ]
                    for name in sales_names:
                        r_idx = None
                        for r in range(1, 300):
                            for col in [1, 2, 3]:
                                v = ws.cell(row=r, column=col).value
                                if v and str(v).strip().lower() == name.lower():
                                    r_idx = r
                                    break
                            if r_idx:
                                break
                        if r_idx:
                            val = sum(float(ws.cell(row=r_idx, column=c).value or 0) for _, c, _ in month_cols)
                            labels.append(name)
                            values.append(val)
                else:
                    exp_names = [
                        'RENT BUILDING AND MATERIALS', 'MAINTENANCE BUILDINGS AND EQUIPMENT',
                        'OFFICE COSTS & UTILITIES', 'FUEL COSTS', 'INSURANCE', 'COMMISSIONS',
                        'THIRD PARTY COSTS', 'OTHER COST', 'MARKETING'
                    ]
                    for name in exp_names:
                        r_idx = None
                        for r in range(1, 300):
                            for col in [1, 2, 3]:
                                v = ws.cell(row=r, column=col).value
                                if v and str(v).strip().lower() == name.lower():
                                    r_idx = r
                                    break
                            if r_idx:
                                break
                        if r_idx:
                            val = sum(abs(float(ws.cell(row=r_idx, column=c).value or 0)) for _, c, _ in month_cols)
                            labels.append(name.replace(' BUILDINGS AND EQUIPMENT', '').replace(' BUILDING AND MATERIALS', ''))
                            values.append(val)
            else:
                search_labels = [
                    ('Cash', '54/58 - Cash at Bank and in Hand'),
                    ('Debtors', '40 - Trade Debtors'),
                    ('Stocks', '30/36 - Stocks')
                ]
                for disp_label, query in search_labels:
                    r_idx = None
                    for r in range(1, 300):
                        for col in [1, 2, 3]:
                            v = ws.cell(row=r, column=col).value
                            if v and query.lower() in str(v).strip().lower():
                                r_idx = r
                                break
                        if r_idx:
                            break
                    if r_idx:
                        last_col = month_cols[-1][1]
                        val = float(ws.cell(row=r_idx, column=last_col).value or 0)
                        labels.append(disp_label)
                        values.append(abs(val))
                        
            colors = ['#1e3a8a', '#3b82f6', '#475569', '#0284c7', '#0f766e', '#d97706', '#64748b', '#4f46e5', '#334155']
            ax.pie(values, labels=labels, autopct='%1.1f%%', colors=colors, startangle=140,
                   wedgeprops={'edgecolor': 'white', 'linewidth': 1})
            ax.axis('equal')
            ax.set_title(f"{year} YTD Category Breakdown", fontsize=14, fontweight='bold', pad=15, color='#0f172a')
            
        else:
            if not metric_row_idx:
                return None, f"Financial metric row '{search_metric}' not found."
                
            x_labels = [m_name[:3].capitalize() for _, _, m_name in month_cols]
            y_values = []
            for _, c, _ in month_cols:
                val = ws.cell(row=metric_row_idx, column=c).value
                y_values.append(float(val or 0))
                
            if chart_type == 'line':
                ax.plot(x_labels, y_values, color='#1e3a8a', linewidth=2.5, marker='o', markersize=6)
            elif chart_type == 'bar':
                ax.bar(x_labels, y_values, color='#3b82f6', edgecolor='#ffffff', width=0.5)
            else:
                return None, "Only Line and Bar charts are supported for trend lines."
                
            ax.set_ylabel('Amount ($)', fontsize=11, fontweight='semibold')
            ax.set_xlabel('Months', fontsize=11, fontweight='semibold')
            ax.set_title(f"{search_metric} Trend - {year}", fontsize=14, fontweight='bold', pad=15, color='#0f172a')
            plt.xticks(rotation=0)
            
        plt.tight_layout()
        buf = io.BytesIO()
        plt.savefig(buf, format='png')
        plt.close(fig)
        buf.seek(0)
        return buf.getvalue(), None
        
    except Exception as e:
        print("Financial chart plotting error:", e)
        return None, str(e)
