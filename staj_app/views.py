from io import BytesIO
from pathlib import Path

import secrets
from django.http import FileResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe
from .cv import CONTENT_TYPES, read_cv
from .models import StudentCV
from django.conf import settings
import json
from datetime import timedelta
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.contrib import messages
from django.core.mail import send_mail
from django.utils import timezone
from django.contrib.admin.models import LogEntry
from django.http import JsonResponse
from django.core.validators import URLValidator
from django.core.exceptions import ValidationError
from django.db.models import Count, Q
from django.db import transaction
from django.forms import ModelMultipleChoiceField
from django.utils.translation import get_language
from .models import JobPosting, StudentProfile, Application, Company, Skill
from .forms import PhoneField, StudentRegisterForm
from .notices import job_snapshot, notify_job_change, display_parts


def is_admin_user(user):
    return user.is_authenticated and (user.is_staff or user.is_superuser)


def _tr(request, ar_text, tr_text, en_text):
    lang = (get_language() or "").split("-")[0].lower()
    if not lang:
        path_parts = [p for p in request.path.split("/") if p]
        if path_parts and path_parts[0] in ("ar", "tr", "en"):
            lang = path_parts[0]
    if lang == "tr":
        return tr_text
    if lang == "en":
        return en_text
    return ar_text


# 1. الصفحة الرئيسية ولوحة تحكم الطالب (مع تحقيق الشرط 9: JOIN و GROUP BY + Aggregate)
def home(request):
    postings = JobPosting.objects.filter(is_active=True).prefetch_related('skills').annotate(
        applicant_count=Count('applications')
    ).order_by('-created_at')

    query = request.GET.get('q', '').strip()
    job_type = request.GET.get('job_type', '').strip()

    if query:
        postings = postings.filter(title__icontains=query)

    if job_type:
        postings = postings.filter(job_type=job_type)

    profile = None
    applications = []
    total_applications = 0
    pending_applications = 0
    approved_applications = 0

    if request.user.is_authenticated and not (request.user.is_staff or request.user.is_superuser):
        try:
            profile = StudentProfile.objects.get(user=request.user)
        except StudentProfile.DoesNotExist:
            profile = None

        applications = Application.objects.filter(student=request.user).order_by('-applied_at')

        total_applications = applications.count()
        pending_applications = applications.filter(status='pending').count()
        approved_applications = applications.filter(status='accepted').count()

    context = {
        'postings': postings,
        'my_skill_ids': set(profile.skills.values_list('pk', flat=True)) if profile else set(),
        'query': query,
        'job_type': job_type,
        'profile': profile,
        'applications': applications,
        'total_applications': total_applications,
        'pending_applications': pending_applications,
        'approved_applications': approved_applications,
    }
    return render(request, 'index.html', context)


# 2. تسجيل حساب طالب جديد (Register)
def register_user(request):
    if request.method == 'POST':
        form = StudentRegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            user.save()
            StudentProfile.objects.create(
                user=user,
                university=form.cleaned_data['university'],
                department=form.cleaned_data['department'],
                phone=form.cleaned_data.get('phone', '')
            )
            login(request, user)
            display_name = user.first_name or user.username
            messages.success(
                request,
                _tr(
                    request,
                    f"أهلاً بك، {display_name}! تم إنشاء حسابك بنجاح.",
                    f"Hoş geldiniz, {display_name}! Hesabınız başarıyla oluşturuldu.",
                    f"Welcome, {display_name}! Your account has been created successfully.",
                ),
            )
            return redirect('home')
    else:
        form = StudentRegisterForm()
    return render(request, 'register.html', {'form': form})


# 3. تسجيل الدخول الموحد (Login) مع اختيار نوع المستخدم
def login_user(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        user_type = request.POST.get('user_type')

        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)

            if user is not None:
                if user_type == 'admin' and not (user.is_staff or user.is_superuser):
                    messages.error(
                        request,
                        _tr(
                            request,
                            "هذا الحساب لا يمتلك صلاحيات الإدارة!",
                            "Bu hesap yönetici yetkisine sahip değil!",
                            "This account does not have administrator permissions!",
                        ),
                    )
                elif user_type == 'admin' and (user.is_staff or user.is_superuser):
                    login(request, user)
                    messages.success(
                        request,
                        _tr(
                            request,
                            f"مرحباً بك في لوحة الإدارة، {user.username}!",
                            f"Yönetici paneline hoş geldiniz, {user.username}!",
                            f"Welcome to the admin dashboard, {user.username}!",
                        ),
                    )
                    return redirect('admin_dashboard')
                else:
                    login(request, user)
                    messages.success(
                        request,
                        _tr(
                            request,
                            f"أهلاً بعودتك، {user.username}!",
                            f"Tekrar hoş geldiniz, {user.username}!",
                            f"Welcome back, {user.username}!",
                        ),
                    )
                    return redirect('home')
            else:
                messages.error(
                    request,
                    _tr(
                        request,
                        "اسم المستخدم أو كلمة المرور غير صحيحة.",
                        "Hatalı kullanıcı adı veya şifre girdiniz.",
                        "Invalid username or password.",
                    ),
                )
        else:
            messages.error(
                request,
                _tr(
                    request,
                    "اسم المستخدم أو كلمة المرور غير صحيحة.",
                    "Hatalı kullanıcı adı veya şifre girdiniz.",
                    "Invalid username or password.",
                ),
            )
    else:
        form = AuthenticationForm()
    return render(request, 'login.html', {'form': form})


# 4. تسجيل الخروج (Logout)
def logout_user(request):
    logout(request)
    messages.info(
        request,
        _tr(
            request,
            "تم تسجيل الخروج بنجاح.",
            "Başarıyla çıkış yaptınız.",
            "You have been logged out successfully.",
        ),
    )
    return redirect('home')


# 5. التقديم على إعلان (Başvuru Yap)
@login_required(login_url='login')
@transaction.atomic
def apply_job(request, job_id):
    if request.method == 'POST':
        job = get_object_or_404(JobPosting.objects.select_for_update(), id=job_id)
        if job.application_state != "open":
            messages.warning(request, _tr(request, "التقديم غير متاح حالياً.",
                                          "Şu anda başvuru yapılamaz.", "Applications are not open."))
            return redirect("home")
        already_applied = Application.objects.filter(student=request.user, job_posting=job).exists()

        if already_applied:
            messages.warning(
                request,
                _tr(
                    request,
                    "لقد قمت بالتقديم على هذا الإعلان مسبقاً!",
                    "Bu ilana daha önce başvuru yaptınız!",
                    "You have already applied to this posting!",
                ),
            )
        else:
            Application.objects.create(
                student=request.user,
                job_posting=job,
                status='pending'
            )
            messages.success(
                request,
                _tr(
                    request,
                    f"تم إرسال طلبك على إعلان '{job.title}' بنجاح!",
                    f"'{job.title}' ilanına başvurunuz başarıyla iletildi!",
                    f"Your application for '{job.title}' has been submitted successfully!",
                ),
            )

    return redirect(request.META.get('HTTP_REFERER', 'home'))


# 6. واجهة REST API لإرجاع الإعلانات بصيغة JSON
def job_list_api(request):
    postings = JobPosting.objects.filter(is_active=True).annotate(
        applicant_count=Count('applications')
    ).values(
        'id', 'title', 'job_type', 'description', 'created_at', 'company__name', 'company__location', 'applicant_count'
    )
    data = list(postings)
    return JsonResponse(
        {'status': 'success', 'count': len(data), 'job_postings': data},
        safe=False,
        json_dumps_params={'ensure_ascii': False}
    )



# REST API CRUD: ilanlar, şirketler ve beceriler
# Okuma işlemleri herkese açık; yazma işlemleri yalnızca yöneticiye açıktır.
def _api_error(message, status=400):
    return JsonResponse({'status': 'error', 'message': message}, status=status)


def _api_payload(request):
    try:
        payload = json.loads(request.body.decode('utf-8') or '{}')
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None, _api_error('Geçerli bir JSON gövdesi gönderin.')
    if not isinstance(payload, dict):
        return None, _api_error('JSON gövdesi bir nesne olmalıdır.')
    return payload, None


def _api_method_error(request, allowed):
    response = _api_error('Bu HTTP yöntemi desteklenmiyor.', status=405)
    response['Allow'] = ', '.join(allowed)
    return response


def _api_write_permission(request):
    if not is_admin_user(request.user):
        return _api_error('Bu işlem için yönetici yetkisi gerekir.', status=403)
    return None


def _set_schedule(job, data):
    for key in job.DATE_FIELDS:
        if key in data:
            value = data[key]
            if value is not None and not isinstance(value, str):
                raise ValidationError(f"{key}: YYYY-MM-DD")
            setattr(job, key, job._meta.get_field(key).to_python(value or None))
    job.full_clean()


def _job_json(job):
    return {
        'id': job.id,
        'title': job.title,
        'job_type': job.job_type,
        'description': job.description,
        'is_active': job.is_active,
        **{key: getattr(job, key) for key in job.DATE_FIELDS},
        'duration_days': job.duration_days,
        'application_state': job.application_state,
        'created_at': job.created_at.isoformat(),
        'company': {'id': job.company_id, 'name': job.company.name, 'location': job.company.location},
        'skills': [{'id': skill.id, 'name': skill.name} for skill in job.skills.all()],
        'applicant_count': getattr(job, 'applicant_count', job.applications.count()),
    }


@transaction.atomic
def jobs_api(request, job_id=None):
    allowed = ('GET', 'POST', 'PUT', 'PATCH', 'DELETE')
    if request.method not in allowed:
        return _api_method_error(request, allowed)
    if request.method != 'GET':
        denied = _api_write_permission(request)
        if denied:
            return denied

    if request.method == 'GET':
        jobs = JobPosting.objects.select_related('company').prefetch_related('skills').annotate(
            applicant_count=Count('applications', distinct=True)
        ).order_by('-created_at')
        if job_id is not None:
            job = jobs.filter(pk=job_id).first()
            if job is None:
                return _api_error('İlan bulunamadı.', status=404)
            return JsonResponse({'status': 'success', 'job': _job_json(job)})
        data = [_job_json(job) for job in jobs]
        return JsonResponse({'status': 'success', 'count': len(data), 'jobs': data})

    if request.method == 'POST' and job_id is not None:
        return _api_error('Yeni ilan oluşturmak için /api/jobs/ adresini kullanın.', status=405)
    if job_id is None and request.method in ('PUT', 'PATCH', 'DELETE'):
        return _api_error('Güncelleme ve silme için ilan kimliği gereklidir.', status=400)
    job = JobPosting.objects.select_for_update().filter(pk=job_id).first() if job_id is not None else None
    if job_id is not None and job is None:
        return _api_error('İlan bulunamadı.', status=404)
    if request.method == 'DELETE':
        job.delete()
        return JsonResponse({'status': 'success', 'message': 'İlan silindi.'})

    payload, error = _api_payload(request)
    if error:
        return error
    if request.method == 'POST' or request.method == 'PUT':
        missing = [key for key in ('company_id', 'title', 'job_type', 'description') if key not in payload]
        if missing:
            return _api_error('Gerekli alanlar: company_id, title, job_type, description.')
    title = payload.get('title', job.title if job else '').strip()
    description = payload.get('description', job.description if job else '').strip()
    job_type = payload.get('job_type', job.job_type if job else 'internship')
    company_id = payload.get('company_id', job.company_id if job else None)
    if not title or len(title) > 200:
        return _api_error('İlan başlığı boş olamaz ve 200 karakteri aşamaz.')
    if not description:
        return _api_error('İlan açıklaması boş olamaz.')
    valid_types = {value for value, _label in JobPosting.JOB_TYPES}
    if job_type not in valid_types:
        return _api_error('Geçersiz job_type değeri.')
    try:
        company = Company.objects.get(pk=int(company_id))
    except (TypeError, ValueError, Company.DoesNotExist):
        return _api_error('Geçerli bir company_id gönderin.')
    skills = None
    if 'skill_ids' in payload:
        ids = payload['skill_ids']
        if not isinstance(ids, list) or any(not isinstance(item, int) for item in ids):
            return _api_error('skill_ids bir sayı listesi olmalıdır.')
        skills = list(Skill.objects.filter(id__in=ids))
        if len(skills) != len(set(ids)):
            return _api_error('skill_ids içinde bulunmayan bir beceri kimliği var.')
    before = job_snapshot(job) if job else None
    if job is None:
        job = JobPosting(company=company, title=title, job_type=job_type, description=description)
    else:
        job.company, job.title, job.job_type, job.description = company, title, job_type, description
    if 'is_active' in payload:
        if not isinstance(payload['is_active'], bool):
            return _api_error('is_active alanı true veya false olmalıdır.')
        job.is_active = payload['is_active']
    try:
        _set_schedule(job, payload)
    except ValidationError as exc:
        return _api_error(" ".join(exc.messages))
    job.save()
    if skills is not None:
        job.skills.set(skills)
    notify_job_change(job, before)
    job = JobPosting.objects.select_related('company').prefetch_related('skills').annotate(
        applicant_count=Count('applications', distinct=True)
    ).get(pk=job.pk)
    return JsonResponse({'status': 'success', 'job': _job_json(job)}, status=201 if request.method == 'POST' else 200)


def companies_api(request, company_id=None):
    allowed = ('GET', 'POST', 'PUT', 'PATCH', 'DELETE')
    if request.method not in allowed:
        return _api_method_error(request, allowed)
    if request.method != 'GET':
        denied = _api_write_permission(request)
        if denied:
            return denied
    if request.method == 'GET':
        companies = Company.objects.order_by('name')
        if company_id is not None:
            company = companies.filter(pk=company_id).first()
            if company is None:
                return _api_error('Şirket bulunamadı.', status=404)
            return JsonResponse({'status': 'success', 'company': {'id': company.id, 'name': company.name, 'location': company.location, 'website': company.website, 'description': company.description}})
        data = [{'id': x.id, 'name': x.name, 'location': x.location, 'website': x.website, 'description': x.description} for x in companies]
        return JsonResponse({'status': 'success', 'count': len(data), 'companies': data})
    if request.method == 'POST' and company_id is not None:
        return _api_error('Yeni şirket oluşturmak için /api/companies/ adresini kullanın.', status=405)
    if company_id is None and request.method in ('PUT', 'PATCH', 'DELETE'):
        return _api_error('Güncelleme ve silme için şirket kimliği gereklidir.', status=400)
    company = Company.objects.filter(pk=company_id).first() if company_id is not None else None
    if company_id is not None and company is None:
        return _api_error('Şirket bulunamadı.', status=404)
    if request.method == 'DELETE':
        company.delete()
        return JsonResponse({'status': 'success', 'message': 'Şirket silindi.'})
    payload, error = _api_payload(request)
    if error:
        return error
    if request.method in ('POST', 'PUT') and ('name' not in payload or 'location' not in payload):
        return _api_error('name ve location alanları zorunludur.')
    name = payload.get('name', company.name if company else '').strip()
    location = payload.get('location', company.location if company else '').strip()
    website = payload.get('website', company.website if company else '') or ''
    description = payload.get('description', company.description if company else '')
    if not name or len(name) > 150 or not location or len(location) > 150:
        return _api_error('Şirket adı ve konumu zorunludur; ikisi de 150 karakteri aşamaz.')
    if len(website) > 200:
        return _api_error('website 200 karakteri aşamaz.')
    if website:
        try:
            URLValidator()(website)
        except ValidationError:
            return _api_error('website geçerli bir URL olmalıdır.')
    if company is None:
        company = Company(name=name, location=location, website=website or None, description=description)
    else:
        company.name, company.location, company.website, company.description = name, location, website or None, description
    company.full_clean()
    company.save()
    data = {'id': company.id, 'name': company.name, 'location': company.location, 'website': company.website, 'description': company.description}
    return JsonResponse({'status': 'success', 'company': data}, status=201 if request.method == 'POST' else 200)


def skills_api(request, skill_id=None):
    allowed = ('GET', 'POST', 'PUT', 'PATCH', 'DELETE')
    if request.method not in allowed:
        return _api_method_error(request, allowed)
    if request.method != 'GET':
        denied = _api_write_permission(request)
        if denied:
            return denied
    if request.method == 'GET':
        skills = Skill.objects.order_by('name')
        if skill_id is not None:
            skill = skills.filter(pk=skill_id).first()
            if skill is None:
                return _api_error('Beceri bulunamadı.', status=404)
            return JsonResponse({'status': 'success', 'skill': {'id': skill.id, 'name': skill.name}})
        data = [{'id': x.id, 'name': x.name} for x in skills]
        return JsonResponse({'status': 'success', 'count': len(data), 'skills': data})
    if request.method == 'POST' and skill_id is not None:
        return _api_error('Yeni beceri oluşturmak için /api/skills/ adresini kullanın.', status=405)
    if skill_id is None and request.method in ('PUT', 'PATCH', 'DELETE'):
        return _api_error('Güncelleme ve silme için beceri kimliği gereklidir.', status=400)
    skill = Skill.objects.filter(pk=skill_id).first() if skill_id is not None else None
    if skill_id is not None and skill is None:
        return _api_error('Beceri bulunamadı.', status=404)
    if request.method == 'DELETE':
        skill.delete()
        return JsonResponse({'status': 'success', 'message': 'Beceri silindi.'})
    payload, error = _api_payload(request)
    if error:
        return error
    name = payload.get('name', skill.name if skill else '').strip()
    if not name or len(name) > 100:
        return _api_error('Beceri adı boş olamaz ve 100 karakteri aşamaz.')
    if Skill.objects.filter(name__iexact=name).exclude(pk=skill.pk if skill else None).exists():
        return _api_error('Bu beceri zaten kayıtlı.', status=409)
    if skill is None:
        skill = Skill(name=name)
    else:
        skill.name = name
    skill.full_clean()
    skill.save()
    return JsonResponse({'status': 'success', 'skill': {'id': skill.id, 'name': skill.name}}, status=201 if request.method == 'POST' else 200)


# 7. صفحة لوحة التحكم (الملف الشخصي ورفع السيرة الذاتية CV)
@never_cache
@login_required(login_url='login')
@require_safe
def view_cv(request, profile_id):
    documents = StudentCV.objects.all()
    if not is_admin_user(request.user):
        documents = documents.filter(profile__user=request.user)
    document = get_object_or_404(documents, pk=profile_id)
    suffix = Path(document.filename).suffix.lower()
    response = FileResponse(
        BytesIO(document.content),
        as_attachment=suffix != '.pdf',
        filename=document.filename,
        content_type=CONTENT_TYPES.get(suffix, 'application/octet-stream'),
    )
    response['X-Content-Type-Options'] = 'nosniff'
    return response


@login_required(login_url='login')
def profile_view(request):
    profile, created = StudentProfile.objects.get_or_create(user=request.user)

    if request.method == 'POST' and 'save_skills' in request.POST:
        if is_admin_user(request.user):
            return redirect('admin_dashboard')
        field = ModelMultipleChoiceField(queryset=Skill.objects.all(), required=False)
        try:
            selected = list(field.clean(request.POST.getlist('skills')))
        except (ValidationError, OverflowError):
            messages.error(request, _tr(
                request, 'تحقق من المهارات المختارة وحاول مجددًا.',
                'Seçtiğiniz yetenekleri kontrol edip tekrar deneyin.',
                'Check your selected skills and try again.',
            ))
        else:
            profile.skills.set(selected)
            messages.success(request, _tr(
                request, 'تم حفظ مهاراتك.', 'Yetenekleriniz kaydedildi.', 'Your skills have been saved.',
            ))
        return redirect('profile')

    if request.method == 'POST' and 'upload_cv' in request.POST:
        cv_file = request.FILES.get('cv')
        content = read_cv(cv_file)
        if content is None:
            messages.error(request, _tr(
                request,
                "اختر ملف PDF أو DOC أو DOCX صالحًا لا يتجاوز 5 ميغابايت.",
                "En fazla 5 MB boyutunda geçerli bir PDF, DOC veya DOCX dosyası seçin.",
                "Choose a valid PDF, DOC or DOCX file up to 5 MB.",
            ))
            return redirect('profile')
        StudentCV.objects.update_or_create(
            profile=profile, defaults={'filename': cv_file.name, 'content': content},
        )
        messages.success(
            request,
            _tr(
                request,
                "تم رفع السيرة الذاتية بنجاح!",
                "Özgeçmişiniz başarıyla yüklendi!",
                "Your CV has been uploaded successfully!",
            ),
        )
        return redirect('profile')

    applications = Application.objects.filter(student=request.user).order_by('-applied_at')
    job_postings = JobPosting.objects.filter(is_active=True).prefetch_related('skills').annotate(applicant_count=Count('applications')).order_by('-created_at')

    total_applications = applications.count()
    pending_applications = applications.filter(status='pending').count()
    approved_applications = applications.filter(status='accepted').count()

    context = {
        'profile': profile,
        'available_skills': Skill.objects.order_by('name'),
        'my_skill_ids': set(profile.skills.values_list('pk', flat=True)),
        'has_cv': StudentCV.objects.filter(profile=profile).exists(),
        'applications': applications,
        'job_postings': job_postings,
        'total_applications': total_applications,
        'pending_applications': pending_applications,
        'approved_applications': approved_applications,
    }
    return render(request, 'profile.html', context)


# 8. صفحة عرض الإشعارات الخاصة بالطالب
@never_cache
@require_safe
def unread_count(request):
    if not request.user.is_authenticated:
        return JsonResponse({'count': 0}, status=401)
    return JsonResponse({'count': request.user.notifications.filter(is_read=False).count(), 'user': request.user.pk})


@never_cache
@login_required(login_url='login')
@require_safe
def notifications_list(request):
    notifications = list(request.user.notifications.order_by('-created_at', '-pk'))
    for notice in notifications:
        notice.label, notice.display_message = display_parts(notice.event, notice.message)
    # Never mark a concurrent arrival that is not in this page.
    unread = [notice.pk for notice in notifications if not notice.is_read]
    if unread and request.method == 'GET':
        request.user.notifications.filter(pk__in=unread).update(is_read=True)
    return render(request, 'notifications.html', {'notifications': notifications})


# 9. نظام استعادة كلمة المرور (الخطوة 1: التحقق من البريد والهاتف وتوليد الرمز)
def forgot_password_view(request):
    if settings.EMAIL_BACKEND == 'django.core.mail.backends.dummy.EmailBackend':
        messages.error(request, _tr(
            request,
            "استعادة كلمة المرور بالبريد غير متاحة في النسخة التجريبية.",
            "Demo sürümünde e-posta ile parola sıfırlama kullanılamıyor.",
            "Email password reset is unavailable in this demo.",
        ))
        return redirect('login')
    if request.method == 'POST':
        email = request.POST.get('email')
        try:
            phone = PhoneField().clean(request.POST.get('phone'))
        except ValidationError as exc:
            messages.error(request, exc.messages[0])
            return redirect('forgot_password')

        try:
            user = User.objects.get(email=email)
            StudentProfile.objects.get(user=user, phone=phone)

            code = f"{secrets.randbelow(1_000_000):06d}"
            request.session['reset_user_id'] = user.id
            request.session['reset_code'] = code
            request.session['reset_code_expires_at'] = (timezone.now() + timedelta(minutes=10)).timestamp()
            request.session['reset_code_attempts'] = 0
            request.session['code_verified'] = False

            send_mail(
                subject='Staj Portalı parola sıfırlama kodu',
                message=f'Parola sıfırlama kodunuz: {code}. Kod 10 dakika geçerlidir.',
                from_email=None,
                recipient_list=[user.email],
                fail_silently=False,
            )
            messages.success(
                request,
                _tr(
                    request,
                    "تم إرسال رمز التحقق إلى بريدك الإلكتروني.",
                    "Doğrulama kodu e-posta adresinize gönderildi.",
                    "A verification code was sent to your email address.",
                ),
            )
            return redirect('verify_code')

        except (User.DoesNotExist, StudentProfile.DoesNotExist):
            messages.error(
                request,
                _tr(
                    request,
                    "البريد الإلكتروني أو رقم الهاتف غير متطابق مع أي حساب مسجل!",
                    "E-posta adresi veya telefon numarası kayıtlı hiçbir hesapla eşleşmiyor!",
                    "Email address or phone number does not match any registered account!",
                ),
            )

    return render(request, 'forgot_password.html')


# 10. نظام استعادة كلمة المرور (الخطوة 2: التحقق من صحة الرمز المدخل)
def verify_code_view(request):
    user_id = request.session.get('reset_user_id')
    if not user_id or not request.session.get('reset_code'):
        return redirect('forgot_password')

    expires_at = request.session.get('reset_code_expires_at', 0)
    if timezone.now().timestamp() > expires_at:
        for key in ('reset_user_id', 'reset_code', 'reset_code_expires_at', 'reset_code_attempts', 'code_verified'):
            request.session.pop(key, None)
        messages.error(request, _tr(request, "انتهت صلاحية الرمز. ابدأ طلباً جديداً.", "Kodun süresi doldu. Yeni bir istek başlatın.", "The code expired. Please start a new request."))
        return redirect('forgot_password')

    if request.method == 'POST':
        attempts = request.session.get('reset_code_attempts', 0)
        if attempts >= 5:
            for key in ('reset_user_id', 'reset_code', 'reset_code_expires_at', 'reset_code_attempts', 'code_verified'):
                request.session.pop(key, None)
            messages.error(request, _tr(request, "تجاوزت عدد المحاولات. ابدأ من جديد.", "Deneme sınırı aşıldı. Yeniden başlayın.", "Too many attempts. Please start again."))
            return redirect('forgot_password')

        entered_code = request.POST.get('code', '').strip()
        if secrets.compare_digest(entered_code, request.session['reset_code']):
            request.session['code_verified'] = True
            return redirect('reset_password')

        request.session['reset_code_attempts'] = attempts + 1
        messages.error(request, _tr(request, "رمز التحقق غير صحيح.", "Doğrulama kodu hatalı.", "The verification code is incorrect."))

    return render(request, 'verify_code.html')

# 11. نظام استعادة كلمة المرور (الخطوة 3: تعيين كلمة المرور الجديدة)
def reset_password_view(request):
    if request.method != 'POST' and not request.session.get('code_verified'):
        return redirect('forgot_password')
    if request.method == 'POST' and not request.session.get('code_verified'):
        return redirect('forgot_password')

    if request.method == 'POST':
        password1 = request.POST.get('password1')
        password2 = request.POST.get('password2')

        if password1 == password2:
            user_id = request.session.get('reset_user_id')
            user = User.objects.get(id=user_id)
            user.set_password(password1)
            user.save()

            for key in ['reset_user_id', 'reset_code', 'reset_code_expires_at', 'reset_code_attempts', 'code_verified']:
                if key in request.session:
                    del request.session[key]

            messages.success(
                request,
                _tr(
                    request,
                    "تم تغيير كلمة المرور بنجاح، يمكنك تسجيل الدخول الآن.",
                    "Şifreniz başarıyla değiştirildi, şimdi giriş yapabilirsiniz.",
                    "Password changed successfully, you can log in now.",
                ),
            )
            return redirect('login')
        else:
            messages.error(
                request,
                _tr(
                    request,
                    "كلمتا المرور غير متطابقتين.",
                    "Şifreler birbiriyle uyuşmuyor.",
                    "Passwords do not match.",
                ),
            )

    return render(request, 'reset_password.html')


# 12. لوحة القيادة المخصصة للمدير
@login_required(login_url='login')
@user_passes_test(is_admin_user, login_url='home')
def admin_dashboard(request):
    today = timezone.localdate()
    status_filter = request.GET.get('status', 'all').strip()
    search_query = request.GET.get('q', '').strip()

    applications_qs = Application.objects.select_related(
        'student', 'student__profile', 'job_posting', 'job_posting__company'
    ).order_by('-applied_at')

    if status_filter in ['pending', 'accepted', 'rejected']:
        applications_qs = applications_qs.filter(status=status_filter)

    if search_query:
        applications_qs = applications_qs.filter(
            Q(student__username__icontains=search_query) |
            Q(student__first_name__icontains=search_query) |
            Q(student__last_name__icontains=search_query) |
            Q(job_posting__title__icontains=search_query) |
            Q(job_posting__company__name__icontains=search_query)
        )

    recent_actions = LogEntry.objects.select_related('user', 'content_type').order_by('-action_time')[:8]

    context = {
        'registered_students_count': StudentProfile.objects.count(),
        'active_internships_count': JobPosting.objects.filter(
            Q(application_start__isnull=True) | Q(application_start__lte=today),
            Q(application_end__isnull=True) | Q(application_end__gte=today),
            is_active=True, job_type='internship',
        ).count(),
        'partner_companies_count': Company.objects.count(),
        'pending_applications_count': Application.objects.filter(status='pending').count(),
        'recent_applications': applications_qs[:20],
        'recent_actions': recent_actions,
        'status_filter': status_filter,
        'search_query': search_query,
    }
    return render(request, 'admin_dashboard.html', context)


# 13. تحديث حالة الطلب أو حذفه من لوحة القيادة
@login_required(login_url='login')
@user_passes_test(is_admin_user, login_url='home')
@transaction.atomic
def update_application_status(request, app_id, action):
    if request.method == 'POST' and action in ['accept', 'reject', 'delete']:
        app_obj = get_object_or_404(Application.objects.select_for_update(), id=app_id)
        if action == 'accept':
            app_obj.status = 'accepted'
            app_obj.save()
            messages.success(
                request,
                _tr(request, "تم قبول الطلب بنجاح.", "Başvuru başarıyla kabul edildi.", "Application accepted successfully."),
            )
        elif action == 'reject':
            app_obj.status = 'rejected'
            app_obj.save()
            messages.info(
                request,
                _tr(
                    request,
                    "تم تحديث حالة الطلب إلى مرفوض.",
                    "Başvuru durumu reddedildi olarak güncellendi.",
                    "Application status updated to rejected.",
                ),
            )
        elif action == 'delete':
            app_obj.delete()
            messages.warning(
                request,
                _tr(request, "تم حذف الطلب.", "Başvuru silindi.", "Application deleted."),
            )

    referer = request.META.get('HTTP_REFERER', '')
    if referer.startswith(request.build_absolute_uri('/')):
        return redirect(referer)
    return redirect('admin_dashboard')


# 14. إدارة الأقسام داخل التصميم الجديد (الطلاب، الإعلانات، الشركات، المهارات، المستخدمون، الطلبات)
@login_required(login_url='login')
@user_passes_test(is_admin_user, login_url='home')
def dashboard_section(request, section):
    q = request.GET.get('q', '').strip()

    if request.method == 'POST':
        if section == 'skills':
            name = request.POST.get('name', '').strip()
            if name:
                Skill.objects.get_or_create(name=name)
                messages.success(
                    request,
                    _tr(request, "تمت إضافة المهارة بنجاح.", "Yetenek başarıyla eklendi.", "Skill added successfully."),
                )
        elif section == 'companies':
            name = request.POST.get('name', '').strip()
            location = request.POST.get('location', '').strip()
            website = request.POST.get('website', '').strip() or None
            description = request.POST.get('description', '').strip()
            if name and location:
                Company.objects.create(name=name, location=location, website=website, description=description)
                messages.success(
                    request,
                    _tr(request, "تمت إضافة الشركة بنجاح.", "Şirket başarıyla eklendi.", "Company added successfully."),
                )
        elif section == 'jobs':
            field = ModelMultipleChoiceField(queryset=Skill.objects.all(), required=False)
            try:
                selected = list(field.clean(request.POST.getlist('skills')))
            except (ValidationError, OverflowError):
                messages.error(request, _tr(
                    request, "تحقق من المهارات المختارة.", "Seçilen yetenekleri kontrol edin.",
                    "Check the selected skills.",
                ))
                return redirect('dashboard_section', section=section)

            if request.POST.get('action') == 'update_schedule':
                with transaction.atomic():
                    job = get_object_or_404(JobPosting.objects.select_for_update(), pk=request.POST.get('job_id'))
                    before = job_snapshot(job)
                    try:
                        _set_schedule(job, request.POST)
                    except ValidationError as exc:
                        messages.error(request, " ".join(exc.messages))
                    else:
                        job.save(update_fields=job.DATE_FIELDS)
                        notify_job_change(job, before)
                        messages.success(request, _tr(request, "تم تحديث المواعيد.", "Tarihler güncellendi.", "Dates updated."))
                return redirect('dashboard_section', section=section)

            if request.POST.get('action') == 'update_skills':
                with transaction.atomic():
                    job = get_object_or_404(JobPosting.objects.select_for_update(), pk=request.POST.get('job_id'))
                    before = job_snapshot(job)
                    job.skills.set(selected)
                    notify_job_change(job, before)
                messages.success(request, _tr(
                    request, "تم تحديث مهارات الإعلان.", "İlanın yetenekleri güncellendi.",
                    "Posting skills updated.",
                ))
                return redirect('dashboard_section', section=section)

            company_id = request.POST.get('company')
            title = request.POST.get('title', '').strip()
            job_type = request.POST.get('job_type', 'internship')
            description = request.POST.get('description', '').strip()
            is_active = request.POST.get('is_active') == 'on'
            if company_id and title:
                company = get_object_or_404(Company, id=company_id)
                with transaction.atomic():
                    job = JobPosting(
                        company=company, title=title, job_type=job_type,
                        description=description, is_active=is_active
                    )
                    try:
                        _set_schedule(job, request.POST)
                    except ValidationError as exc:
                        messages.error(request, " ".join(exc.messages))
                        return redirect('dashboard_section', section=section)
                    job.save()
                    job.skills.set(selected)
                    notify_job_change(job, None)
                messages.success(
                    request,
                    _tr(request, "تمت إضافة الإعلان بنجاح.", "İlan başarıyla eklendi.", "Posting added successfully."),
                )
        elif section == 'students':
            username = request.POST.get('username', '').strip()
            password = request.POST.get('password', '').strip()
            university = request.POST.get('university', '').strip()
            department = request.POST.get('department', '').strip()
            try:
                phone = PhoneField().clean(request.POST.get('phone'))
            except ValidationError as exc:
                messages.error(request, exc.messages[0])
                return redirect('dashboard_section', section=section)
            if username and password and university and department:
                user, created = User.objects.get_or_create(username=username)
                if created:
                    user.set_password(password)
                    user.save()
                StudentProfile.objects.update_or_create(
                    user=user,
                    defaults={'university': university, 'department': department, 'phone': phone}
                )
                messages.success(
                    request,
                    _tr(
                        request,
                        "تم حفظ ملف الطالب بنجاح.",
                        "Öğrenci profili başarıyla kaydedildi.",
                        "Student profile saved successfully.",
                    ),
                )
        elif section == 'users':
            username = request.POST.get('username', '').strip()
            password = request.POST.get('password', '').strip()
            email = request.POST.get('email', '').strip()
            is_staff = request.POST.get('is_staff') == 'on'
            if username and password:
                user, created = User.objects.get_or_create(username=username, defaults={'email': email})
                user.email = email
                user.is_staff = is_staff
                user.set_password(password)
                user.save()
                messages.success(
                    request,
                    _tr(request, "تم حفظ المستخدم بنجاح.", "Kullanıcı başarıyla kaydedildi.", "User saved successfully."),
                )
        return redirect('dashboard_section', section=section)

    section_titles = {
        'students': _tr(request, "الطلاب", "Öğrenciler", "Students"),
        'jobs': _tr(request, "فرص التدريب والإعلانات", "Staj ve İş İlanları", "Internships & Job Postings"),
        'companies': _tr(request, "الشركات", "Şirketler", "Companies"),
        'applications': _tr(request, "الطلبات والترشيحات", "Başvurular", "Applications"),
        'skills': _tr(request, "المهارات", "Yetenekler", "Skills"),
        'users': _tr(request, "المستخدمون", "Kullanıcılar", "Users"),
    }

    items = []
    if section == 'students':
        qs = StudentProfile.objects.select_related('user', 'resume').defer('resume__content').prefetch_related('skills').order_by('-id')
        if q:
            qs = qs.filter(Q(user__username__icontains=q) | Q(university__icontains=q) | Q(department__icontains=q))
        items = list(qs)
    elif section == 'jobs':
        qs = JobPosting.objects.select_related('company').prefetch_related('skills').order_by('-created_at')
        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(company__name__icontains=q))
        items = list(qs)
    elif section == 'companies':
        qs = Company.objects.order_by('-created_at')
        if q:
            qs = qs.filter(Q(name__icontains=q) | Q(location__icontains=q))
        items = list(qs)
    elif section == 'applications':
        qs = Application.objects.select_related('student', 'job_posting', 'job_posting__company').order_by('-applied_at')
        if q:
            qs = qs.filter(Q(student__username__icontains=q) | Q(job_posting__title__icontains=q))
        items = list(qs)
    elif section == 'skills':
        qs = Skill.objects.order_by('name')
        if q:
            qs = qs.filter(name__icontains=q)
        items = list(qs)
    elif section == 'users':
        qs = User.objects.order_by('-date_joined')
        if q:
            qs = qs.filter(Q(username__icontains=q) | Q(email__icontains=q))
        items = list(qs)
    else:
        return redirect('admin_dashboard')

    context = {
        'section': section,
        'section_title': section_titles.get(section, section),
        'items': items,
        'q': q,
        'companies': Company.objects.all(),
        'skills': Skill.objects.order_by('name'),
        'job_types': JobPosting.JOB_TYPES,
    }
    return render(request, 'dashboard_section.html', context)


# 15. حذف عنصر من أي قسم داخل لوحة القيادة الجديدة
@login_required(login_url='login')
@user_passes_test(is_admin_user, login_url='home')
def delete_section_item(request, section, obj_id):
    if request.method == 'POST':
        model_map = {
            'students': StudentProfile,
            'jobs': JobPosting,
            'companies': Company,
            'applications': Application,
            'skills': Skill,
            'users': User,
        }
        model_cls = model_map.get(section)
        if model_cls:
            obj = get_object_or_404(model_cls, id=obj_id)
            obj.delete()
            messages.warning(
                request,
                _tr(request, "تم حذف العنصر بنجاح.", "Öğe başarıyla silindi.", "Item deleted successfully."),
            )
    return redirect('dashboard_section', section=section)

