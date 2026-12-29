-- =============================================================
-- Teknik Servis ve Tamir Takip Sistemi - queries.sql
-- seed.sql'den sonra çalıştırılır.
-- Açık talep: durumu TESLIM_EDILDI ve KAPANDI dışında olan talep.
-- =============================================================

-- Sorgu 1 (FR-09): Seçilen teknisyene atanmış açık servis talepleri
DECLARE @teknisyen_id INT = 1;   -- Seçilen teknisyen: Can Öztürk

SELECT
    t.id                               AS talep_no,
    t.durum,
    m.ad + N' ' + m.soyad              AS musteri,
    c.marka + N' ' + c.model           AS cihaz,
    t.ariza_aciklamasi,
    t.acilis_tarihi
FROM servis_talebi AS t
JOIN cihaz   AS c ON c.id = t.cihaz_id
JOIN musteri AS m ON m.id = c.musteri_id
WHERE t.teknisyen_id = @teknisyen_id
  AND t.durum NOT IN ('TESLIM_EDILDI', 'KAPANDI')
ORDER BY t.acilis_tarihi;

-- Sorgu 2 (FR-10): Müşteri kararı bekleyen fiyat teklifleri
SELECT
    t.id                               AS talep_no,
    m.ad + N' ' + m.soyad              AS musteri,
    m.telefon,
    c.marka + N' ' + c.model           AS cihaz,
    tk.ad + N' ' + tk.soyad            AS teknisyen,
    t.teklif_tutari,
    t.teklif_aciklamasi
FROM servis_talebi AS t
JOIN cihaz     AS c  ON c.id  = t.cihaz_id
JOIN musteri   AS m  ON m.id  = c.musteri_id
JOIN teknisyen AS tk ON tk.id = t.teknisyen_id
WHERE t.teklif_durumu = 'BEKLIYOR'
ORDER BY t.acilis_tarihi;
