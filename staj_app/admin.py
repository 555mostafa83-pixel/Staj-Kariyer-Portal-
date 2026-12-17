from django.contrib import admin
from .forms import PhoneField
from .notices import job_snapshot, notify_job_change
from .models import Company, JobPosting, Application, Skill, StudentProfile


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ('id', 'name')
    search_fields = ('name',)


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name == "phone":
            return PhoneField(label=db_field.verbose_name, required=not db_field.blank)
        return super().formfield_for_dbfield(db_field, request, **kwargs)

    list_display = ('user', 'university', 'department', 'phone')
    search_fields = ('user__username', 'university', 'department')


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ('name', 'location', 'website', 'created_at')
    search_fields = ('name', 'location')


@admin.register(JobPosting)
class JobPostingAdmin(admin.ModelAdmin):
    list_display = ('title', 'company', 'job_type', 'is_active', 'created_at')
    list_filter = ('job_type', 'is_active')
    search_fields = ('title', 'company__name')
    filter_horizontal = ('skills',)  # لتسهيل اختيار المهارات المطلوبة في الإعلان بشكل منظم

    def save_model(self, request, obj, form, change):
        form.previous_job = job_snapshot(JobPosting.objects.get(pk=obj.pk)) if change else None
        super().save_model(request, obj, form, change)

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        notify_job_change(form.instance, form.previous_job)


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ('student', 'job_posting', 'status', 'applied_at')
    list_filter = ('status', 'applied_at')
    search_fields = ('student__username', 'job_posting__title')