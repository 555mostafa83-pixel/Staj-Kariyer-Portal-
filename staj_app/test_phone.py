from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse

from .admin import StudentProfileAdmin
from .models import StudentProfile
from django.contrib import admin


class PhoneTests(TestCase):
    data = dict(username="teststudent", password="Sample123!", confirm_password="Sample123!",
                university="Siirt", department="Software", email="student@example.org")

    def test_invalid_registration(self):
        for phone in ("oooajsjjda", "05a123", "٠٥ب", "1e4", "123 45", "-123", "1" * 21):
            page = self.client.post(reverse("register"), dict(self.data, phone=phone))
            self.assertIn("phone", page.context["form"].errors)
            self.assertContains(page, 'inputmode="numeric"')
            self.assertContains(page, 'type="tel"')
            self.assertFalse(User.objects.exists())

    def test_leading_zero_and_arabic_digits(self):
        self.client.post(reverse("register"), dict(self.data, phone="٠٥٥٥١٢٣٤٥٦٧"))
        self.assertEqual(StudentProfile.objects.get().phone, "05551234567")

    def test_dashboard(self):
        manager = User.objects.create_superuser("manager")
        self.client.force_login(manager)
        url = reverse("dashboard_section", args=["students"])
        self.client.post(url, dict(self.data, phone="bc"))
        self.assertEqual(User.objects.count(), 1)
        self.client.post(url, dict(self.data, phone="05551234567"))
        self.client.post(url, dict(self.data, phone="abc"))
        self.assertEqual(StudentProfile.objects.get().phone, "05551234567")

    def test_admin(self):
        field = StudentProfileAdmin(StudentProfile, admin.site).formfield_for_dbfield(
            StudentProfile._meta.get_field("phone"), None)
        from django.core.exceptions import ValidationError
        with self.assertRaises(ValidationError):
            field.clean("abc")

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_reset_rejects_invalid_legacy_phone(self):
        user = User.objects.create_user("old", email=self.data["email"])
        StudentProfile.objects.create(user=user, phone="abc")
        self.client.post(reverse("forgot_password"), {"email": user.email, "phone": "abc"})
        self.assertNotIn("reset_code", self.client.session)
