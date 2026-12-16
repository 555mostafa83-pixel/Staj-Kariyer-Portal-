from django import forms
from django.contrib.auth.models import User
from .models import StudentProfile

class StudentRegisterForm(forms.ModelForm):
    password = forms.CharField(label="Şifre", widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Şifrenizi girin'}))
    confirm_password = forms.CharField(label="Şifre Tekrar", widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Şifrenizi tekrar girin'}))
    university = forms.CharField(label="Üniversite", max_length=200, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Örn: Siirt Üniversitesi'}))
    department = forms.CharField(label="Bölüm", max_length=150, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Örn: Bilgisayar Mühendisliği'}))
    phone = forms.CharField(label="Telefon", max_length=20, required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '05XXXXXXXXX'}))

    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name']
        labels = {
            'username': 'Kullanıcı Adı',
            'email': 'E-posta Adresi',
            'first_name': 'Ad',
            'last_name': 'Soyad',
        }
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")
        if password != confirm_password:
            raise forms.ValidationError("Girdiğiniz şifreler birbiriyle eşleşmiyor!")
        return cleaned_data