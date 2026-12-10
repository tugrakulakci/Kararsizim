# Oturum Devri

Son güncelleme: 11 Aralık 2026

## Proje durumu

Kararsızım, Django 5.2 ile geliştirilen Türkçe anket uygulamasıdır. Uygulama Supabase PostgreSQL kullanır; yerelde `DATABASE_URL` boş bırakılırsa SQLite ile çalışır. Çalışma dalı `main`, uzak depo `origin` ve GitHub deposu `tugrakulakci/Kararsizim` adresidir.

Bu oturumda çalışma ağacındaki önceki fazlardan kalan tüm değişiklikler tek commit olarak `main` dalına alınıp `origin/main` dalına gönderildi. Güncel durumu görmek için `git status --short --branch` çalıştırın.

## Tamamlanan işler

- Anket akışı, oy verme ve sonuç gösterimi; mobil/masaüstü kart tasarımı.
- Anket sahibine anketi kapatma ve onayla silme eylemleri.
- Giriş/kayıt ve misafir oylarının hesaba aktarımı. Hesap değiştirirken önceki hesaba ait seçimin yeni hesapta görünmesine yol açan hata giderildi. Misafir çerezi sürümü `v2` olarak yenilendi; eski oylar toplamda kalır, eski misafir çerezleri yeni hesaba aktarılmaz.
- Supabase PostgreSQL bağlantısı için TLS sertifika doğrulaması ve gerekli Django migration'ları. `polls.0004_vote_voter_key_index` Supabase üzerinde uygulandı.
- Vercel dağıtım ayarları ve kurulum/çalıştırma belgeleri.

## Doğrulama

- Django testleri: 46 test geçti.
- `manage.py check`, `makemigrations --check --dry-run` ve `git diff --check` temiz.
- Supabase üzerinde geçici verilerle hesap değişimi ve oy aktarımı denendi; işlem sonunda test verileri geri alındı.

## Yeni oturum için

Önce `docs/KARARSIZIM.md` içindeki ürün kurallarını ve README'deki çalıştırma talimatlarını okuyun. Sonra kullanıcıdan bir sonraki fazın veya istenen işin kapsamını alın. `.env` içindeki kimlik bilgilerini ekrana basmayın veya repoya eklemeyin.
