# Staj ve İş İlanları Portalı

**[Canlı uygulamayı aç](https://staj-kariyer-portal.onrender.com/)** · [İlanları JSON olarak görüntüle](https://staj-kariyer-portal.onrender.com/api/jobs/) · [Kaynak kodu](https://github.com/555mostafa83-pixel/Staj-Kariyer-Portal-)

## Canlı uygulamayı kullanma

İlanları tarayıcınızdan kurulum yapmadan inceleyebilirsiniz. İlk açılışta ücretsiz sunucunun yanıt vermesi yaklaşık bir dakika sürebilir.

1. Ana sayfada ilan başlığına veya çalışma türüne göre arama yapabilirsiniz.
2. Başvurmak için **Kayıt Ol** üzerinden öğrenci hesabı oluşturup **Giriş Yap** seçeneğiyle oturum açabilirsiniz.
3. Uygun ilanda **Başvur** seçeneğini kullanabilirsiniz. Başvuru durumunu profilinizde, sonucu bildirimlerinizde görebilirsiniz.

Öğrenciler **Profil → Yeteneklerim** bölümünde birden fazla yetenek seçebilir. İlanlarda profil ile eşleşen yetenekler yeşil ve ✓ işaretli görünür. Diğerleri gri görünür. Bu karşılaştırma başvuruyu engellemez. Yönetici, öğrencinin seçtiği yetenekleri **Öğrenciler** bölümünde CV ile birlikte görebilir.

Yönetici yetkisine sahip kullanıcılar [yönetim panelinden](https://staj-kariyer-portal.onrender.com/dashboard/) şirket ve ilan ekleyebilir, başvuruları kabul edebilir veya reddedebilir.

## Proje Hakkında

Bu Django web uygulaması, öğrencilerin staj ve iş ilanlarını görüntüleyip başvuru yapmasını sağlar. Öğrenciler hesap oluşturabilir, profillerini güncelleyebilir ve başvurularını takip edebilir. Yönetici panelinden şirketler, ilanlar, beceriler ve başvurular yönetilebilir. Başvuru durumları öğrencilere bildirim olarak gösterilir.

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
- Öğrenci profilinden CV yükleme ve güncelleme (PDF, DOC veya DOCX, en fazla 5 MB). CV dosyası PostgreSQL’de saklanır. Yalnızca öğrenci kendi dosyasına ve yöneticiler öğrenci dosyalarına erişebilir.
- Başvuru durumlarını yönetme
- Kullanıcı bildirimleri
- Yerel sürümde doğrulama koduyla parola sıfırlama
- Türkçe, İngilizce ve Arapça arayüz
- İlan, şirket ve beceri kayıtları için oluşturma, okuma, güncelleme ve silme (CRUD) işlemlerini destekleyen REST API

## Veritabanı Yapısı

| Model | Açıklama |
| --- | --- |
| `User` | Django kullanıcı hesabı ve kimlik doğrulama bilgileri |
| `StudentCV` | Öğrenci profiline bağlı tek bir CV dosyasının adı ve içeriği |
| `StudentProfile` | Öğrencinin üniversite, bölüm, telefon bilgileri; kullanıcıyla bire bir ilişkilidir |
| `Company` | Şirket adı, konumu, web sitesi ve açıklaması |
| `JobPosting` | Şirketin yayımladığı staj/iş ilanı; şirketle bire çok ilişkisi vardır |
| `Skill` | İlanlarda aranan beceriler; ilanlarla çoktan çoğa ilişkilidir |
| `Application` | Öğrencinin ilana başvurusu, başvuru durumu ve tarihi |
| `Notification` | Kullanıcıya ait bildirimler ve okunma durumu |

## ER Diyagramı ve Normalizasyon

```mermaid
erDiagram
    USER ||--o| STUDENT_PROFILE : has
    STUDENT_PROFILE ||--o| STUDENT_CV : owns
    STUDENT_PROFILE }o--o{ SKILL : has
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
- Şirket ve beceri kayıtları API üzerinden kaydedilmeden önce sunucuda `full_clean()` ile doğrulanır.
- Django ORM, arama değerlerini sorguya parametre olarak geçirerek SQL enjeksiyonuna karşı koruma sağlar.
- Django şablonları, metin alanlarındaki HTML karakterlerini varsayılan olarak kaçış dizilerine dönüştürerek XSS riskini azaltır.
- Yönetici sayfaları yetkili kullanıcılarla sınırlandırılmıştır.
- Gizli anahtar ve veritabanı parolası ortam değişkenleriyle ayarlanmalıdır; GitHub'a gerçek sırlar eklenmemelidir.
- Parola sıfırlama kodu SMTP yapılandırılmadığında geliştirme ortamındaki terminale yazdırılır.

> Üretim ortamında `DJANGO_DEBUG=False`, güçlü ve gizli bir `DJANGO_SECRET_KEY`, HTTPS ve uygun `ALLOWED_HOSTS` kullanılmalıdır.

## REST API ve CRUD işlemleri

| Yöntem | Uç nokta | Açıklama |
| --- | --- | --- |
| GET, POST | `/api/jobs/` | İlanları listeler veya yönetici tarafından ilan oluşturur. |
| GET, PUT, PATCH, DELETE | `/api/jobs/<id>/` | Tek ilanı getirir, düzenler veya siler. |
| GET, POST | `/api/companies/` | Şirketleri listeler veya yönetici tarafından şirket oluşturur. |
| GET, PUT, PATCH, DELETE | `/api/companies/<id>/` | Tek şirketi getirir, düzenler veya siler. |
| GET, POST | `/api/skills/` | Becerileri listeler veya yönetici tarafından beceri oluşturur. |
| GET, PUT, PATCH, DELETE | `/api/skills/<id>/` | Tek beceriyi getirir, düzenler veya siler. |

Yazma işlemleri oturum açmış yönetici yetkisi gerektirir ve CSRF middleware korumasına tabidir. Adresler dil öneki olmadan çalışır; dil seçimi arayüzdeki menüden yapılır ve Django dil çerezinde saklanır. JSON isteklerinde `Content-Type: application/json` kullanılmalıdır.

## Render üzerinde yayınlama (Deployment)

Uygulama [Render üzerinde](https://staj-kariyer-portal.onrender.com/) HTTPS ile yayımlanmıştır. Dağıtım süreci [render.yaml](https://github.com/555mostafa83-pixel/Staj-Kariyer-Portal-/blob/main/render.yaml) dosyasında tanımlanır.

1. Render, GitHub'daki `main` dalından web servisini ve PostgreSQL veritabanını yapılandırır. Django, veritabanına dahili bağlantı üzerinden erişir.
2. Derleme sırasında `requirements-render.txt` içindeki paketler yüklenir ve statik dosyalar WhiteNoise için toplanır.
3. Başlangıçta `render-start.sh` veritabanı geçişlerini uygular. Kullanıcı tablosu boşsa ilk yönetici hesabı oluşturulur. Gunicorn uygulamayı başlatır.
