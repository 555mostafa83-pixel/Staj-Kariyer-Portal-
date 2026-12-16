# Staj ve İş İlanları Portalı

## Proje Hakkında

Bu Django web uygulaması, öğrencilerin staj ve iş ilanlarını görüntüleyip başvuru yapmasını sağlar. Öğrenciler hesap oluşturabilir, profillerini güncelleyebilir ve özgeçmiş (CV) yükleyebilir. Yönetici panelinden şirketler, ilanlar, beceriler ve başvurular yönetilebilir. Başvuru durumları öğrencilere bildirim olarak gösterilir.

Uygulama Türkçe, İngilizce ve Arapça dil seçeneklerini destekler.

## Kullanılan Teknolojiler

- Python
- Django 6.1
- PostgreSQL
- HTML, CSS ve JavaScript
- Django Templates
- Jazzmin yönetici paneli

## Özellikler

- Öğrenci kaydı, giriş ve çıkış
- Staj ve iş ilanlarını listeleme ve filtreleme
- İlanlara başvuru yapma
- Öğrenci profili ve CV yükleme
- Başvuru durumlarını yönetme
- Kullanıcı bildirimleri
- Parola sıfırlama akışı
- Türkçe, İngilizce ve Arapça arayüz
- İlanları JSON olarak sunan API

## Veritabanı Yapısı

| Model | Açıklama |
| --- | --- |
| `User` | Django kullanıcı hesabı ve kimlik doğrulama bilgileri |
| `StudentProfile` | Öğrencinin üniversite, bölüm, telefon ve CV bilgileri; kullanıcıyla bire bir ilişkilidir |
| `Company` | Şirket adı, konumu, web sitesi ve açıklaması |
| `JobPosting` | Şirketin yayımladığı staj/iş ilanı; şirketle bire çok ilişkisi vardır |
| `Skill` | İlanlarda aranan beceriler; ilanlarla çoktan çoğa ilişkilidir |
| `Application` | Öğrencinin ilana başvurusu, başvuru durumu ve tarihi |
| `Notification` | Kullanıcıya ait bildirimler ve okunma durumu |

## ER Diyagramı ve Normalizasyon

```mermaid
erDiagram
    USER ||--o| STUDENT_PROFILE : has
    USER ||--o{ APPLICATION : submits
    USER ||--o{ NOTIFICATION : receives
    COMPANY ||--o{ JOB_POSTING : publishes
    JOB_POSTING ||--o{ APPLICATION : receives
    JOB_POSTING }o--o{ SKILL : requires
```

Django, `JobPosting` ile `Skill` arasındaki çoktan çoğa ilişki için bir ara tablo oluşturur. Tasarım 3NF hedefiyle düzenlenmiştir: kullanıcı, öğrenci profili, şirket, ilan, beceri, başvuru ve bildirim bilgileri ayrı tablolardadır; ilan tablosu şirketin ayrıntılarını tekrar saklamak yerine `company_id` yabancı anahtarını kullanır. Her tabloda alanlar kendi birincil anahtarına bağlıdır; şirket bilgileri ilan satırlarında, beceri adları da ilişki tablosunda tekrarlanmaz. Böylece kısmi ve geçişli bağımlılıklar azaltılır.

Sorgu örneği: ilan listesinde `Count('applications')` ile başvuru sayısı hesaplanır (`GROUP BY` ve aggregate); yönetici başvurularında `select_related('student', 'job_posting', 'job_posting__company')` ilişkili tabloları JOIN ile getirir.

## Güvenlik

- Parolalar Django'nun `set_password()` yöntemiyle hash'lenerek saklanır.
- Oturum yönetimi Django Sessions ve Authentication middleware ile yapılır.
- CSRF middleware etkindir ve POST formlarında `{% csrf_token %}` koruma kodu bulunur.
- Veritabanı işlemleri Django ORM üzerinden yapılır.
- Yönetici sayfaları yetkili kullanıcılarla sınırlandırılmıştır.
- Gizli anahtar ve veritabanı parolası ortam değişkenleriyle ayarlanmalıdır; GitHub'a gerçek sırlar eklenmemelidir.
- Parola sıfırlama kodu SMTP yapılandırılmadığında geliştirme ortamındaki terminale yazdırılır.

> Üretim ortamında `DJANGO_DEBUG=False`, güçlü ve gizli bir `DJANGO_SECRET_KEY`, HTTPS ve uygun `ALLOWED_HOSTS` kullanılmalıdır.

## API

| Yöntem | Uç nokta | Açıklama |
| --- | --- | --- |
| GET, POST | `/api/jobs/` | İlanları listeler veya yönetici tarafından ilan oluşturur. |
| GET, PUT, PATCH, DELETE | `/api/jobs/<id>/` | Tek ilanı getirir, düzenler veya siler. |
| GET, POST | `/api/companies/` | Şirketleri listeler veya yönetici tarafından şirket oluşturur. |
| GET, PUT, PATCH, DELETE | `/api/companies/<id>/` | Tek şirketi getirir, düzenler veya siler. |
| GET, POST | `/api/skills/` | Becerileri listeler veya yönetici tarafından beceri oluşturur. |
| GET, PUT, PATCH, DELETE | `/api/skills/<id>/` | Tek beceriyi getirir, düzenler veya siler. |

Yazma işlemleri oturum açmış yönetici yetkisi gerektirir ve CSRF middleware korumasına tabidir. Adresler dil öneki olmadan çalışır; dil seçimi arayüzdeki menüden yapılır ve Django dil çerezinde saklanır. JSON isteklerinde `Content-Type: application/json` kullanılmalıdır.

## Kurulum ve Çalıştırma

### Gereksinimler

- Python 3.12 veya üzeri (Django 6.1.3 için)
- PostgreSQL
- Proje bağımlılıkları `requirements.txt` dosyasında listelenmiştir.

### Windows PowerShell

1. Proje klasörünü açın. Komutları, `manage.py` dosyasının bulunduğu proje kök klasöründe çalıştırın.

2. Sanal ortam oluşturup etkinleştirin:

   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

3. Gerekli paketleri yükleyin:

   ```powershell
   pip install -r requirements.txt
   ```

4. PostgreSQL'de `staj_db` adlı veritabanını oluşturun. Ardından aynı PowerShell oturumunda ayarları girin. `postgres-parolaniz` kısmını kendi PostgreSQL parolanızla değiştirin:

   ```powershell
   $env:DJANGO_SECRET_KEY = (python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())")
   $env:DJANGO_DEBUG = "True"
   $env:DJANGO_ALLOWED_HOSTS = "localhost,127.0.0.1"
   $env:DB_NAME = "staj_db"
   $env:DB_USER = "postgres"
   $env:DB_PASSWORD = "postgres-parolaniz"
   $env:DB_HOST = "localhost"
   $env:DB_PORT = "5432"
   ```

5. Veritabanı tablolarını oluşturun:

   ```powershell
   python manage.py migrate
   ```

6. Yönetici hesabı oluşturun:

   ```powershell
   python manage.py createsuperuser
   ```

7. Geliştirme sunucusunu başlatın:

   ```powershell
   python manage.py runserver
   ```

8. Tarayıcıda `http://127.0.0.1:8000/` adresini açın. Yönetici hesabıyla giriş yaptıktan sonra demo için panelden şirket ve ilan ekleyebilirsiniz.

## Render ile yayınlama

1. Render panelinde **New → Blueprint** üzerinden bu deponun `main` dalını seçin.
2. `render.yaml` dosyasındaki web servisi ve PostgreSQL için **Free** planlarını kontrol edin. `INITIAL_ADMIN_PASSWORD` için benzersiz, güçlü bir parola girin ve dağıtımı başlatın.
3. Render, Django anahtarını üretir ve dahili PostgreSQL bağlantısını tanımlar. Derleme sırasında statik dosyalar toplanır. Başlangıçta veritabanı geçişleri uygulanır ve kullanıcı tablosu boşsa `admin` hesabı oluşturulur. Sonraki dağıtımlarda mevcut hesapların parolaları değişmez.
4. Servis **Live** olduğunda HTTPS bağlantısını açın. `/admin/` üzerinden giriş yapın. İlk girişten sonra parolayı değiştirip Render ortamından `INITIAL_ADMIN_PASSWORD` değerini kaldırabilirsiniz. `/dashboard/` sayfasından örnek şirket ve ilan ekleyip `/api/jobs/` sonucunu kontrol edin.

Yerel veriler otomatik aktarılmaz. Ücretsiz Render PostgreSQL veritabanı oluşturulduktan 30 gün sonra sona erer. Web servisi 15 dakika kullanılmazsa uykuya geçer. Yüklenen CV dosyaları kalıcı değildir ve bu yapılandırmada sunulmaz. Demo ortamında e-posta ile parola sıfırlama kapalıdır.

## Depo

GitHub deposu: https://github.com/555mostafa83-pixel/Staj-Kariyer-Portal-




