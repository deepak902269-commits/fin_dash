from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.core.files.base import ContentFile
from django.contrib import messages
import os

from .models import UploadedFile, SavedChart
from .forms import UserRegistrationForm, FileUploadForm
from .utils import get_sheets_and_columns, get_sheet_preview, generate_chart_image, get_avail_years_months, calculate_cfo_data, generate_financial_chart_image

def register_view(request):
    if request.user.is_authenticated:
        return redirect('portal')
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, "Account created successfully. You can now sign in.")
            return redirect('login')
    else:
        form = UserRegistrationForm()
    return render(request, 'register.html', {'form': form})

def login_view(request):
    if request.user.is_authenticated:
        return redirect('portal')
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f"Welcome, {username}!")
                return redirect('portal')
        messages.error(request, "Incorrect username or password.")
    else:
        form = AuthenticationForm()
    return render(request, 'login.html', {'form': form})

def logout_view(request):
    logout(request)
    messages.info(request, "Signed out successfully.")
    return redirect('login')

@login_required
def portal_view(request):
    selected_file_id = request.GET.get('file_id')
    selected_sheet = request.GET.get('sheet')
    
    file_obj = None
    sheets = []
    columns = []
    preview_data = None
    preview_error = None
    is_cfo_file = False
    years_list = []
    
    # Handle File Upload
    if request.method == 'POST':
        upload_form = FileUploadForm(request.POST, request.FILES)
        if upload_form.is_valid():
            uploaded_file = request.FILES['file']
            file_instance = UploadedFile(
                user=request.user,
                file=uploaded_file,
                filename=uploaded_file.name
            )
            file_instance.save()
            messages.success(request, f"File '{uploaded_file.name}' processed successfully!")
            return redirect(f"{request.path}?file_id={file_instance.id}")
    else:
        upload_form = FileUploadForm()
        
    if selected_file_id:
        file_obj = get_object_or_404(UploadedFile, id=selected_file_id, user=request.user)
        info = get_sheets_and_columns(file_obj.file.path)
        if 'error' in info:
            preview_error = info['error']
        else:
            sheets = info['sheets']
            columns = info['columns']
            
            # Check if this qualifies for specialized CFO Dashboard (P&L and BS sheets present)
            if 'P&L Overall' in sheets and 'Balance Sheet Overall' in sheets:
                is_cfo_file = True
                sheets = [s for s in sheets if s in ['P&L Overall', 'Balance Sheet Overall']]
            
            # Select first sheet by default
            if sheets and not selected_sheet:
                selected_sheet = sheets[0]
                
            years_list = []
            if is_cfo_file:
                years_list, _ = get_avail_years_months(file_obj.file.path)
                
            if selected_sheet:
                preview_info, err = get_sheet_preview(file_obj.file.path, selected_sheet)
                if err:
                    preview_error = err
                else:
                    preview_data = preview_info

    user_files = UploadedFile.objects.filter(user=request.user).order_by('-uploaded_at')

    context = {
        'upload_form': upload_form,
        'user_files': user_files,
        'selected_file_id': selected_file_id,
        'selected_sheet': selected_sheet,
        'file_obj': file_obj,
        'sheets': sheets,
        'columns': columns,
        'preview_data': preview_data,
        'preview_error': preview_error,
        'is_cfo_file': is_cfo_file,
        'years_list': years_list
    }
    return render(request, 'portal.html', context)

@login_required
def delete_file_view(request, file_id):
    file_obj = get_object_or_404(UploadedFile, id=file_id, user=request.user)
    if file_obj.file:
        if os.path.exists(file_obj.file.path):
            os.remove(file_obj.file.path)
    file_obj.delete()
    messages.success(request, "File removed.")
    return redirect('portal')

@login_required
def generate_chart_action_view(request):
    if request.method == 'POST':
        file_id = request.POST.get('file_id')
        sheet_name = request.POST.get('sheet_name')
        chart_type = request.POST.get('chart_type')
        
        file_obj = get_object_or_404(UploadedFile, id=file_id, user=request.user)
        
        is_financial = sheet_name in ['P&L Overall', 'Balance Sheet Overall']
        
        if is_financial:
            reporting_year = int(request.POST.get('reporting_year', 2025))
            financial_metric = request.POST.get('financial_metric', 'TURNOVER')
            
            img_bytes, err = generate_financial_chart_image(
                file_obj.file.path,
                sheet_name,
                reporting_year,
                chart_type,
                financial_metric
            )
            
            if err:
                messages.error(request, f"Generation error: {err}")
                return redirect(f"/?file_id={file_id}&sheet={sheet_name}")
                
            chart_title = f"{sheet_name} - {financial_metric.replace('_', ' ').upper()} ({reporting_year})"
            
            chart_instance = SavedChart(
                user=request.user,
                uploaded_file=file_obj,
                title=chart_title,
                chart_type=chart_type,
                sheet_name=sheet_name,
                x_column=f"Year: {reporting_year}",
                y_column=financial_metric
            )
            filename_suffix = financial_metric
        else:
            x_col = request.POST.get('x_col')
            y_col = request.POST.get('y_col')
            single_axis = request.POST.get('single_axis') == 'true' or request.POST.get('single_axis') == 'on'
            
            img_bytes, err = generate_chart_image(
                file_obj.file.path,
                sheet_name,
                chart_type,
                x_col,
                y_col if y_col else None,
                single_axis=single_axis or (chart_type in ['histogram', 'pie'] and not y_col)
            )
            
            if err:
                messages.error(request, f"Generation error: {err}")
                return redirect(f"/?file_id={file_id}&sheet={sheet_name}")
                
            chart_title = f"{chart_type.upper()}: {x_col}"
            if y_col and not single_axis:
                chart_title += f" vs {y_col}"
                
            chart_instance = SavedChart(
                user=request.user,
                uploaded_file=file_obj,
                title=chart_title,
                chart_type=chart_type,
                sheet_name=sheet_name,
                x_column=x_col,
                y_column=y_col if y_col else None
            )
            filename_suffix = x_col
            
        filename = f"chart_{file_id}_{chart_type}_{filename_suffix}.png".replace(' ', '_').replace('/', '_').replace(':', '_')
        chart_instance.image.save(filename, ContentFile(img_bytes), save=True)
        
        messages.success(request, "Chart created successfully!")
        return redirect('chart_detail', chart_id=chart_instance.id)
        
    return redirect('portal')

@login_required
def chart_detail_view(request, chart_id):
    chart = get_object_or_404(SavedChart, id=chart_id, user=request.user)
    return render(request, 'chart_detail.html', {'chart': chart})

@login_required
def delete_chart_view(request, chart_id):
    chart = get_object_or_404(SavedChart, id=chart_id, user=request.user)
    if chart.image:
        if os.path.exists(chart.image.path):
            os.remove(chart.image.path)
    chart.delete()
    messages.success(request, "Chart deleted.")
    return redirect('history')

@login_required
def cfo_dashboard_view(request, file_id):
    file_obj = get_object_or_404(UploadedFile, id=file_id, user=request.user)
    
    # Extract available reporting periods dynamically
    years_list, months_list = get_avail_years_months(file_obj.file.path)
    
    # Read selection parameters from query string
    selected_year_str = request.GET.get('year')
    selected_month = request.GET.get('month')
    
    try:
        year = int(selected_year_str) if selected_year_str else years_list[-1]
    except:
        year = years_list[-1]
        
    if not selected_month or selected_month.lower() not in [m.lower() for m in months_list]:
        selected_month = months_list[-1]
        
    # Calculate statement summaries dynamically in python using overall sheets
    data = calculate_cfo_data(file_obj.file.path, year, selected_month)
    if not data:
        messages.error(request, "Spreadsheet structure does not support dynamic CFO analysis.")
        return redirect('portal')
        
    # Format growth rates
    data['revenue_mtd_growth'] = (data['revenue_mtd_growth'] or 0) * 100
    data['revenue_ytd_growth'] = (data['revenue_ytd_growth'] or 0) * 100
    
    ebitda_percent_ytd = (data['pnl_ytd'].get('EBITDA %', 0) or 0) * 100
    data['pnl_ytd']['EBITDA_percent'] = ebitda_percent_ytd

    # Table rows for Profit & Loss
    mtd = data['pnl_mtd']
    ytd = data['pnl_ytd']
    table_rows = []
    
    keys = [
        ('TURNOVER', True, False),
        ('PURCHASE MATERIALS', False, False),
        ('MARGIN', True, False),
        ('MARGIN %', True, False),
        ('OPERATIONAL REVENUE', False, False),
        ('GOODS AND SERVICES', False, False),
        ('TOTAL REMUNERATIONS', False, False),
        ('OTHER OPERATING COSTS', False, False),
        ('EBITDA', True, True),
        ('EBITDA %', True, True),
        ('AMORTISATIONS AND DEPRECIATIONS', False, False),
        ('EBIT', True, False),
        ('NET RESULT', True, True)
    ]
    
    for key, is_bold, is_highlight in keys:
        val_mtd = mtd.get(key, 0) or 0
        val_ytd = ytd.get(key, 0) or 0
        if '%' in key:
            val_mtd = val_mtd * 100
            val_ytd = val_ytd * 100
        table_rows.append((key, val_mtd, val_ytd, is_bold, is_highlight))
        
    data['table_rows'] = table_rows
    
    # Expense lists
    expense_names = []
    expense_values = []
    for name, info in data['expenses_ytd'].items():
        expense_names.append(name)
        expense_values.append(float(info['value'] or 0))
    data['expense_names'] = expense_names
    data['expense_values'] = expense_values
    
    # Sales lists
    sales_names = []
    sales_values = []
    for name, info in data['intercompany_sales'].items():
        sales_names.append(name)
        sales_values.append(float(info['value'] or 0))
    data['sales_names'] = sales_names
    data['sales_values'] = sales_values
    
    # Balance sheet trend lists
    cash_months = []
    cash_balances = []
    for month, val in data['cash_trend']:
        cash_months.append(month)
        cash_balances.append(val)
        
    aging_labels = []
    aging_values = []
    for bucket, val in data['aging_receivables']:
        aging_labels.append(bucket)
        aging_values.append(val)
        
    # Calculate Net Working Capital directly in python to avoid template tag issues
    net_working_capital = data['bs_vals']['CURRENT_ASSETS'] - data['bs_vals']['PAYABLES']
        
    context = {
        'file_obj': file_obj,
        'p': data,
        'b': data,
        'cash_months': cash_months,
        'cash_balances': cash_balances,
        'aging_labels': aging_labels,
        'aging_values': aging_values,
        'years_list': years_list,
        'months_list': months_list,
        'selected_year': year,
        'selected_month': selected_month,
        'net_working_capital': net_working_capital
    }
    return render(request, 'cfo_dashboard.html', context)

@login_required
def history_view(request):
    user_files = UploadedFile.objects.filter(user=request.user).order_by('-uploaded_at')
    user_charts = SavedChart.objects.filter(user=request.user).order_by('-created_at')
    
    context = {
        'user_files': user_files,
        'user_charts': user_charts
    }
    return render(request, 'history.html', context)
