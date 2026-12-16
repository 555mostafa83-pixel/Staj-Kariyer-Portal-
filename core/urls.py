from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from staj_app.views import (
    home,
    register_user,
    login_user,
    logout_user,
    apply_job,
    jobs_api,
    companies_api,
    skills_api,
    profile_view,
    notifications_list,
    forgot_password_view,
    verify_code_view,
    reset_password_view,
    admin_dashboard,
    update_application_status,
    dashboard_section,
    delete_section_item,
)

# All pages use one URL structure without /ar/, /tr/, or /en/ prefixes.
# Django's set_language view stores the chosen language in a cookie.
urlpatterns = [
    path('i18n/', include('django.conf.urls.i18n')),
    path('admin/', admin.site.urls),
    path('dashboard/', admin_dashboard, name='admin_dashboard'),
    path('dashboard/application/<int:app_id>/<str:action>/', update_application_status, name='update_application_status'),
    path('dashboard/section/<str:section>/', dashboard_section, name='dashboard_section'),
    path('dashboard/section/<str:section>/<int:obj_id>/delete/', delete_section_item, name='delete_section_item'),
    path('', home, name='home'),
    path('kayit/', register_user, name='register'),
    path('giris/', login_user, name='login'),
    path('cikis/', logout_user, name='logout'),
    path('basvuru/<int:job_id>/', apply_job, name='apply_job'),
    path('api/jobs/', jobs_api, name='api_jobs'),
    path('api/jobs/<int:job_id>/', jobs_api, name='api_job_detail'),
    path('api/companies/', companies_api, name='api_companies'),
    path('api/companies/<int:company_id>/', companies_api, name='api_company_detail'),
    path('api/skills/', skills_api, name='api_skills'),
    path('api/skills/<int:skill_id>/', skills_api, name='api_skill_detail'),
    path('profil/', profile_view, name='profile'),
    path('notifications/', notifications_list, name='notifications_list'),
    path('forgot-password/', forgot_password_view, name='forgot_password'),
    path('verify-code/', verify_code_view, name='verify_code'),
    path('reset-password/', reset_password_view, name='reset_password'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
