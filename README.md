# Kararsızım

Kararsızım, gündelik kararlar için Türkçe bir anket uygulaması. Üyeler anket yayımlayabilir; üyeler ve misafirler oy verip sonuçları görebilir. Ortak akış ve anket bağlantıları herkese açıktır. Ürün kuralları ve sonraki fazlar [proje rehberinde](docs/KARARSIZIM.md) yer alır.

## Yerelde çalıştırma

Python 3.12 ve [uv](https://docs.astral.sh/uv/getting-started/installation/) kullanılır. Aşağıdaki adımları repo kökünde çalıştırın.

```sh
if [ ! -f .env ]; then cp .env.example .env; fi
uv sync
uv run python manage.py migrate
uv run python manage.py runserver
```

Tarayıcıda [yerel ana sayfayı](http://127.0.0.1:8000/) açın ve “Anket oluştur”a basıp kayıt olun. Kayıttan sonra açılan formda bir soru ve en az iki seçenek yazın. Beş seçeneğe kadar “Seçenek ekle”yi kullanabilirsiniz. Anketi yayımlayın. Akış kartında oy verdiğinizde sonuçlar aynı kartta açılır. Anket detayında oy verdiğinizde sonuçlar o sayfada görünür. Çıkış yapıp akışa misafir olarak dönerek misafir oyunu da deneyebilirsiniz.

Giriş yaptığınızda kendi anketinizin kartında ve detayında **Anketi kapat** ve **Anketi sil** eylemleri görünür. Kapatılan anket oy almaz, sonuçları görünür kalır. Silme, onay sayfasından sonra anketi, seçeneklerini ve oylarını kalıcı olarak kaldırır.

Misafirken verilen oy, giriş veya kayıt sırasında ilgili hesaba aktarılır. Çıkış yapıp başka bir hesaba girildiğinde önceki hesabın seçimi yeni hesaba aitmiş gibi görünmez.
Eski sürümün misafir çerezleri geçersiz kılınır; bu oylar toplamda kalır ancak yeni hesaplara aktarılmaz.

`DATABASE_URL` boşken Django yerel SQLite veritabanını kullanır. `.env.example` içindeki gizli anahtar yalnızca yerel geliştirme içindir. Ortamda tanımlanan değişkenler `.env` dosyasındaki değerlerin önüne geçer.

## Proje yapısı

- `config/`: Django ayarları, ana URL yönlendirmeleri ve WSGI girişi.
- `accounts/`: kullanıcı modeli, kayıt/giriş formları ve hesap akışları.
- `polls/`: anket, seçenek ve oy modelleri; anket akışı ve oy işlemleri.
- `templates/`: ortak sayfa düzeni ve hesap/anket ekranları.
- `static/`: ortak CSS ve anket seçeneklerini düzenleyen JavaScript.
- `docs/`: ürün gereksinimleri ve oturum devri notları.
- `manage.py`, `pyproject.toml`, `uv.lock`: Django komutları, bağımlılıklar ve kilitli sürümler.

## PyCharm yorumlayıcısı

`uv sync` proje kökünde `.venv` ortamını oluşturur. PyCharm'da **Settings/Preferences → Project → Python Interpreter** bölümünden mevcut ortam olarak `.venv/bin/python` dosyasını seçin. Bu proje yorumlayıcısı seçili değilse Django import'ları editörde çözümlenmemiş görünebilir; terminalde `uv run` ile uygulama çalışırken PyCharm yine de kırmızı işaret gösterebilir.

## Kontroller

Yerel `.env` dosyasında `DATABASE_URL` değerini boş bırakarak aşağıdaki komutları çalıştırın. Django testi ayrı bir SQLite test veritabanında çalışır.

```sh
uv run python manage.py check
uv run python manage.py makemigrations --check --dry-run
DJANGO_DEBUG=True DATABASE_URL= uv run python manage.py test
```

## Supabase PostgreSQL bağlantısı

Uygulama Supabase’e Django ORM üzerinden bağlanır. Django tabloları `kararsizim` şemasında yer alır. Uygulama rolünün `search_path` değeri bu şemayı göstermeli ve şema Data API’nin erişimine açılmamalıdır. Bağlantı dizelerini ve gizli anahtarı ortam değişkeni olarak saklayın. [Supabase Data API ayarları](https://supabase.com/docs/guides/api/securing-your-api)

- `DATABASE_URL` için Supabase panelindeki **Connect** bölümünden PostgreSQL uç noktasını alın ve uygulama rolünün kimlik bilgilerini kullanın. PostgreSQL bağlantıları `sslmode=verify-full` ile doğrulanır; URL'de `sslrootcert` verilmezse repodaki herkese açık Supabase kök sertifikası kullanılır. Yerel geliştirme ve migration için oturum havuzunu veya doğrudan bağlantıyı kullanın. [Supabase bağlantı türleri](https://supabase.com/docs/guides/database/connecting-to-postgres) · [TLS ayarları](https://supabase.com/docs/guides/platform/ssl-enforcement)
- `DJANGO_SECRET_KEY` her ortam için ayrı, rastgele bir anahtar olmalıdır. `DJANGO_DEBUG=False` kullanıldığında güvenli çerezler ve HTTPS yönlendirmesi devreye girer.
- `DJANGO_ALLOWED_HOSTS` için izinli alan adlarını, `DJANGO_CSRF_TRUSTED_ORIGINS` için `https://` dahil güvenilen kaynakları virgülle ayırarak girin.

## Vercel önizleme ve yayın

Vercel, `manage.py` ve `config.settings.WSGI_APPLICATION` üzerinden Django uygulamasını algılar. `STATIC_ROOT` tanımlı olduğu için derleme sırasında `collectstatic` çalışır ve statik dosyalar CDN'den sunulur. Bu kurulumda `api/index.py` veya `vercel.json` gerekmez. [Vercel Django rehberi](https://vercel.com/docs/frameworks/full-stack/django)

GitHub deposunu Vercel'e aktarın ve `main` dalını Production Branch olarak seçin. `Preview` ve `Production` kapsamlarında aşağıdaki değişkenleri ayrı ayrı tanımlayın:

- `DJANGO_SECRET_KEY`: her kapsam için ayrı, güçlü ve rastgele anahtar.
- `DJANGO_DEBUG=False`.
- `DATABASE_URL`: uygulama rolünün Supabase PostgreSQL bağlantısı; Vercel için işlem havuzunu ve TLS doğrulamasını kullanın.
- `DJANGO_ALLOWED_HOSTS` ve `DJANGO_CSRF_TRUSTED_ORIGINS`: özel alan adlarını ekleyin. `VERCEL_URL`, `VERCEL_BRANCH_URL` ve `VERCEL_PROJECT_PRODUCTION_URL` varsa uygulama bunları otomatik olarak izin listesine alır.
- `DJANGO_SECURE_HSTS_SECONDS`: üretim ayarlarında varsayılan 3600 saniyedir; özel bir süre gerekiyorsa ayarlayın.

Vercel proje ayarlarında **Automatically expose System Environment Variables** seçeneğini açın; uygulama Vercel dağıtım alan adlarını bu değişkenlerden okur. `DATABASE_URL` için Supabase'in işlem havuzu URI'sini seçin; yerel sertifika dosyasına işaret eden `sslrootcert` sorgu parametresini Vercel değerine taşımayın. `supabase-ca.crt` repoda bulunduğu için sunucu sertifikası `verify-full` ile doğrulanır.

Vercel Preview ve Production, 50 karakterden kısa, Django’nun geliştirme anahtarı önekiyle başlayan veya düşük karakter çeşitliliğine sahip `DJANGO_SECRET_KEY` değerlerini reddeder. Yerel örnek anahtarı yalnızca geliştirme içindir.

`check --deploy` içindeki `security.W005` ve `security.W021` uyarıları HSTS alt alan adı ve preload politikasıyla ilgilidir. Tüm özel alt alan adlarının HTTPS kullandığı doğrulanmadan bu iki ayarı etkinleştirmeyin.

Önizleme ve canlı verisini ayırmak için ayrı Supabase projeleri ve ayrı `DATABASE_URL` değerleri kullanın. Önizlemeyi üretim dalı dışındaki bir Git dalından başlatın. Her hedef ortamın migration'larını güvenilir bir çalıştırıcıdan bir kez uygulayın: `uv run python manage.py migrate`. Migration komutuna hedef ortama ait `DATABASE_URL` enjekte edilmelidir; derleme sırasında veya istek başına migration çalıştırmayın. Statik dosyaları ve anket/oy akışını hedefe özel veritabanıyla önizlemede doğruladıktan sonra canlı dağıtımı başlatın.
