from django.db import models
from django.contrib.auth.models import User


# 1. Yetenek Modeli (N:N İlişkisi için - Kural 1 & 2)
class Skill(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name="Yetenek Adı")

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "Yetenek"
        verbose_name_plural = "Yetenekler"


# 2. Şirket Modeli (Kural 1 - 1:N İlişkisinin ana tarafı)
class Company(models.Model):
    name = models.CharField(max_length=150, verbose_name="Şirket Adı")
    location = models.CharField(max_length=150, verbose_name="Konum / Şehir")
    website = models.URLField(blank=True, null=True, verbose_name="Web Sitesi")
    description = models.TextField(blank=True, verbose_name="Şirket Açıklaması")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Oluşturulma Tarihi")

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "Şirket"
        verbose_name_plural = "Şirketler"


# 3. Öğrenci Profil Modeli (1:1 İlişkisi - Kural 1)
class StudentProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile', verbose_name="Kullanıcı")
    university = models.CharField(max_length=200, verbose_name="Üniversite")
    department = models.CharField(max_length=150, verbose_name="Bölüm")
    phone = models.CharField(max_length=20, blank=True, verbose_name="Telefon Numarası")

    skills = models.ManyToManyField(Skill, blank=True, related_name='students', verbose_name='Yetenekler')

    # Keep the old storage key for recovery of uploads predating migration 0006.
    cv = models.FileField(upload_to='cvs/', blank=True, null=True, editable=False, verbose_name="Özgeçmiş (CV)")

    def __str__(self):
        return f"{self.user.username} Profili"

    class Meta:
        verbose_name = "Öğrenci Profili"
        verbose_name_plural = "Öğrenci Profilleri"


# 4. İş ve Staj İlanı Modeli (1:N ve N:N İlişkileri - Kural 1 & 2)
class JobPosting(models.Model):
    JOB_TYPES = [
        ('internship', 'Staj (Zorunlu / Gönüllü)'),
        ('part_time', 'Yarı Zamanlı (Part-time)'),
        ('full_time', 'Tam Zamanlı (Full-time)'),
    ]

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='job_postings', verbose_name="Şirket")
    title = models.CharField(max_length=200, verbose_name="İlan Başlığı")
    job_type = models.CharField(max_length=20, choices=JOB_TYPES, default='internship', verbose_name="Çalışma Türü")
    description = models.TextField(verbose_name="Açıklama ve Şartlar")
    skills = models.ManyToManyField(Skill, related_name='job_postings', blank=True, verbose_name="Aranan Yetenekler")
    is_active = models.BooleanField(default=True, verbose_name="Başvuruya Açık")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Yayınlanma Tarihi")

    def __str__(self):
        return f"{self.title} - {self.company.name}"

    class Meta:
        verbose_name = "İş ve Staj İlanı"
        verbose_name_plural = "İş ve Staj İlanları"


# Özgeçmiş içeriği yalnızca dosya açıldığında okunur.
class StudentCV(models.Model):
    profile = models.OneToOneField(StudentProfile, on_delete=models.CASCADE, primary_key=True, related_name='resume')
    filename = models.CharField(max_length=255)
    content = models.BinaryField()


# 5. Başvuru Modeli (1:N İlişkisi - Kural 1 & 2)
class Application(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Beklemede'),
        ('accepted', 'Kabul Edildi'),
        ('rejected', 'Reddedildi'),
    ]

    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='applications', verbose_name="Öğrenci")
    job_posting = models.ForeignKey(JobPosting, on_delete=models.CASCADE, related_name='applications', verbose_name="Başvurulan İlan")
    cover_letter = models.TextField(blank=True, verbose_name="Ön Yazı (Cover Letter)")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name="Başvuru Durumu")
    applied_at = models.DateTimeField(auto_now_add=True, verbose_name="Başvuru Tarihi")

    def __str__(self):
        return f"{self.student.username} -> {self.job_posting.title}"

    class Meta:
        verbose_name = "Başvuru"
        verbose_name_plural = "Başvurular"


# 6. نموذج الإشعارات (Notification Model) لدعم نظام الإشعارات والتنبيهات
class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications', verbose_name="Kullanıcı")
    # An empty event denotes a legacy message already written in full.
    event = models.CharField(max_length=24, blank=True, default='')
    message = models.TextField(verbose_name="Bildirim Mesajı")
    is_read = models.BooleanField(default=False, verbose_name="Okundu mu?")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Oluşturulma Tarihi")

    def __str__(self):
        return f"Bildirim: {self.user.username} ({self.created_at.strftime('%d-%m-%Y')})"

    class Meta:
        indexes = [models.Index(fields=['user', 'is_read'], name='notification_user_read')]
        verbose_name = "Bildirim"
        verbose_name_plural = "Bildirimler"