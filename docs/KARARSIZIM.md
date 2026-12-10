# Kararsızım — Prototip rehberi

Kararsızım, gündelik bir kararı başkalarına danışmak için kullanılan Türkçe bir anket uygulaması. Örneğin Deniz, “Bu akşam ne yapsam?” diye sorup “Sinemaya git” ve “Yeni açılan restoranı dene” seçeneklerini yayımlar. Bağlantıyı açan Ece, hesap açmadan birini seçer ve sonucu görür. Ece kendi sorusunu sormak istediğinde üye olur.

**Codex ile başlamak için** bu dosyayı uygulama reposunun köküne koy ve aşağıdaki **Faz 1** promptunu Codex’e gönder. Her faz, sonraki oturumda da kullanılabilecek ayrı bir prompt ve bitirme ölçütü içerir.

## Ürün kuralları

| İşlem | Misafir | Oturum açmış üye |
| --- | --- | --- |
| Ortak akıştaki tüm anketleri ve tekil anket bağlantılarını açmak | Evet | Evet |
| Bir ankette tek seçenek için oy vermek | Evet | Evet |
| Soru ve 2–5 seçenekle anket yayımlamak | Kayıt veya giriş gerekir | Evet |
| Anket sahibini görmek | Kullanıcı adı görünür | Kullanıcı adı görünür |

Takip mekanizması yoktur. Her anket yayımlandığı anda ortak akışa girer. Yazarın e-postası herkese açık sayfalarda, sayfa kaynağında ve tarayıcıya gönderilen anket verilerinde gizli kalır. Oy verenlerin adları yayımlanmaz.

### Prototip için seçilen varsayılanlar

- Ortak akış en yeni anketten en eskiye sıralanır. Aynı zamanda yayımlanan anketlerde kimlik alanı ikinci sıralama ölçütüdür. Sayfa başına 20 anket gösterilir ve eski anketlere sayfalamayla erişilir.
- Anket tek bir metin sorusundan ve metin seçeneklerinden oluşur. Soru en fazla 200, seçenek en fazla 80 karakterdir. Baş ve son boşluklar temizlenir. Dolu seçenek sayısı 2–5 olmalıdır. Aynı metnin büyük/küçük harf farkıyla tekrarına form hatası gösterilir. Kullanılmayan isteğe bağlı alanlar boş kalabilir.
- Anketler yazarları kapatana kadar açıktır. Yazar kendi anketinde de oy verebilir. Gönderilmiş oy değiştirilemez. Kapalı anket yeni oy almaz; akışta ve doğrudan bağlantısında sonuçları görünür. Yazar giriş yaptığında anketini kapatabilir veya onay ekranından kalıcı olarak silebilir. Herkes oy vermeden de “Sonuçları gör” bağlantısıyla dağılıma bakabilir.
- Kayıt için kullanıcı adı, e-posta ve parola zorunludur. Kullanıcı adı ve e-posta ayrı ayrı benzersizdir. Üye, kullanıcı adı ve parolasıyla giriş yapar. E-posta doğrulaması, parola sıfırlama, yorum, bildirim, görsel yükleme ve kullanıcıların yayımlanmış anketleri düzenlemesi ileri sürümlere bırakılır.
- Kullanıcı adında `a-z` harfleri, Türkçe harfler, rakamlar ve alt çizgi kullanılabilir. Kayıt ve giriş Türkçe büyük-küçük harf eşlemesini kullanır. `İ/i` ve `I/ı` ayrı eşleşme çiftleridir.

## Ekranlar ve etkileşim

| Ekran | Kullanıcının gördüğü ve yaptığı |
| --- | --- |
| Ana sayfa · `/` | Üstte Kararsızım ve “Anket oluştur” eylemi. Misafire “Giriş yap”, üyeye kullanıcı adı ve “Çıkış yap” gösterilir. Her kartta soru, yazarın kullanıcı adı, seçenekler, toplam oy ve kalıcı detay bağlantısı bulunur. Sahibine “Anketi kapat” ve “Anketi sil” eylemleri görünür. Akış boşsa “Henüz anket yok. İlk soruyu sen sor.” ve oluşturma düğmesi görünür. |
| Anket · `/anket/<id>/` | Doğrudan bağlantıyla açılır. Seçim tek başına oy göndermez. Kullanıcı bir seçeneği işaretler ve “Oy ver” düğmesine basar. Başarılı işlemden sonra aynı anketin sonuçları açılır. Daha önce oy verdiyse seçtiği şık işaretlidir. Kapalı ankette yalnızca sonuçlar görünür. Sahibi kapatma ve silme eylemlerini kullanır. Olmayan anket için 404 sayfasından akışa dönülebilir. |
| Sonuçlar · `/anket/<id>/?gorunum=sonuclar` | Seçenek sırası korunur. Her satırda seçenek adı, oy sayısı, tam sayıya yuvarlanmış yüzde ve yatay çubuk bulunur. Toplam 0 ise tüm yüzdeler %0 ve mesaj “Henüz oy yok.” olur. Oy vermeyen kişi “Oy ver” ile seçim ekranına dönebilir. |
| Yeni anket · `/anket/yeni/` | İlk açılışta soru ve iki seçenek alanı vardır. “Seçenek ekle” ile beşe kadar çıkılır. İkinin üzerindeki seçenekler kaldırılabilir. “Anketi yayımla” başarılı olunca detay sayfasına götürür. Hata ilgili alanın yanında görünür ve yazılanlar korunur. |
| Kayıt ve giriş · `/kayit/` ve `/giris/` | Misafir “Anket oluştur”a bastığında giriş ekranında hem giriş hem kayıt yolu sunulur. İki yol da başarılı olunca kullanıcı anket formuna döner. Ana menüden normal giriş yapan kişi ortak akışa gider. |

### Görsel dil

Kırık beyaz zemin (`#F5F4F8`), beyaz kartlar ve koyu metin (`#242238`) kullan. Ana düğmeler mor (`#7041DF`) üzerine beyaz yazılı olsun. Seçilen şıkkı açık lila dolguyla ve mor kenarlıkla vurgula. Sonuç çubuklarında mavi (`#4D74D9`) ve turkuaz kullan; kartların üst kenar vurguları mor, mavi ve turkuaz arasında değişebilir. Sayılar çubukların dışında, koyu ve okunaklı kalsın.

Telefon ekranında tek sütun kullan; geniş ekranlarda kartları yan yana yerleştir. Kartın en belirgin metni soru olsun. Şıkların tüm satırı seçilebilsin. Yerleşimi 360 piksel genişlikte ve uzun Türkçe sorularla dene. Sistem yazı tipleri, belirgin klavye odağı, etiketli radyo düğmeleri ve en az 44 piksel yüksekliğinde dokunma alanları kullan.

## Teknik tasarım

**Tek repo ve tek Django uygulama sunucusu.** Python ve Django; hesaplar, oturumlar, formlar, yetki kontrolleri ve HTML üretiminden sorumludur. Supabase, PostgreSQL veritabanını barındırır. Vercel, Django uygulamasını sunar. Arayüz Django Templates, CSS ve sade JavaScript kullanır. JavaScript’in ilk görevi seçenek alanlarını ekleyip kaldırmaktır. Oy verme ve üyelik standart HTML formlarıyla çalışır.

Önerilen yerleşim: `config/` altında ayarlar ve ana URL’ler, `accounts/` altında kullanıcı modeli ve üyelik, `polls/` altında anketler ve oylar, `templates/` altında sayfalar, `static/` altında CSS ve JavaScript. Bağımlılıklar ve yerel başlatma adımları repo kökünde bulunur.

| Kayıt | Alanlar ve bütünlük kuralları |
| --- | --- |
| Kullanıcı | İlk migration’dan önce Django `AbstractUser` tabanlı model ve `AUTH_USER_MODEL` tanımlanır. Kullanıcı adı ve zorunlu e-postanın harf büyüklüğü farkıyla tekrar kaydını veritabanı da engeller. Parolayı Django’nun parola yönetimi saklar. |
| Anket | Yazar, soru, oluşturulma zamanı. Yazar sunucudaki oturumdan alınır. Anket ve seçenekleri tek veritabanı işlemi içinde oluşturulur. |
| Seçenek | Anket, metin ve sıra. Aynı anket içinde sıra benzersizdir. Formda girilen sıra sonuçlarda da kullanılır. |
| Oy | Anket, seçenek, oy sahibi anahtarı, zaman. Anket ile oy sahibi anahtarı birlikte benzersizdir. Sunucu seçeneği ilgili anketin seçenekleri içinden bulur. Sayılar oy kayıtlarından hesaplanır. |

### Oy verme davranışı

1. Üyenin oy anahtarını sunucuda hesap kimliğinden üret. Misafir için anket formunu gösterirken rastgele bir tarayıcı kimliği oluştur ve imzalı, kalıcı, `HttpOnly`, `SameSite=Lax` çerezde tut. Canlı ortamda `Secure` kullan. Misafir ve üye anahtarlarına farklı önekler ver. Oy sahibi anahtarını form alanından kabul etme.
2. Oy isteğini CSRF korumalı `POST /anket/<id>/oy/` ile işle. Misafir çerezi yoksa formu yeniden aç ve oy kaydetmeden tekrar denemesini iste. Seçim eksikse veya başka ankete aitse toplam değişmez. Mevcut oy ve eşzamanlı çift tıklama durumunda benzersizlik kısıtı ikinci kaydı engeller. Başarılı POST sonrasında detay sayfasına yönlendir.
3. Misafir giriş yaptığında misafir oylarını, o ankette henüz üye oyu yoksa hesabına aktar; girişten sonra misafir çerezini temizle. İki kimliğin de geçmişte oyu varsa üyenin seçimini göster ve geçmiş toplamı koru. Çıkış ve hesap değiştirme sonrasında eski tarayıcı kimliği yeni hesaba taşınmaz. Üye olarak verilen oy, giriş yapılan diğer cihazlarda da hesaptan tanınır.
4. Misafir oyu tarayıcı düzeyinde tanınır. Çerez silme veya başka bir tarayıcı kullanma yeni bir misafir kimliği oluşturabilir. Prototipte kişi başına mutlak tek oy garantisi yoktur. IP adresi veya cihaz parmak izi toplama.

### Çalıştırma ve yayın

- Ortam ayarlarını `DATABASE_URL`, `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS` ve `DJANGO_CSRF_TRUSTED_ORIGINS` üzerinden oku. Repoya örnek değerlerle `.env.example` ekle. Gerçek parolaları ve bağlantı dizelerini ortam ayarlarında sakla.
- Django ORM üzerinden PostgreSQL’e bağlan. Django tablolarını Supabase Data API erişiminin dışında tut. Tarayıcının veritabanı anahtarına ihtiyacı yoktur. İzole yerel geliştirme ve test için SQLite kullanılabilir. Önizlemede oy benzersizliği ve migration’lar gerçek PostgreSQL üzerinde de doğrulanır.
- Vercel çalışma ortamı için Supabase işlem havuzunu kullan. Sürücüde sunucu tarafı prepared statement kullanımını bu moda uygun yapılandır. Migration’ları uygun doğrudan bağlantı veya oturum havuzuyla hedef ortamda bir kez çalıştır. Her HTTP isteğinde ya da her önizleme derlemesinde ortak veritabanına migration çalıştırma. [Supabase PostgreSQL bağlantı rehberi](https://supabase.com/docs/guides/database/connecting-to-postgres)
- Vercel’in Django desteğine uygun giriş noktasını ve statik dosya çıktısını yapılandır. Önizleme ve canlı verilerini ayır. Oturumları veritabanında sakla. Canlı ayarlarda HTTPS, güvenli çerezler, izinli alan adları ve kapalı hata ayıklama kullan. Kişiye özel oy ve oturum bilgisi içeren HTML’yi ortak CDN önbelleğine alma. [Vercel Django rehberi](https://vercel.com/docs/frameworks/full-stack/django)

## Codex’e sırayla verilecek promptlar

Her promptun sonunda o fazın çalışan çıktısı, yapılan kontroller ve yerelde deneme adımları bulunmalı. Sonraki faza yeni promptla başlanır.

### Faz 1 — Çalışan iskelet ve üyelik

```text
Repo kökündeki KARARSIZIM.md dosyasını ve mevcut proje talimatlarını oku. Yalnızca Faz 1’i uygula. Django projesini, Türkçe temel şablonu, sade açık temayı ve ortak akışın boş durumunu kur. Özel kullanıcı modelini ilk migration’dan önce tanımla. Kullanıcı adı, e-posta ve parolayla kayıt, kullanıcı adıyla giriş ve POST ile çıkış ekle. Supabase PostgreSQL bağlantısını ortam değişkeninden al. Yerel kurulum ve test komutlarını README’ye yaz. Anket oluşturma bağlantısının misafiri girişe ve kayıt sonrasında korumalı bir başlangıç sayfasına döndürmesini sağla. Dönüş adreslerini yerel güvenli yollarla sınırla. Kontrolleri çalıştır, sonucu bildir ve bu fazda dur.
```

**Bittiğinde:** Temiz kurulumda migration’lar uygulanır. Misafir ana sayfayı açar. Yeni kullanıcı kaydolup çıkış ve tekrar giriş yapar. Yinelenen kullanıcı adı veya e-posta reddedilir. Herkese açık sayfada yalnızca kullanıcı adı görünür.

### Faz 2 — Anket oluşturma ve ortak akış

```text
KARARSIZIM.md dosyasını oku. Faz 1'in mevcut üyelik akışını kullanarak yalnızca Faz 2’yi uygula. Anket ve seçenek modellerini, migration’ları, gerçek oluşturma formunu, sayfalı ortak akışı ve kalıcı detay adresini ekle. Arayüzde iki seçenekle başla, sade JavaScript ile beşe kadar alan ekleme ve kaldırma sağla. Sunucuda sahipliği, soru ve seçenek kurallarını doğrula. Form hatasında girilmiş değerleri koru. Geçerli anketi tek işlemde kaydet ve detayına yönlendir. Bu fazda çalışmayan oy düğmesi gösterme. Misafir erişimini, 1/2/5/6 seçenek sınırlarını ve ikinci bir kullanıcının aynı anketi görebildiğini test et. Çalıştırdığın kontrolleri bildir ve dur.
```

**Bittiğinde:** Misafirin doğrudan oluşturma isteği kayıt üretmez. Üyenin iki veya beş geçerli seçenekle yayımladığı anket, çıkış yaptıktan sonra da hem akışta hem kendi bağlantısında görünür. Hatalı gönderim geride yarım anket bırakmaz.

### Faz 3 — Misafir ve üye oyları, sonuçlar

```text
KARARSIZIM.md dosyasındaki “Oy verme davranışı” bölümünü uygula. Yalnızca Faz 3 üzerinde çalış. Akışa ve detay sayfasına tek seçimli oy formunu bağla. Üye ve misafir oylarını, veritabanı benzersizlik kısıtını ve sonuç görünümünü ekle. Aynı tarayıcıda misafirken verilen oyun giriş sonrasında tanınmasını sağla. Eksik seçim, farklı ankete ait seçenek, tekrar gönderim, yenileme, çerez yokluğu, sıfır oy ve aynı hesaptan ikinci cihaz senaryolarını test et. Sonuçların seçim bazında oy sayısını, yüzdeyi, toplamı ve varsa kullanıcının seçimini gösterdiğini doğrula. Sonuçları bildir ve dur.
```

**Bittiğinde:** Misafir sinemaya, ayrı tarayıcıdaki üye restorana oy verince toplam 2 ve iki oran da %50 görünür. Misafirin yeniden göndermesi, ardından aynı tarayıcıda hesap açıp aynı ankete dönmesi toplamı artırmaz.

### Faz 4 — Mobil arayüz ve Vercel önizlemesi

```text
KARARSIZIM.md dosyasını oku ve yalnızca Faz 4’ü uygula. Çalışan ekranlara rehberdeki renkleri, mobil yerleşimi, klavye odağını ve hata durumlarını uygula. Django testlerini ve yayın ayarlarıyla check --deploy kontrolünü çalıştır. Vercel Django giriş noktasını, statik dosyaları ve Supabase PostgreSQL bağlantısını doğrula. Ayrı bir önizleme ortamı yapılandırılmışsa oraya dağıtıp aşağıdaki uçtan uca denemeyi çalıştır. Erişim eksikse yerel kontrolleri tamamla, gereken ortam değişkenlerinin adlarını ve kesin yayın adımlarını README’ye yaz. Hangi adımların gerçekten doğrulandığını ve varsa önizleme adresini bildir. Bu fazın yayın hedefi önizlemedir.
```

**Önizlemede son deneme**

1. Telefonda ana sayfayı misafir olarak aç. Akışı gez ve bir anketin doğrudan bağlantısını aç.
2. “Anket oluştur”a dokun, kayıt ol, forma dön ve “Bu akşam ne yapsam?” anketini iki seçenekle yayımla.
3. Bağlantıyı başka bir tarayıcıda aç. Oturum açmadan oy ver, sayfayı yenile ve toplamın bir kaldığını gör.
4. Yazar olarak diğer seçeneğe oy ver. İki tarayıcıda da sonuçlar yenilendiğinde toplam 2 olmalı. Ortak akışta ve sayfa kaynağında yazarın e-postası görünmemeli.
5. Önizlemede CSS ve JavaScript’in yüklendiğini, beşinci seçenekten sonra ekleme sınırını ve küçük ekranda klavyeyle formun tamamlanabildiğini doğrula. Yeni dağıtımdan sonra anket ve oylar korunmalı.
