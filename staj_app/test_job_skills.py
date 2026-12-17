from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Company, JobPosting, Skill


class JobSkillTests(TestCase):
    def setUp(self):
        self.url = reverse('dashboard_section', args=['jobs'])
        self.client.force_login(User.objects.create_user('manager', is_staff=True))
        self.student = User.objects.create_user('student')
        self.first = Skill.objects.create(name='Python')
        self.second = Skill.objects.create(name='Arduino')
        self.fields = {
            'company': Company.objects.create(name='Example', location='Siirt').pk,
            'application_start': '2027-01-01', 'application_end': '2027-01-31',
            'internship_start': '2027-02-01', 'internship_end': '2027-02-28',
            'title': 'Intern', 'description': 'Test', 'is_active': 'on',
        }

    def test_add_and_display(self):
        self.assertContains(self.client.get(self.url), 'name="skills"', count=2)
        self.client.post(self.url, {**self.fields, 'skills': [self.first.pk, self.second.pk]})
        job = JobPosting.objects.get()
        self.assertEqual(job.skills.count(), 2)
        self.assertContains(self.client.get(self.url), f'value="{self.first.pk}" checked')
        self.client.force_login(self.student)
        home = self.client.get(reverse('home'))
        for skill in [self.first, self.second]:
            self.assertContains(home, f'>{skill.name}</span>')

    def test_optional_edit_and_clear(self):
        self.client.post(self.url, self.fields)
        job = JobPosting.objects.get()
        self.assertFalse(job.skills.exists())
        action = {'action': 'update_skills', 'job_id': job.pk}
        self.client.post(self.url, {**action, 'skills': [self.first.pk]})
        self.assertEqual(job.skills.get(), self.first)
        self.client.post(self.url, {**action, 'skills': [self.second.pk]})
        self.assertEqual(job.skills.get(), self.second)
        self.client.post(self.url, action)
        self.assertFalse(job.skills.exists())
        self.assertEqual(JobPosting.objects.get().title, 'Intern')

    def test_invalid_selection(self):
        for invalid in ['bad', '99999']:
            self.client.post(self.url, {**self.fields, 'skills': [invalid]})
            self.assertFalse(JobPosting.objects.exists())

    def test_student_cannot_change_skills(self):
        self.client.post(self.url, self.fields)
        job = JobPosting.objects.get()
        self.client.force_login(self.student)
        self.client.post(self.url, {'action': 'update_skills', 'job_id': job.pk, 'skills': [self.first.pk]})
        self.assertFalse(job.skills.exists())

    def test_translations(self):
        for lang, label in [('ar', 'المهارات المطلوبة'), ('tr', 'Aranan yetenekler'), ('en', 'Required skills')]:
            self.client.cookies['django_language'] = lang
            self.assertContains(self.client.get(self.url), label)

