from django.urls import path
from . import views

urlpatterns = [
    path('', views.portal_view, name='portal'),
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('delete-file/<int:file_id>/', views.delete_file_view, name='delete_file'),
    path('generate-chart/', views.generate_chart_action_view, name='generate_chart'),
    path('chart/<int:chart_id>/', views.chart_detail_view, name='chart_detail'),
    path('delete-chart/<int:chart_id>/', views.delete_chart_view, name='delete_chart'),
    path('cfo-dashboard/<int:file_id>/', views.cfo_dashboard_view, name='cfo_dashboard'),
    path('history/', views.history_view, name='history'),
]
