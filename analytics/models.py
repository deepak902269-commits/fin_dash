from django.db import models
from django.contrib.auth.models import User
import os

class UploadedFile(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='uploaded_files')
    file = models.FileField(upload_to='uploads/%Y/%m/%d/')
    filename = models.CharField(max_length=255)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.filename} ({self.user.username})"

    @property
    def file_extension(self):
        _, ext = os.path.splitext(self.file.name)
        return ext.lower()

class SavedChart(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='saved_charts')
    uploaded_file = models.ForeignKey(UploadedFile, on_delete=models.CASCADE, related_name='charts')
    title = models.CharField(max_length=255)
    chart_type = models.CharField(max_length=50)
    sheet_name = models.CharField(max_length=100, blank=True, null=True)
    x_column = models.CharField(max_length=100, blank=True, null=True)
    y_column = models.CharField(max_length=100, blank=True, null=True)
    image = models.ImageField(upload_to='charts/%Y/%m/%d/')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} - {self.chart_type} ({self.user.username})"
