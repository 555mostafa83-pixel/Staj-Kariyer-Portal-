from datetime import date
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Application, Company, JobPosting


class ScheduleTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user("staff", is_staff=True)
        self.student = User.objects.create_user("student")
        self.client.force_login(self.staff)
        self.url = reverse("dashboard_section", args=["jobs"])
        self.company = Company.objects.create(name="Test", location="Siirt")
        self.data = dict(title="Intern", company=self.company.pk, description="Web",
                         job_type="internship", is_active="on")
        self.dates = dict(application_start="2028-01-01", application_end="2028-01-31",
                          internship_start="2028-02-01", internship_end="2028-02-29")

    def test_invalid_dates(self):
        for dates in [{}, {"application_end": "2028-01-02"},
                      dict(self.dates, application_end="2027-12-31"),
                      dict(self.dates, internship_start="2028-01-02"),
                      dict(self.dates, internship_end="2028-01-31"),
                      dict(self.dates, internship_end="2028-02-30")]:
            self.client.post(self.url, {**self.data, **dates})
            self.assertFalse(JobPosting.objects.exists())

    def test_edit_legacy(self):
        job = JobPosting.objects.create(company=self.company, title="Old", description="Test")
        self.assertEqual(job.application_state, "open")
        data = dict(self.dates, action="update_schedule", job_id=job.pk)
        self.client.post(self.url, data)
        self.client.post(self.url, dict(data, internship_end="2027-05-05"))
        job.refresh_from_db()
        self.assertEqual(job.duration_days, 29)
        self.assertEqual(self.student.notifications.get().event, "updated")
        self.assertContains(self.client.get(self.url), 'value="2028-02-29"')

    def test_window(self):
        self.client.post(self.url, {**self.data, **self.dates})
        job = JobPosting.objects.get()
        self.client.force_login(self.student)
        url = reverse("apply_job", args=[job.pk])
        for day, allowed in [("2027-12-31", False), ("2028-01-01", True),
                             ("2028-01-31", True), ("2028-02-01", False)]:
            with patch("staj_app.models.timezone.localdate", return_value=date.fromisoformat(day)):
                home = self.client.get(reverse("home"))
                self.assertContains(home, "29 Şubat 2028")
                self.assertEqual(url in home.content.decode(), allowed)
                self.client.post(url)
                self.assertEqual(Application.objects.exists(), allowed)
                Application.objects.all().delete()
        job.is_active = False
        job.save()
        with patch("staj_app.models.timezone.localdate", return_value=date(2028, 1, 5)):
            self.client.post(url)
            self.assertFalse(Application.objects.exists())

    def test_api(self):
        url = reverse("api_jobs")
        data = dict(self.dates, company_id=self.company.pk, title="Intern", description="Web", job_type="internship")
        response = self.client.post(url, data, content_type="application/json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["job"]["duration_days"], 29)
        detail = reverse("api_job_detail", args=[JobPosting.objects.get().pk])
        for value in ["2028-02-30", "2027-01-01", None, 123]:
            self.assertEqual(self.client.patch(detail, {"internship_end": value},
                                               content_type="application/json").status_code, 400)

    def test_student_views(self):
        self.client.post(self.url, {**self.data, **self.dates})
        self.client.force_login(self.student)
        for lang, heading in [("ar", "مدة التدريب"), ("tr", "Staj süresi"), ("en", "Duration in calendar days")]:
            self.client.cookies["django_language"] = lang
            page = self.client.get(reverse("home"), {"job_type": "internship"})
            self.assertContains(page, heading)
            self.assertContains(page, {"ar": "٢٩ فبراير ٢٠٢٨", "tr": "29 Şubat 2028", "en": "29 February 2028"}[lang])
            self.assertContains(page, 'value="internship" selected')
            self.assertContains(self.client.get(reverse("profile")), heading)

    def test_regular_job(self):
        self.client.post(self.url, dict(self.data, job_type="full_time"))
        self.assertIsNone(JobPosting.objects.get().duration_days)
