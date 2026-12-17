from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Company, JobPosting, Skill, StudentProfile


class StudentSkillsTests(TestCase):
    def setUp(self):
        self.student = User.objects.create_user('student')
        self.profile = StudentProfile.objects.create(user=self.student)
        self.other = User.objects.create_user('other')
        self.other_profile = StudentProfile.objects.create(user=self.other)
        self.python = Skill.objects.create(name='Python')
        self.sql = Skill.objects.create(name='SQL')
        self.job = JobPosting.objects.create(
            company=Company.objects.create(name='Demo', location='Siirt'),
            title='Intern', description='Test',
        )
        self.job.skills.set([self.python, self.sql])
        self.client.force_login(self.student)
        self.url = reverse('profile')

    def test_save_edit_and_clear(self):
        data = {'save_skills': '1', 'skills': [self.python.pk, self.sql.pk],
                'profile_id': self.other_profile.pk}
        self.assertRedirects(self.client.post(self.url, data), self.url)
        self.assertEqual(self.profile.skills.count(), 2)
        self.assertFalse(self.other_profile.skills.exists())
        self.assertContains(self.client.get(self.url), f'value="{self.sql.pk}" checked')
        self.client.post(self.url, {'save_skills': '1', 'skills': [self.sql.pk]})
        self.assertEqual(self.profile.skills.get(), self.sql)
        self.client.post(self.url, {'save_skills': '1'})
        self.assertFalse(self.profile.skills.exists())
        self.assertEqual(self.job.skills.count(), 2)

    def test_matches_are_personal(self):
        self.profile.skills.add(self.python)
        for page in [reverse('home'), self.url]:
            response = self.client.get(page)
            self.assertContains(response, 'text-bg-success', count=1)
            self.assertContains(response, '</span>Python</span>')
            self.assertContains(response, 'dir="auto">SQL</span>')
        self.client.force_login(self.other)
        self.assertNotContains(self.client.get(reverse('home')), 'text-bg-success')
        self.client.logout()
        self.assertNotContains(self.client.get(reverse('home')), 'text-bg-success')
        self.assertEqual(self.client.post(self.url, {'save_skills': '1'}).status_code, 302)
        self.assertEqual(self.profile.skills.get(), self.python)

    def test_invalid_skill_does_not_erase_previous_selection(self):
        self.profile.skills.add(self.sql)
        for invalid in ['bad', '999999']:
            self.client.post(self.url, {'save_skills': '1', 'skills': [invalid]})
            self.assertEqual(self.profile.skills.get(), self.sql)

    def test_manager_can_see_skills_only_in_authorized_view(self):
        self.profile.skills.add(self.sql)
        url = reverse('dashboard_section', args=['students'])
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(User.objects.create_user('manager', is_staff=True))
        self.assertContains(self.client.get(url), '>SQL</bdi>')
        self.assertNotContains(self.client.get(self.url), 'name="save_skills"')

    def test_translations_and_discovery(self):
        for lang, label in [('ar', 'مهاراتي'), ('tr', 'Yeteneklerim'), ('en', 'My skills')]:
            self.client.cookies['django_language'] = lang
            self.assertContains(self.client.get(self.url), label)
            self.assertContains(self.client.get(reverse('home')), self.url + '#my-skills')

