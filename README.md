# BIRI V3
Python 3.10+ tələb olunur. Terminalda bu qovluğu açın:

    python -m pip install -r requirements.txt
    python server.py

Brauzerdə http://127.0.0.1:8000 açın. index.html faylını birbaşa açmayın.
İki ayrı brauzer sessiyasında müştəri və mütəxəssis hesabı yaradın. Eyni xidmət üzrə sorğu və təklif göndərin, təklifi seçin, işi tamamlayın və rəy yazın. SQLite bazası avtomatik yaranır.
Bu lokal inkişaf versiyasıdır. SMS, ödəniş, admin panel, ayrıca URL-li xidmət səhifələri, real vaxt mesajlaşma və istehsal təhlükəsizlik auditi daxil deyil. Mesajlar açıldıqda yenilənir. Fotolar AI illüstrasiyalarıdır.

## V4 idarəetmə

`python -m flask --app server create-admin` ilə administrator yaradın (minimum 12 simvol şifrə). `python server.py` başladıqdan sonra http://127.0.0.1:8000/admin.html ünvanına daxil olun. İstifadəçi bloklama, kateqoriya əlavə/deaktiv etmə, sifariş ləğvi və əməliyyat tarixçəsi mövcuddur. Yeni kateqoriyalar üçün ayrıca foto hələ yüklənmir. SMS və ödəniş inteqrasiyası yoxdur. İstehsal mühiti üçün sabit SECRET_KEY, HTTPS, CSRF və təhlükəsizlik testləri tələb olunur.

## V5
Profil, portfolio (12 foto, her fayl 3 MB), admin tesdiqi, kredit jurnali, bildirisler, sikayetler ve kateqoriya sekilleri elave edilib. Yeni hesablar 0 kredit ile baslayir; admin kredit verir. Bir teklif ilkin olaraq 1 kreditdir, admin deyise biler. Real odenis yoxdur. SEO yalniz meta description seviyyesindedir. Flask qurasdirilmasi sebeke xetasina gore test muhitinde mumkun olmadi; runtime ve brauzer testleri teleb olunur. Python ve JS sintaksisi yoxlanilib. Istehsal ucun SECRET_KEY, HTTPS, CSRF/rate limiting ve tehlukesizlik auditi teleb olunur.

## V6
Service and city URLs, sitemap.xml, robots.txt, credit packages and manual purchase approval. Package prices are provisional: 10/10 AZN, 30/25 AZN, 60/45 AZN. No payment provider is connected; administrator must independently verify receipt before approval. Set SECRET_KEY to a persistent random secret, BIRI_HTTPS=1 behind HTTPS, and BIRI_BASE_URL to the public origin. City pages are informational, not verified local provider inventories. Flask runtime unavailable in build environment; syntax checks only.

## V7
Admin: kredit paketlerinin yaradılması, redaktəsi, deaktiv edilməsi; alış sorğularının status üzrə maliyyə xülasəsi. Hesab kabinetində cari şifrə ilə şifrə dəyişmə. Mobil CSS və klaviatura fokus göstəriciləri.
Production: Linux hostda `pip install -r requirements.txt gunicorn`, sabit SECRET_KEY, BIRI_HTTPS=1 və BIRI_BASE_URL=https://biri.az mühit dəyişənləri, HTTPS reverse proxy və `gunicorn --bind 127.0.0.1:8000 server:app`. SQLite faylını davamlı diskdə saxlayın və ehtiyat nüsxə alın. SMTP/SMS, şifrə bərpası, WhatsApp nömrəsi və bank inteqrasiyası konfiqurasiya edilməyib. Tam funksional test tələb olunur.

## V8
Yeni kabinet görünüşü, status filtri, mobil menyu, xidmət adı üzrə axtarış, mesaj görünüşü və müştəri hesabına bağlı seçilmiş mütəxəssislər. Şifrə bərpası və SMTP inteqrasiyası əlavə edilməyib. Mesajlar əl ilə yenilənir. Flask olmayan mühitdə yalnız sintaksis yoxlanılıb.

## V9
SMTP_HOST, SMTP_PORT (587), SMTP_FROM, SMTP_USER, SMTP_PASSWORD, PUBLIC_BASE_URL (production HTTPS) environment variables enable verification and reset. Tokens expire after 30 minutes. Set a persistent SECRET_KEY. Email verification is informational, not required for login. Messages and counters poll every five seconds. SMS and legal policies are not included. Existing sessions are not globally revoked by password reset; production hardening remains necessary.

## V10
Mütəxəssis axtarışı: ad, xidmət, şəhər və təsdiq filtri. Şəhəri mütəxəssis özü seçir; köhnə profillərdə boşdur. Axtarış maksimum 100 nəticə qaytarır.
Ehtiyat nüsxə: `python backup.py /private/backup/path`. Nüsxəni ictimai qovluqda saxlamayın. Bərpa etməzdən əvvəl serveri dayandırın və mövcud bazanı ayrıca saxlayın.
İstehsal mühitində sabit SECRET_KEY, BIRI_HTTPS=1, HTTPS reverse proxy və BIRI_BASE_URL təyin edin. Flask development serverini internetə açmayın. Ödəniş provayderi və hüquqi mətnlər hələ təsdiqlənməyib.

## V11
Ana səhifədə 9 xidmət fotosundan ibarət kollaj, 28 alt kateqoriya, rayon/ərazi sahəsi və genişləndirilmiş sorğu anketi. Alt kateqoriya və rayon mövcud sifarişin details sahəsində saxlanılır; ayrıca uyğunlaşdırma filtri deyil. Hüquqi səhifələr ilkin layihədir. Flask mövcud olmadığından tam funksional test aparılmayıb.

## V12
Public profiles: /pro/ID. Matching uses service, city, district and specialty; blank preferences are wildcards. Schedule is informational. Admin service rates override global offer cost. Existing jobs retain empty structured fields.

## V13
Database-backed subcategories and questionnaires, exact date/time availability, matching and notifications, offer comparison. Slots are exact start times, not duration intervals. Admin can add, deactivate and edit questionnaires.

## V14
Yeni pro hesablarına 5 kredit (admin dəyişə bilər). Premium 30 gün / 15 AZN, sponsorlu profil 7 gün / 5 AZN; qiymətlər admin panelində dəyişir. Kampaniya bonusu alış anında sabitlənir. Sponsorlu profillər etiketlənir və önə çəkilir. Köhnə əl ilə təsdiqlənən alışlar ayrıca saxlanılır.

Kart ödənişi üçün real bank/PSP adapteri tələb olunur; bu paket bankla hazır inteqrasiya deyil. BIRI_PAYMENT_URL (HTTPS adapter endpoint), BIRI_PAYMENT_SECRET (güclü ortaq sirr), PUBLIC_BASE_URL (HTTPS) təyin edin. Adapter JSON POST id,cents,currency,callback,return_url qəbul edir, X-Biri-Signature başlığında xam body HMAC-SHA256 hex yoxlayır və checkout_url qaytarır. Adapter yalnız provayderdə təsdiqlənmiş ödənişdən sonra callback ünvanına JSON id,cents,currency=AZN,status=paid göndərməli və eyni qayda ilə imzalamalıdır. Təkrar callback balansı təkrar artırmır. Kart məlumatları BIRI serverində toplanmır. Refund/chargeback və bank uzlaşdırması ayrıca inteqrasiya tələb edir. Konfiqurasiya yoxdursa kart alışları bağlıdır. İstehsala buraxmazdan əvvəl bank sandbox və təhlükəsizlik testləri vacibdir.

## V15
SMS adapter: BIRI_SMS_URL (HTTPS JSON endpoint accepting to/message), BIRI_SMS_TOKEN. No demo OTP. Identity approval is manual after external verification; do not enter document numbers or upload documents. Existing badges reset until V15 verification. Duplicate phone/reference signals are manual review only. Reviews require verified phone and completed owned order. Open job contact masking is heuristic, not full anonymization. Production requires HTTPS (BIRI_HTTPS=1), persistent SECRET_KEY, restricted database/backups, external SMS and identity provider, rate limiting at proxy, and privacy/security review.

## V16 — Mobil infrastruktur
- HTTPS (və ya localhost) tələb olunur. PWA manifest, ikonlar, service worker və oflayn səhifə əlavə edilib. Şəxsi API cavabları keşlənmir.
- Push üçün BIRI_VAPID_PUBLIC (base64url public key), BIRI_VAPID_PRIVATE (PEM fayl yolu), BIRI_VAPID_SUBJECT (mailto: ünvanı) təyin edin. `flask --app server push-dispatch` əmrini hər dəqiqə bir dəfə cron ilə başladın; paralel işə salmayın. Push məzmunu şəxsi məlumat daşımır. iOS 16.4+ üçün ana ekrana quraşdırma tələb olunur.
- Mobil API: GET /api/v1/config, catalog, me, notices; POST /api/v1/token (email,password), revoke, notices-read, push-subscribe (endpoint,keys), push-unsubscribe (endpoint). Token 24 saat etibarlıdır; Authorization: Bearer TOKEN. Mövcud sifariş və ödəniş API-ləri dəyişməyib və sessiya əsaslıdır. Native tətbiqlər üçün bütün əməliyyatların token API-yə köçürülməsi gələcək işdir. Token girişinə istehsalatda reverse proxy rate limit tətbiq edin.
- HTTPS yerləşdirməsində BIRI_HTTPS=1 və sabit SECRET_KEY təyin edin. Real cihaz və push provayderi testi tələb olunur.

## V17
Server-rendered service, city/district and blog pages: /xidmetler, /erazi/..., /bloq. Areas come from actual active specialist profiles. Set PUBLIC_BASE_URL to the production HTTPS origin for canonical links and sitemap.xml. Submit sitemap to Search Console. Blog drafts and published articles are managed in admin.html (same slug updates an article). Promo codes grant specialist credits once per account, with expiry and total redemption limit. Referral links record new registrations; no automatic monetary reward is enabled pending business rules. Set BIRI_GA_ID and BIRI_META_PIXEL_ID to activate optional analytics after consent. No provider IDs are bundled. Review consent/legal requirements and test external tracking before launch.

## V18
Admin panel: analytics, finance, expenses, campaign records and administrator roles. Existing admins are super admins; restricted admins can only access the V18 endpoints allowed by their role. Campaigns are internal records, not external ad delivery. Income includes paid V14 payments and approved legacy purchases (legacy uses request date). Expenses are manually recorded; campaign budgets are not expenses. Historical orders without timestamps are excluded from date filters and counted separately. Activity means latest authenticated API request since V18, not historical sessions. No external analytics integration required.

## V19 — Technical hardening (incremental)
- Existing V18 modules and visual design retained. Added nine additive SQLite indexes and configurable BIRI_DB_PATH; backup follows the same path.
- API POST requests must contain a JSON object. Cross-site browser POSTs rejected except signed payment callback. Fixed old callback path in origin check. Production HTTPS mode requires a stable SECRET_KEY of at least 32 characters. Configure before deployment.
- Session reset on login/register, explicit price validation (also under python -O), conditional job completion, order text bounds, API error responses and cache headers. PWA cache version bumped.
- Run `python -m pip install -r requirements.txt`, then `python -m unittest discover -s tests -v` from project root. Tests use a temporary database. Run `python -m compileall -q .` and `node --check` on public JS files.
- Verification in authoring environment: Python compilation and all JS syntax checks passed; Flask unavailable and package installation failed, so API tests could not run. No live browser, payment, SMS, migration or load tests performed. No full architecture rewrite or security certification. Existing integrations remain subject to their original configuration requirements.

## V20 UI/UX
Responsive visual refresh, admin navigation, account controls and cookie preferences. Existing modal flows and backend retained. Browser and end-to-end tests pending.

## V21
Expanded additive catalog, region administration, alias search and order district suggestions. Existing category records are preserved. Russian aliases are partial; region settlements are partial. Runtime testing requires Flask.

## V22
Ranked initial notifications (top five eligible providers); all eligible providers retain dashboard access. Offer charges recorded for new offers only. Refund requests require admin approval and are credited once. Provider dashboard includes offer statistics and service package management. Packages have a public read API; checkout and profile display are not implemented. Delayed routing, calendar intervals and wizard remain future work. Runtime tests require Flask.

## V23 — integration configuration
Twilio SMS REST adapter is connected to existing OTP flow; legacy HTTPS SMS gateway remains supported. SMTP (including Brevo), VAPID web push and signed generic payment gateway retain existing interfaces. Export variables from `.env.example` using the deployment secret manager; the application does not automatically load this file. Admin V23 displays configuration presence, not connectivity, and never returns secrets. Payment gateway is NOT an Epoint-specific implementation. Google Maps integration is not implemented. No live provider accounts or transactions were tested. Run `flask --app server push-dispatch` periodically for push delivery.

## V24 - Production / beta deployment

Single-host SQLite deployment; one Gunicorn worker with four threads, Caddy automatic HTTPS, persistent volumes, readiness checks and daily SQLite backups (14 copies). PostgreSQL migration is not implemented. Do not scale replicas against this database. No external monitoring or provider activation is included.

1. Install Docker Engine and Compose v2 on the target server. Point your domain DNS to the server and open TCP 80/443.
2. Copy `.env.example` to `.env`, set `BIRI_DOMAIN`, `PUBLIC_BASE_URL=https://your-domain`, and a random `SECRET_KEY` (generate with `python -c "import secrets; print(secrets.token_hex(32))"`). Keep `.env` private (`chmod 600 .env`). Configure provider credentials only when available.
3. `docker compose config --quiet` then `docker compose up -d --build`.
4. `docker compose ps` and `docker compose logs --tail=100 app proxy backup`; verify HTTPS and `/health/ready`.
5. Create admin: `docker compose exec app flask --app server create-admin`.
6. Before beta, run `docker compose exec app python -m unittest discover -s tests -v` and manually test customer/pro/admin workflows and provider sandbox transactions.

Backup files are stored in the `backups` volume. Export copies off-host regularly; local copies do not protect against host loss. To export: `docker compose cp backup:/backups ./backup-export`. For restore, stop app and backup, verify the chosen file with SQLite integrity_check, and replace the database in the data volume using a maintenance container with correct ownership (10001:10001); remove stale WAL/SHM only while stopped. Keep the original database separately and verify readiness after restart. Never run `docker compose down -v` on production.

CI workflow runs Python/JS checks, API tests and image build. Health checks are not an external alerting system. Docker and Flask execution were unavailable in the authoring environment; deployment and live beta acceptance remain unverified.

## V25 — BIRI 1.0 release candidate
See [RELEASE-V25.md](RELEASE-V25.md) for changes, test limitations and launch gates.

## V26
See CLOUD-V26.md for experimental Vercel and Neon deployment instructions.
