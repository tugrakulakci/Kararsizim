# Kararsızım

Kararsızım, gündelik kararlar için Türkçe bir anket uygulaması. Faz 1’de ana sayfanın boş akışı, kayıt, giriş, çıkış ve üyeye açık anket oluşturma başlangıç sayfası çalışır. Ürün kuralları ve sonraki fazlar [proje rehberinde](docs/KARARSIZIM.md) yer alır.

## Yerelde çalıştırma

Python 3.12 ve [uv](https://docs.astral.sh/uv/getting-started/installation/) kullanılır. Aşağıdaki adımları repo kökünde çalıştırın.

```sh
cp .env.example .env
uv sync
uv run python manage.py migrate
uv run python manage.py runserver
```

Tarayıcıda [yerel ana sayfayı](http://127.0.0.1:8000/) açın. “Anket oluştur”a basıp kayıt olun. Kayıt sonrası korumalı başlangıç sayfası açılır. Ardından çıkış yapıp kullanıcı adınız ve parolanızla tekrar giriş yapabilirsiniz.

`DATABASE_URL` boşken Django yerel SQLite veritabanını kullanır. `.env.example` içindeki gizli anahtar yalnızca yerel geliştirme içindir. Ortamda tanımlanan değişkenler `.env` dosyasındaki değerlerin önüne geçer.

## Kontroller

Yerel `.env` dosyasında `DATABASE_URL` değerini boş bırakarak aşağıdaki komutları çalıştırın. Django testi ayrı bir SQLite test veritabanında çalışır.

```sh
uv run python manage.py check
uv run python manage.py makemigrations --check --dry-run
DATABASE_URL= uv run python manage.py test
```

## Supabase PostgreSQL bağlantısı

Uygulama Supabase’e Django ORM üzerinden bağlanır. Bu uygulamaya ayrılmış Supabase projesinin **Data API** ayarından **Enable Data API** seçeneğini ilk migration’dan önce kapatın. Bağlantı dizelerini ve gizli anahtarı ortam değişkeni olarak saklayın. [Supabase Data API ayarları](https://supabase.com/docs/guides/api/securing-your-api#disable-the-data-api)

- `DATABASE_URL` için Supabase panelindeki **Connect** bölümünden alınan PostgreSQL bağlantı dizesini kullanın. Django varsayılan olarak TLS ister. Uygulama çalışırken paylaşımlı işlem havuzu kullanılabilir. Migration için doğrudan bağlantıyı veya oturum havuzunu kullanarak `uv run python manage.py migrate` komutunu hedef ortamda çalıştırın. [Supabase bağlantı türleri](https://supabase.com/docs/guides/database/connecting-to-postgres)
- `DJANGO_SECRET_KEY` her ortam için ayrı, rastgele bir anahtar olmalıdır. `DJANGO_DEBUG=False` kullanıldığında güvenli çerezler ve HTTPS yönlendirmesi devreye girer.
- `DJANGO_ALLOWED_HOSTS` için izinli alan adlarını, `DJANGO_CSRF_TRUSTED_ORIGINS` için `https://` dahil güvenilen kaynakları virgülle ayırarak girin.
