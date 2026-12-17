from django.contrib.auth.models import User
from django.db.models.signals import post_delete, post_save, pre_save
from django.dispatch import receiver
from django.utils.translation import get_language

from .models import Application, JobPosting, Notification


LABELS = {
    "accepted": ("Başvurunuz kabul edildi", "تم قبول طلبك", "Application accepted"),
    "rejected": ("Başvurunuz reddedildi", "تم رفض طلبك", "Application rejected"),
    "pending": ("Başvurunuz yeniden incelemede", "طلبك قيد المراجعة مجددًا", "Application back under review"),
    "removed": ("Başvurunuz silindi", "تم حذف طلبك", "Application removed"),
    "published": ("Yeni ilan", "إعلان جديد", "New posting"),
    "opened": ("İlan tekrar açıldı", "أعيد فتح الإعلان", "Posting reopened"),
    "closed": ("Başvurular kapandı", "أُغلق التقديم", "Applications closed"),
    "updated": ("İlan güncellendi", "تم تعديل الإعلان", "Posting updated"),
    "skills": ("Aranan yetenekler değişti", "تغيّرت المهارات المطلوبة", "Required skills changed"),
    "deleted": ("İlan kaldırıldı", "تم حذف الإعلان", "Posting removed"),
}


# Before event codes, the administrator's language was saved with the title.
LEGACY_DECISIONS = (
    ("accepted", "تم قبول طلبك على إعلان:", ""),
    ("rejected", "تم رفض طلبك على إعلان:", ""),
    ("accepted", "'", "' ilanına yaptığınız başvuru kabul edildi."),
    ("rejected", "'", "' ilanına yaptığınız başvuru reddedildi."),
    ("accepted", "Your application for posting '", "' has been accepted."),
    ("rejected", "Your application for posting '", "' has been rejected."),
)


def display_parts(event, message):
    if not event:
        for decision, prefix, suffix in LEGACY_DECISIONS:
            if message.startswith(prefix) and message.endswith(suffix):
                title = message.removeprefix(prefix).removesuffix(suffix).strip()
                if title:
                    return label_for(decision), title
    return label_for(event), message


def bell_context(request):
    def unread():
        if not request.user.is_authenticated:
            return 0
        return request.user.notifications.filter(is_read=False).count()

    return {"bell_count": unread}


def label_for(event):
    language = (get_language() or "tr").split("-")[0]
    return LABELS.get(event, ("Bildirim", "إشعار", "Notification"))[{"ar": 1, "en": 2}.get(language, 0)]


def broadcast(job, event):
    students = User.objects.filter(is_active=True, is_staff=False, is_superuser=False)
    recipients = students.values_list("pk", flat=True)
    Notification.objects.bulk_create([
        Notification(user_id=pk, event=event, message=job.title)
        for pk in recipients
    ], batch_size=500)


def job_snapshot(job):
    if not job.pk:
        return None
    return (
        job.is_active, job.title, job.company_id, job.description, job.job_type,
        *(getattr(job, key) for key in job.DATE_FIELDS),
        frozenset(job.skills.values_list("pk", flat=True)),
    )


def notify_job_change(job, before):
    # Compare after saving both the posting and its many-to-many skills.
    if not job.is_active:
        if before and before[0]:
            broadcast(job, "closed")
    elif before is None:
        broadcast(job, "published")
    elif not before[0]:
        broadcast(job, "opened")
    else:
        after = job_snapshot(job)
        if before != after:
            broadcast(job, "skills" if before[:-1] == after[:-1] else "updated")


@receiver(post_delete, sender=JobPosting)
def posting_removed(sender, instance, **kwargs):
    if instance.is_active:
        broadcast(instance, "deleted")


@receiver(pre_save, sender=Application)
def previous_status(sender, instance, raw, **kwargs):
    if not raw and instance.pk:
        instance._previous_status = sender.objects.filter(pk=instance.pk).values_list("status", flat=True).first()


@receiver(post_save, sender=Application)
def decision(sender, instance, raw, created, update_fields, **kwargs):
    if raw or (update_fields is not None and "status" not in update_fields):
        return
    if (created and instance.status == "pending") or getattr(instance, "_previous_status", None) == instance.status:
        return
    Notification.objects.create(user_id=instance.student_id, event=instance.status, message=instance.job_posting.title)


@receiver(post_delete, sender=Application)
def application_removed(sender, instance, origin, **kwargs):
    # Cascading user/job deletion must not generate a second notification.
    if isinstance(origin, Application) or getattr(origin, "model", None) is Application:
        Notification.objects.create(user_id=instance.student_id, event="removed", message=instance.job_posting.title)
