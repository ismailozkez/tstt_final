-- =============================================================
-- Teknik Servis ve Tamir Takip Sistemi - kisit_testleri.sql
-- NFR-01 kanıtı: kurallara aykırı her deneme reddedilmelidir.
-- seed.sql'den sonra çalıştırılır. Sonunda bütün değişiklikler
-- geri alınır, veritabanı seed.sql sonrasındaki haliyle kalır.
-- Her satır "REDDEDILDI" yazmalı; "KABUL EDILDI" bir hatadır.
-- =============================================================
SET NOCOUNT ON;
BEGIN TRANSACTION;

BEGIN TRY  -- T01 (FR-06): teklif BEKLIYOR iken onarıma geçiş
    UPDATE servis_talebi SET durum = 'ONARIMDA' WHERE id = 4;
    PRINT 'T01 KABUL EDILDI (HATA)';
END TRY BEGIN CATCH PRINT 'T01 REDDEDILDI: teklif kabul edilmeden onarim'; END CATCH;

BEGIN TRY  -- T02 (FR-06): teklif yokken doğrudan teslim
    UPDATE servis_talebi SET durum = 'TESLIM_EDILDI', teslim_tarihi = SYSDATETIME() WHERE id = 3;
    PRINT 'T02 KABUL EDILDI (HATA)';
END TRY BEGIN CATCH PRINT 'T02 REDDEDILDI: teklif olmadan teslim'; END CATCH;

BEGIN TRY  -- T03 (FR-03): teknisyen atanmadan ATANDI
    UPDATE servis_talebi SET durum = 'ATANDI' WHERE id = 1;
    PRINT 'T03 KABUL EDILDI (HATA)';
END TRY BEGIN CATCH PRINT 'T03 REDDEDILDI: teknisyensiz atama'; END CATCH;

BEGIN TRY  -- T04 (FR-03): teknisyen var, atayan görevli yok
    UPDATE servis_talebi SET durum = 'ATANDI', teknisyen_id = 2 WHERE id = 1;
    PRINT 'T04 KABUL EDILDI (HATA)';
END TRY BEGIN CATCH PRINT 'T04 REDDEDILDI: atayan gorevli eksik'; END CATCH;

BEGIN TRY  -- T05 (FR-05): 0 tutarlı teklif
    UPDATE servis_talebi SET durum = 'TEKLIF_BEKLIYOR', teklif_tutari = 0,
           teklif_aciklamasi = N'Deneme', teklif_durumu = 'BEKLIYOR' WHERE id = 3;
    PRINT 'T05 KABUL EDILDI (HATA)';
END TRY BEGIN CATCH PRINT 'T05 REDDEDILDI: tutar 0'; END CATCH;

BEGIN TRY  -- T06: TEKLIF_BEKLIYOR ama teklif bilgisi yok (NULL tuzağı)
    UPDATE servis_talebi SET durum = 'TEKLIF_BEKLIYOR' WHERE id = 3;
    PRINT 'T06 KABUL EDILDI (HATA)';
END TRY BEGIN CATCH PRINT 'T06 REDDEDILDI: teklifsiz TEKLIF_BEKLIYOR'; END CATCH;

BEGIN TRY  -- T07: teklif tutarı var, açıklama yok
    UPDATE servis_talebi SET durum = 'TEKLIF_BEKLIYOR', teklif_tutari = 500,
           teklif_durumu = 'BEKLIYOR' WHERE id = 3;
    PRINT 'T07 KABUL EDILDI (HATA)';
END TRY BEGIN CATCH PRINT 'T07 REDDEDILDI: teklif aciklamasi eksik'; END CATCH;

BEGIN TRY  -- T08 (FR-08): teslim tarihi olmadan TESLIM_EDILDI
    UPDATE servis_talebi SET durum = 'TESLIM_EDILDI' WHERE id = 7;
    PRINT 'T08 KABUL EDILDI (HATA)';
END TRY BEGIN CATCH PRINT 'T08 REDDEDILDI: teslim tarihi eksik'; END CATCH;

BEGIN TRY  -- T09: teslim tarihi karar tarihinden önce
    UPDATE servis_talebi SET durum = 'TESLIM_EDILDI', teslim_tarihi = '2026-12-01 09:00' WHERE id = 7;
    PRINT 'T09 KABUL EDILDI (HATA)';
END TRY BEGIN CATCH PRINT 'T09 REDDEDILDI: teslim karardan once'; END CATCH;

BEGIN TRY  -- T10 (Varsayım 7): teklif KABUL iken KAPANDI
    UPDATE servis_talebi SET durum = 'KAPANDI' WHERE id = 6;
    PRINT 'T10 KABUL EDILDI (HATA)';
END TRY BEGIN CATCH PRINT 'T10 REDDEDILDI: kabul edilen teklifle kapatma'; END CATCH;

BEGIN TRY  -- T11: listede olmayan durum
    UPDATE servis_talebi SET durum = 'BEKLEMEDE' WHERE id = 1;
    PRINT 'T11 KABUL EDILDI (HATA)';
END TRY BEGIN CATCH PRINT 'T11 REDDEDILDI: gecersiz durum'; END CATCH;

BEGIN TRY  -- T12 (FR-01): aynı seri numarasıyla ikinci cihaz
    INSERT INTO cihaz (musteri_id, tur, marka, model, seri_no)
    VALUES (2, 'LAPTOP', N'HP', N'Pavilion 15', 'HP-PV15-0001');
    PRINT 'T12 KABUL EDILDI (HATA)';
END TRY BEGIN CATCH PRINT 'T12 REDDEDILDI: ayni seri numarasi'; END CATCH;

BEGIN TRY  -- T13 (Varsayım 4): aynı telefonla ikinci müşteri
    INSERT INTO musteri (ad, soyad, telefon) VALUES (N'Veli', N'Yılmaz', '05321112233');
    PRINT 'T13 KABUL EDILDI (HATA)';
END TRY BEGIN CATCH PRINT 'T13 REDDEDILDI: ayni telefon'; END CATCH;

BEGIN TRY  -- T14: olmayan teknisyene atama (yabancı anahtar)
    UPDATE servis_talebi SET durum = 'ATANDI', teknisyen_id = 99, atayan_gorevli_id = 1 WHERE id = 1;
    PRINT 'T14 KABUL EDILDI (HATA)';
END TRY BEGIN CATCH PRINT 'T14 REDDEDILDI: olmayan teknisyen'; END CATCH;

-- Kontrol: geçerli bir akış kabul edilmeli (talep 4: teklif kabul -> onarım)
BEGIN TRY
    UPDATE servis_talebi SET durum = 'ONARIMDA', teklif_durumu = 'KABUL',
           karar_tarihi = SYSDATETIME() WHERE id = 4;
    PRINT 'K01 KABUL EDILDI: gecerli akis calisiyor';
END TRY BEGIN CATCH PRINT 'K01 REDDEDILDI (HATA): ' + ERROR_MESSAGE(); END CATCH;

IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
