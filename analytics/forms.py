from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
import os

class UserRegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta(UserCreationForm.Meta):
        fields = UserCreationForm.Meta.fields + ('email',)

class FileUploadForm(forms.Form):
    file = forms.FileField(
        label="Select Financial File",
        help_text="Supported extensions: .xlsx, .xls, .csv",
        widget=forms.ClearableFileInput(attrs={'class': 'form-control', 'accept': '.xlsx,.xls,.csv'})
    )

    def clean_file(self):
        file = self.cleaned_data.get('file')
        if file:
            ext = os.path.splitext(file.name)[1].lower()
            allowed = ['.xlsx', '.xls', '.csv']
            if ext not in allowed:
                raise forms.ValidationError(f"Invalid file extension '{ext}'. Only Excel and CSV files are allowed.")
        return file
