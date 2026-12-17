from django import forms
from django.contrib.auth.models import User
from django.utils.translation import get_language


class PhoneField(forms.CharField):
    def __init__(self, **kwargs):
        super().__init__(max_length=20, strip=False, **kwargs)
        self.widget.input_type = "tel"
        self.widget.attrs.update({"inputmode": "numeric", "pattern": "[0-9٠-٩۰-۹]+"})

    def to_python(self, value):
        value = super().to_python(value)
        if value and not all(c in "0123456789٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹" for c in value):
            lang = (get_language() or "tr").split("-")[0]
            raise forms.ValidationError({
                "ar": "أدخل رقم الهاتف بالأرقام فقط.",
                "en": "Enter digits only for the phone number.",
            }.get(lang, "Telefon numarası yalnızca rakamlardan oluşmalıdır."), code="invalid_phone")
        return "".join(str(int(c)) for c in value)



class StudentRegisterForm(forms.ModelForm):
    password = forms.CharField(label="Şifre", widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Şifrenizi girin'}))
    confirm_password = forms.CharField(label="Şifre Tekrar", widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Şifrenizi tekrar girin'}))
    university = forms.CharField(label="Üniversite", max_length=200, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Örn: Siirt Üniversitesi'}))
    department = forms.CharField(label="Bölüm", max_length=150, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Örn: Bilgisayar Mühendisliği'}))
    phone = PhoneField(label="Telefon", required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '05551234567'}))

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