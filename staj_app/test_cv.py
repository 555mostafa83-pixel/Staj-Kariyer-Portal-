from importlib import import_module
from io import BytesIO
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from zipfile import ZipFile

from django.apps import apps
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test import TestCase
from django.urls import reverse

from .cv import MAX_BYTES
from .models import StudentCV, StudentProfile


class CVTests(TestCase):
    pdf = b"%PDF-1.4\n%%EOF"

    def setUp(self):
        self.owner = User.objects.create_user("owner")
        self.staff = User.objects.create_user("manager", is_staff=True)
        self.profile = StudentProfile.objects.create(user=self.owner)
        self.url = reverse("view_cv", args=[self.profile.pk])
        self.client.force_login(self.owner)

    def upload(self, name, data):
        result = self.client.post(reverse("profile"), {
            "upload_cv": "1", "cv": SimpleUploadedFile(name, data),
        })
        self.assertRedirects(result, reverse("profile"), fetch_redirect_response=False)

    def test_owner_and_staff_can_read(self):
        self.upload("özgeçmiş.pdf", self.pdf)
        self.assertContains(self.client.get(reverse("profile")), self.url)
        for user in (self.owner, self.staff):
            self.client.force_login(user)
            response = self.client.get(self.url)
            self.assertEqual(response.status_code, 200)
            self.assertIn("private", response["Cache-Control"])
            self.assertIn("no-store", response["Cache-Control"])
            self.assertEqual(response["Content-Type"], "application/pdf")
            self.assertTrue(response["Content-Disposition"].startswith("inline"))
            self.assertEqual(b"".join(response.streaming_content), self.pdf)
        page = self.client.get(reverse("dashboard_section", args=["students"]))
        self.assertContains(page, self.url)

    def test_other_student_and_guest(self):
        self.upload("cv.pdf", self.pdf)
        self.client.force_login(User.objects.create_user("other"))
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code, 302)

    def test_missing_document(self):
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertNotContains(self.client.get(reverse("profile")), self.url)

    def test_replacement_and_download(self):
        self.upload("a.pdf", self.pdf)
        stream = BytesIO()
        with ZipFile(stream, "w") as archive:
            for part in ("word/document.xml", "[Content_Types].xml"):
                archive.writestr(part, "<xml/>")
        self.upload("b.docx", stream.getvalue())
        self.assertEqual(StudentCV.objects.count(), 1)
        response = self.client.get(self.url)
        self.assertTrue(response["Content-Disposition"].startswith("attachment"))
        self.assertEqual(b"".join(response.streaming_content), stream.getvalue())

    def test_invalid_upload_preserves_cv(self):
        self.upload("a.pdf", self.pdf)
        for name, data in (("b.pdf", b"not PDF"), ("b.docx", b"PKbad"),
                           ("b.html", self.pdf), ("b.pdf", self.pdf + bytes(MAX_BYTES))):
            self.upload(name, data)
            self.assertEqual(bytes(StudentCV.objects.get().content), self.pdf)

    def test_import_only_available_files(self):
        copy_files = import_module("staj_app.migrations.0006_student_cv").copy_available_cvs
        with TemporaryDirectory() as root, self.settings(MEDIA_ROOT=root):
            self.profile.cv.save("old.pdf", SimpleUploadedFile("old.pdf", self.pdf))
            StudentProfile.objects.create(user=self.staff, cv="cvs/gone.pdf")
            copy_files(apps, SimpleNamespace(connection=connection))
            self.assertEqual(bytes(StudentCV.objects.get().content), self.pdf)
