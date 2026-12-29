# TSTT – Teknik Servis ve Tamir Takip Sistemi (SE342 Final)

SE342 vize projesinde tasarlanan Teknik Servis ve Tamir Takip Sistemi'nin çalışan uygulaması.
Vize gereksinimleri (FR-01–FR-10, NFR-01–NFR-03), varsayımları ve veritabanı şeması değiştirilmeden uygulanmıştır.
Finalde eklenen yeni modül: **Teknisyen iş yükü uyarısı** (Seçenek 3 – Kurallı uyarı, FR-11 ve FR-12).

## Teknolojiler
- Python 3.14, Flask 3.1, pyodbc 5.5
- Microsoft SQL Server, ODBC Driver 18 for SQL Server
- Windows kimlik doğrulaması (Trusted_Connection). Kodda parola veya gizli anahtar yoktur.

## Klasör yapısı
| Yol | İçerik |
|---|---|
| `app.py` | Flask uygulaması: rol seçimi, müşteri, teknisyen ve servis görevlisi ekranları, yeni modül |
| `db.py` | Veritabanı bağlantısı |
| `baglanti_testi.py` | Bağlantıyı ve tablo kayıt sayılarını kontrol eden yardımcı betik |
| `templates/` | HTML şablonları |
| `db/schema.sql`, `db/seed.sql` | Vize veritabanı şeması ve örnek veriler (değiştirilmedi) |
| `db/queries.sql`, `db/kisit_testleri.sql` | Vize rapor sorguları ve kısıt testleri |

## Kurulum ve çalıştırma
1. SQL Server'da `teknik_servis` adında bir veritabanı oluşturun. Bu veritabanında sırasıyla `db/schema.sql` ve `db/seed.sql` dosyalarını çalıştırın.
2. Proje klasöründe sanal ortamı kurun ve paketleri yükleyin:
   ```
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. (İsteğe bağlı) Bağlantıyı kontrol edin: `python baglanti_testi.py`
4. Uygulamayı başlatın: `python app.py`, sonra tarayıcıda `http://127.0.0.1:5000` adresini açın.

Sunucu veya veritabanı adı farklıysa `TSTT_SUNUCU` ve `TSTT_VERITABANI` ortam değişkenleriyle değiştirilebilir. Varsayılanlar `localhost` ve `teknik_servis`.

## Kullanım
Kimlik doğrulama vize kapsamı dışında olduğundan (Kapsam dışı), giriş ekranında bir rol ve kayıtlı bir kişi seçilir:
- **Müşteri:** cihaz kaydı (FR-01), servis talebi açma (FR-02), teklifi kabul/ret (FR-06)
- **Teknisyen:** incelemeye alma (FR-04), teklif hazırlama (FR-05), onarımı tamamlama (FR-07)
- **Servis görevlisi:** atama (FR-03), teslim (FR-08), açık talepler raporu (FR-09), karar bekleyen teklifler raporu (FR-10), **iş yükü uyarısı (FR-11, FR-12)**

## Yeni modül: Teknisyen iş yükü uyarısı
- **FR-11:** Atama ve teslim ekranında, açık talep sayısı 3 veya daha fazla olan teknisyen için uyarı gösterilir; 3'ün altındaysa gösterilmez. Açık talep, FR-09'daki tanımla aynıdır: durumu TESLIM_EDILDI ve KAPANDI dışında olan talep.
- **FR-12:** Uyarı her ekran açılışında veritabanındaki güncel veriden yeniden hesaplanır. Atama, teslim veya ret sonrası sonuç değişir.
- Veritabanı şemasında değişiklik yapılmadı. Eşik değeri `app.py` içindeki `YOGUNLUK_ESIGI` sabitindedir.
