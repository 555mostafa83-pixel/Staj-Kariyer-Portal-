from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Application, Company, JobPosting, Notification, Skill


DATES = {"application_start": "2027-01-01", "application_end": "2027-01-31",
         "internship_start": "2027-02-01", "internship_end": "2027-02-28"}


class NotificationTests(TestCase):
    def setUp(self):
        self.a = User.objects.create_user("student1")
        self.b = User.objects.create_user("student2")
        self.manager = User.objects.create_user("manager", is_staff=True)
        self.company = Company.objects.create(name="Company", location="Siirt")
        self.job = JobPosting.objects.create(title="Django", description="Test posting", company=self.company)
        self.app = Application.objects.create(student=self.a, job_posting=self.job)
        self.jobs = reverse("dashboard_section", args=["jobs"])
        self.count = reverse("unread_count")
        self.inbox = reverse("notifications_list")
        self.client.force_login(self.manager)

    def test_inbox_language_changes_for_existing_and_new_messages(self):
        self.client.force_login(self.a)
        title = "Yazılım Geliştirme Stajyeri"
        original = "تم قبول طلبك على إعلان: " + title
        old = Notification.objects.create(user=self.a, message=original)
        Notification.objects.create(user=self.a, event="rejected", message="Python")
        Notification.objects.create(user=self.a, message="Custom <note>")
        for lang, accepted, rejected in (
            ("tr", "Başvurunuz kabul edildi", "Başvurunuz reddedildi"),
            ("en", "Application accepted", "Application rejected"),
            ("ar", "تم قبول طلبك", "تم رفض طلبك"),
        ):
            page = self.client.post(reverse("set_language"), {"language": lang, "next": self.inbox}, follow=True)
            self.assertContains(page, accepted)
            self.assertContains(page, rejected)
            self.assertContains(page, f"<bdi>{title}</bdi>")
            self.assertContains(page, "Custom &lt;note&gt;")
            self.assertNotContains(page, original)
        old.refresh_from_db()
        self.assertEqual(old.message, original)
        self.assertTrue(old.is_read)

    def test_legacy_decisions_preserve_titles(self):
        from .notices import display_parts, label_for

        title = "Ankara'da: Python"
        for decision, template in (
            ("accepted", "تم قبول طلبك على إعلان: {}"),
            ("rejected", "تم رفض طلبك على إعلان: {}"),
            ("accepted", "'{}' ilanına yaptığınız başvuru kabul edildi."),
            ("rejected", "'{}' ilanına yaptığınız başvuru reddedildi."),
            ("accepted", "Your application for posting '{}' has been accepted."),
            ("rejected", "Your application for posting '{}' has been rejected."),
        ):
            self.assertEqual(display_parts("", template.format(title)), (label_for(decision), title))

    def decide(self, action):
        self.client.post(reverse("update_application_status", args=[self.app.pk, action]))

    def test_decision_is_private_and_only_changes_count(self):
        self.decide("accept")
        self.decide("accept")
        self.assertEqual(self.a.notifications.get().event, "accepted")
        self.decide("reject")
        self.assertEqual(self.a.notifications.count(), 2)
        self.assertFalse(self.b.notifications.exists())
        self.client.force_login(self.a)
        response = self.client.get(self.count)
        self.assertIn("no-store", response["Cache-Control"])
        self.assertEqual(response.json()["count"], 2)
        for name in ["home", "profile"]:
            self.assertContains(self.client.get(reverse(name)), '>2</span>')
        self.client.cookies["django_language"] = "ar"
        page = self.client.get(self.inbox)
        self.assertContains(page, "تم قبول طلبك")
        self.assertContains(page, "تم رفض طلبك")
        self.assertLess(page.content.index("تم رفض".encode()), page.content.index("تم قبول".encode()))
        self.assertContains(page, "hidden>0</span>")
        self.assertEqual(self.client.get(self.count).json()["count"], 0)
        self.assertEqual(self.a.notifications.count(), 2)

    def test_publishing_and_reading(self):
        self.client.post(self.jobs, {**DATES, "company": self.company.pk, "title": "New position",
                                     "description": "Demo", "is_active": "on"})
        for user in (self.a, self.b):
            self.assertEqual(user.notifications.get().event, "published")
        self.assertFalse(self.manager.notifications.exists())
        self.client.force_login(self.a)
        self.client.get(self.inbox)
        self.assertFalse(self.b.notifications.get().is_read)

    def test_no_duplicate_skill_updates(self):
        skill = Skill.objects.create(name="SQL")
        data = {"action": "update_skills", "job_id": self.job.pk, "skills": [skill.pk]}
        for _ in range(2):
            self.client.post(self.jobs, data)
        self.assertEqual(self.a.notifications.get().event, "skills")

    def test_api_changes_and_drafts(self):
        detail = reverse("api_job_detail", args=[self.job.pk])
        for data in [{"is_active": False}, {"title": "Hidden"}, {"is_active": True},
                     {"title": "Updated"}, {"title": "Updated"}]:
            self.assertEqual(self.client.patch(detail, data, content_type="application/json").status_code, 200)
        self.client.delete(detail)
        self.assertEqual(list(self.a.notifications.order_by("pk").values_list("event", flat=True)),
                         ["closed", "opened", "updated", "deleted"])

    def test_legacy_and_anonymous(self):
        Notification.objects.create(user=self.a, message="Previous notification")
        self.client.force_login(self.a)
        self.assertContains(self.client.get(self.inbox), "Previous notification")
        self.client.logout()
        self.assertEqual(self.client.get(self.count).status_code, 401)
        self.assertNotContains(self.client.get(reverse("home")), "unread-badge")

    def test_student_count_increments_then_resets(self):
        self.decide("accept")
        self.client.force_login(self.a)
        self.assertEqual(self.client.get(self.count).json()["count"], 1)
        self.client.force_login(self.manager)
        self.client.post(self.jobs, {**DATES, "title": "New", "description": "Demo", "company": self.company.pk,
                                     "is_active": "on"})
        self.client.force_login(self.a)
        self.assertEqual(self.client.get(self.count).json()["count"], 2)
        self.client.get(self.inbox)
        self.assertEqual(self.client.get(self.count).json()["count"], 0)
        self.client.force_login(self.b)
        self.assertEqual(self.client.get(self.count).json()["count"], 1)

    def test_direct_removal(self):
        self.decide("delete")
        self.assertEqual(self.a.notifications.get().event, "removed")
        self.assertFalse(self.b.notifications.exists())

    def test_django_admin_create_and_update(self):
        self.manager.is_superuser = True
        self.manager.save()
        data = {**DATES, "company": self.company.pk, "title": "Sample", "description": "Details",
                "job_type": "internship", "is_active": "on", "_save": "Save"}
        self.client.post(reverse("admin:staj_app_jobposting_add"), data)
        job = JobPosting.objects.get(title="Sample")
        data["title"] = "Changed"
        self.client.post(reverse("admin:staj_app_jobposting_change", args=[job.pk]), data)
        self.assertEqual(list(self.a.notifications.order_by("pk").values_list("event", flat=True)),
                         ["published", "updated"])

