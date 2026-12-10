# Kararsızım

Kararsızım, gündelik kararlar için Türkçe bir anket uygulaması. Üyeler anket yayımlayabilir. Ortak akış ve anket bağlantıları herkese açıktır. Ürün kuralları ve sonraki fazlar [proje rehberinde](docs/KARARSIZIM.md) yer alır.

## Yerelde çalıştırma

Python 3.12 ve [uv](https://docs.astral.sh/uv/getting-started/installation/) kullanılır. Aşağıdaki adımları repo kökünde çalıştırın.

```sh
cp .env.example .env
uv sync
uv run python manage.py migrate
uv run python manage.py runserver
```

Tarayıcıda [yerel ana sayfayı](http://127.0.0.1:8000/) açın ve “Anket oluştur”a basıp kayıt olun. Kayıttan sonra açılan formda bir soru ve en az iki seçenek yazın. Beş seçeneğe kadar “Seçenek ekle”yi kullanabilirsiniz. Anketi yayımlayın, ardından çıkış yapıp anket bağlantısını ve ana sayfadaki akışı misafir olarak açın.

`DATABASE_URL` boşken Django yerel SQLite veritabanını kullanır. `.env.example` içindeki gizli anahtar yalnızca yerel geliştirme içindir. Ortamda tanımlanan değişkenler `.env` dosyasındaki değerlerin önüne geçer.

## Kontroller

Yerel `.env` dosyasında `DATABASE_URL` değerini boş bırakarak aşağıdaki komutları çalıştırın. Django testi ayrı bir SQLite test veritabanında çalışır.

```sh
uv run python manage.py check
uv run python manage.py makemigrations --check --dry-run
DATABASE_URL= uv run python manage.py test
```

## Supabase PostgreSQL bağlantısı

Uygulama Supabase’e Django ORM üzerinden bağlanır. Django tabloları `kararsizim` şemasında yer alır. Uygulama rolünün `search_path` değeri bu şemayı göstermeli ve şema Data API’nin erişimine açılmamalıdır. Bağlantı dizelerini ve gizli anahtarı ortam değişkeni olarak saklayın. [Supabase Data API ayarları](https://supabase.com/docs/guides/api/securing-your-api)

- `DATABASE_URL` için Supabase panelindeki **Connect** bölümünden PostgreSQL uç noktasını alın ve uygulama rolünün kimlik bilgilerini kullanın. Supabase kök sertifikasını kaydedip `sslmode=verify-full` ve `sslrootcert` ile sunucuyu doğrulayın. Yerel geliştirme ve migration için oturum havuzunu veya doğrudan bağlantıyı kullanın. [Supabase bağlantı türleri](https://supabase.com/docs/guides/database/connecting-to-postgres) · [TLS ayarları](https://supabase.com/docs/guides/platform/ssl-enforcement)
- `DJANGO_SECRET_KEY` her ortam için ayrı, rastgele bir anahtar olmalıdır. `DJANGO_DEBUG=False` kullanıldığında güvenli çerezler ve HTTPS yönlendirmesi devreye girer.
- `DJANGO_ALLOWED_HOSTS` için izinli alan adlarını, `DJANGO_CSRF_TRUSTED_ORIGINS` için `https://` dahil güvenilen kaynakları virgülle ayırarak girin.
