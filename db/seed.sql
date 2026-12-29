-- =============================================================
-- Teknik Servis ve Tamir Takip Sistemi - seed.sql
-- schema.sql'den sonra, boş tablolara çalıştırılır.
-- Talepler sekiz durumun hepsini örnekler.
-- =============================================================

INSERT INTO musteri (ad, soyad, telefon, eposta) VALUES
(N'Ali',    N'Yılmaz', '05321112233', 'ali.yilmaz@ornek.com'),
(N'Ayşe',   N'Demir',  '05332223344', NULL),
(N'Mehmet', N'Kaya',   '05343334455', 'mehmet.kaya@ornek.com'),
(N'Zeynep', N'Şahin',  '05354445566', NULL);

INSERT INTO servis_gorevlisi (ad, soyad) VALUES
(N'Elif', N'Arslan'),    -- id 1
(N'Burak', N'Çelik');    -- id 2

INSERT INTO teknisyen (ad, soyad) VALUES
(N'Can',   N'Öztürk'),   -- id 1
(N'Deniz', N'Aydın'),    -- id 2
(N'Emre',  N'Koç');      -- id 3

INSERT INTO cihaz (musteri_id, tur, marka, model, seri_no) VALUES
(1, 'LAPTOP',  N'HP',      N'Pavilion 15',   'HP-PV15-0001'),   -- id 1
(1, 'TELEFON', N'Samsung', N'Galaxy S23',    'SM-S23-0002'),    -- id 2
(2, 'TABLET',  N'Apple',   N'iPad Air',      'AP-IPA-0003'),    -- id 3
(2, 'LAPTOP',  N'Lenovo',  N'ThinkPad E14',  'LN-TPE14-0004'),  -- id 4
(3, 'TELEFON', N'Xiaomi',  N'Redmi Note 12', 'XM-RN12-0005'),   -- id 5
(3, 'LAPTOP',  N'Asus',    N'VivoBook 15',   'AS-VB15-0006'),   -- id 6
(4, 'TABLET',  N'Samsung', N'Galaxy Tab S9', 'SM-TS9-0007'),    -- id 7
(4, 'TELEFON', N'Apple',   N'iPhone 13',     'AP-IP13-0008'),   -- id 8
(1, 'DIGER',   N'Sony',    N'WH-1000XM4',    'SN-WH4-0009');    -- id 9

INSERT INTO servis_talebi
    (cihaz_id, ariza_aciklamasi, durum, acilis_tarihi,
     teknisyen_id, atayan_gorevli_id,
     teklif_tutari, teklif_aciklamasi, teklif_durumu,
     karar_tarihi, teslim_tarihi)
VALUES
-- 1: ACIK (henüz atanmadı)
(1, N'Ekran açılmıyor.', 'ACIK', '2026-12-07 09:15',
 NULL, NULL, NULL, NULL, NULL, NULL, NULL),
-- 2: ATANDI (teknisyen 1)
(2, N'Şarj olmuyor.', 'ATANDI', '2026-12-06 10:00',
 1, 1, NULL, NULL, NULL, NULL, NULL),
-- 3: INCELEMEDE (teknisyen 1)
(3, N'Dokunmatik ekran tepki vermiyor.', 'INCELEMEDE', '2026-12-05 11:30',
 1, 2, NULL, NULL, NULL, NULL, NULL),
-- 4: TEKLIF_BEKLIYOR (teknisyen 1, müşteri kararı bekleniyor)
(4, N'Klavyenin bazı tuşları çalışmıyor.', 'TEKLIF_BEKLIYOR', '2026-12-04 14:00',
 1, 1, 1500.00, N'Klavye değişimi.', 'BEKLIYOR', NULL, NULL),
-- 5: TEKLIF_BEKLIYOR (teknisyen 2, müşteri kararı bekleniyor)
(5, N'Ekran kırık.', 'TEKLIF_BEKLIYOR', '2026-12-04 16:20',
 2, 1, 2750.00, N'Ekran paneli değişimi.', 'BEKLIYOR', NULL, NULL),
-- 6: ONARIMDA (teknisyen 1, teklif kabul edildi)
(6, N'Bilgisayar aşırı ısınıyor.', 'ONARIMDA', '2026-12-02 09:00',
 1, 2, 900.00, N'Fan temizliği ve termal macun.', 'KABUL', '2026-12-03 15:00', NULL),
-- 7: ONARILDI (teknisyen 2, teslim bekliyor)
(7, N'Batarya çabuk bitiyor.', 'ONARILDI', '2026-12-01 13:45',
 2, 1, 1200.00, N'Batarya değişimi.', 'KABUL', '2026-12-02 10:30', NULL),
-- 8: TESLIM_EDILDI (teknisyen 3)
(8, N'Hoparlörden ses gelmiyor.', 'TESLIM_EDILDI', '2026-11-27 10:00',
 3, 2, 650.00, N'Hoparlör değişimi.', 'KABUL', '2026-11-28 12:00', '2026-12-01 17:00'),
-- 9: KAPANDI (teknisyen 1, müşteri teklifi reddetti)
(9, N'Sol kulaklık çalışmıyor.', 'KAPANDI', '2026-11-29 15:10',
 1, 1, 1800.00, N'Sürücü ünitesi değişimi.', 'RED', '2026-11-30 11:00', NULL),
-- 10: TESLIM_EDILDI (teknisyen 1; aynı laptop daha önce de servise gelmiş)
(1, N'Klavye ışığı yanmıyor.', 'TESLIM_EDILDI', '2026-11-20 09:30',
 1, 2, 400.00, N'Klavye ışık kablosu değişimi.', 'KABUL', '2026-11-21 10:00', '2026-11-24 16:00');
GO
