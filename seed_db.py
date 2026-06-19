import os
import django
import sys
from django.core.files import File

# Add the project directory to python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'finpulse.settings')
django.setup()

from django.contrib.auth.models import User
from analytics.models import UploadedFile, SavedChart
from analytics.utils import generate_chart_image

def seed():
    print("Seeding database...")
    
    # 1. Create test user
    username = 'cfo_user'
    password = 'password123'
    email = 'cfo@company.com'
    
    user, created = User.objects.get_or_create(username=username, email=email)
    if created:
        user.set_password(password)
        user.save()
        print(f"Created test user: {username} (password: {password})")
    else:
        print(f"User {username} already exists.")
        
    # 2. Upload test Excel file
    excel_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'Odoo P&L (zonder analytics)_v2.xlsx')
    if not os.path.exists(excel_path):
        print(f"Excel file not found at {excel_path}. Seeding file skipped.")
        return
        
    # Check if already uploaded
    file_exists = UploadedFile.objects.filter(user=user, filename='Odoo P&L (zonder analytics)_v2.xlsx').exists()
    if not file_exists:
        with open(excel_path, 'rb') as f:
            django_file = File(f, name='Odoo_PL_zonder_analytics_v2.xlsx')
            file_instance = UploadedFile(
                user=user,
                file=django_file,
                filename='Odoo P&L (zonder analytics)_v2.xlsx'
            )
            file_instance.save()
            print("Successfully uploaded Odoo P&L excel file to media database.")
            
            # 3. Generate a sample chart
            sheet_name = 'P&L Overall'
            x_col = 'Unnamed: 1'
            y_col = 'Unnamed: 37'
            
            img_bytes, err = generate_chart_image(
                file_instance.file.path,
                sheet_name,
                'bar',
                x_col,
                y_col,
                single_axis=False
            )
            
            if img_bytes:
                chart_instance = SavedChart(
                    user=user,
                    uploaded_file=file_instance,
                    title="DECEMBER MTD Performance Overview",
                    chart_type='bar',
                    sheet_name=sheet_name,
                    x_column=x_col,
                    y_column=y_col
                )
                chart_instance.image.save("seed_sample_chart.png", File(io.BytesIO(img_bytes), name="seed_sample_chart.png"), save=True)
                print("Generated sample chart in history successfully.")
            else:
                print(f"Failed to generate sample chart: {err}")
    else:
        print("Excel file already seeded.")

if __name__ == '__main__':
    import io
    seed()
