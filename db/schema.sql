-- =============================================================
-- Teknik Servis ve Tamir Takip Sistemi - schema.sql
-- Veritabanı: Microsoft SQL Server 2025
-- Boş bir veritabanında çalıştırılır. Çalıştırma sırası:
--   1) schema.sql  2) seed.sql  3) queries.sql
-- =============================================================

-- Dosya tekrar çalıştırılırsa eski tablolar silinir (önce bağımlı tablo).
DROP TABLE IF EXISTS servis_talebi;
DROP TABLE IF EXISTS cihaz;
DROP TABLE IF EXISTS teknisyen;
DROP TABLE IF EXISTS servis_gorevlisi;
DROP TABLE IF EXISTS musteri;
GO

CREATE TABLE musteri (
    id       INT IDENTITY(1,1) CONSTRAINT pk_musteri PRIMARY KEY,
    ad       NVARCHAR(50)  NOT NULL,
    soyad    NVARCHAR(50)  NOT NULL,
    telefon  VARCHAR(20)   NOT NULL CONSTRAINT uq_musteri_telefon UNIQUE,  -- Varsayım 4
    eposta   NVARCHAR(100) NULL
);

CREATE TABLE servis_gorevlisi (
    id     INT IDENTITY(1,1) CONSTRAINT pk_servis_gorevlisi PRIMARY KEY,
    ad     NVARCHAR(50) NOT NULL,
    soyad  NVARCHAR(50) NOT NULL
);

CREATE TABLE teknisyen (
    id     INT IDENTITY(1,1) CONSTRAINT pk_teknisyen PRIMARY KEY,
    ad     NVARCHAR(50) NOT NULL,
    soyad  NVARCHAR(50) NOT NULL
);

-- FR-01
CREATE TABLE cihaz (
    id          INT IDENTITY(1,1) CONSTRAINT pk_cihaz PRIMARY KEY,
    musteri_id  INT NOT NULL
                CONSTRAINT fk_cihaz_musteri REFERENCES musteri(id),
    tur         VARCHAR(10) NOT NULL
                CONSTRAINT chk_cihaz_tur CHECK (tur IN ('LAPTOP', 'TELEFON', 'TABLET', 'DIGER')),
    marka       NVARCHAR(50) NOT NULL,
    model       NVARCHAR(50) NOT NULL,
    seri_no     VARCHAR(50)  NOT NULL CONSTRAINT uq_cihaz_seri_no UNIQUE   -- Varsayım 4
);

-- FR-02 ... FR-10
-- Teklif bilgileri talebin sütunlarıdır (talep başına tek teklif, Varsayım 6).
CREATE TABLE servis_talebi (
    id                 INT IDENTITY(1,1) CONSTRAINT pk_servis_talebi PRIMARY KEY,
    cihaz_id           INT NOT NULL
                       CONSTRAINT fk_talep_cihaz REFERENCES cihaz(id),
    ariza_aciklamasi   NVARCHAR(500) NOT NULL,
    durum              VARCHAR(20) NOT NULL
                       CONSTRAINT df_talep_durum DEFAULT 'ACIK'
                       CONSTRAINT chk_talep_durum CHECK (durum IN (
                           'ACIK', 'ATANDI', 'INCELEMEDE', 'TEKLIF_BEKLIYOR',
                           'ONARIMDA', 'ONARILDI', 'TESLIM_EDILDI', 'KAPANDI')),
    acilis_tarihi      DATETIME2(0) NOT NULL
                       CONSTRAINT df_talep_acilis DEFAULT SYSDATETIME(),
    teknisyen_id       INT NULL
                       CONSTRAINT fk_talep_teknisyen REFERENCES teknisyen(id),
    atayan_gorevli_id  INT NULL
                       CONSTRAINT fk_talep_gorevli REFERENCES servis_gorevlisi(id),
    teklif_tutari      DECIMAL(10, 2) NULL,
    teklif_aciklamasi  NVARCHAR(500)  NULL,
    teklif_durumu      VARCHAR(10)    NULL
                       CONSTRAINT chk_talep_teklif_durumu CHECK (teklif_durumu IN ('BEKLIYOR', 'KABUL', 'RED')),
    karar_tarihi       DATETIME2(0) NULL,
    teslim_tarihi      DATETIME2(0) NULL,

    -- FR-05: teklif tutarı 0'dan büyük
    CONSTRAINT chk_talep_teklif_tutari CHECK (teklif_tutari > 0),

    -- Teklifin tutarı, açıklaması ve durumu birlikte dolu ya da birlikte boş
    CONSTRAINT chk_talep_teklif_birlikte CHECK (
           (teklif_tutari IS NULL     AND teklif_aciklamasi IS NULL     AND teklif_durumu IS NULL)
        OR (teklif_tutari IS NOT NULL AND teklif_aciklamasi IS NOT NULL AND teklif_durumu IS NOT NULL)
    ),

    -- FR-03: teknisyen ve atayan görevli birlikte dolu ya da birlikte boş
    CONSTRAINT chk_talep_atama_birlikte CHECK (
           (teknisyen_id IS NULL     AND atayan_gorevli_id IS NULL)
        OR (teknisyen_id IS NOT NULL AND atayan_gorevli_id IS NOT NULL)
    ),

    -- NFR-01: her durumda hangi bilgilerin dolu ya da boş olacağı
    -- (Gereksinim belgesindeki "Talep durumları" tablosu)
    -- FR-06: teklif KABUL olmadan ONARIMDA / ONARILDI / TESLIM_EDILDI olunamaz.
    -- Not: CHECK, sonucu bilinmeyen (NULL) koşulu geçerli sayar. Bu yüzden
    -- teklif_durumu karşılaştırmalarından önce IS NOT NULL kontrolü yapılır.
    CONSTRAINT chk_talep_durum_uyumu CHECK (
           (durum = 'ACIK'
            AND teknisyen_id IS NULL AND teklif_durumu IS NULL
            AND karar_tarihi IS NULL AND teslim_tarihi IS NULL)
        OR (durum IN ('ATANDI', 'INCELEMEDE')
            AND teknisyen_id IS NOT NULL AND teklif_durumu IS NULL
            AND karar_tarihi IS NULL AND teslim_tarihi IS NULL)
        OR (durum = 'TEKLIF_BEKLIYOR'
            AND teknisyen_id IS NOT NULL
            AND teklif_durumu IS NOT NULL AND teklif_durumu = 'BEKLIYOR'
            AND karar_tarihi IS NULL AND teslim_tarihi IS NULL)
        OR (durum IN ('ONARIMDA', 'ONARILDI')
            AND teknisyen_id IS NOT NULL
            AND teklif_durumu IS NOT NULL AND teklif_durumu = 'KABUL'
            AND karar_tarihi IS NOT NULL AND teslim_tarihi IS NULL)
        OR (durum = 'TESLIM_EDILDI'
            AND teknisyen_id IS NOT NULL
            AND teklif_durumu IS NOT NULL AND teklif_durumu = 'KABUL'
            AND karar_tarihi IS NOT NULL AND teslim_tarihi IS NOT NULL)
        OR (durum = 'KAPANDI'
            AND teknisyen_id IS NOT NULL
            AND teklif_durumu IS NOT NULL AND teklif_durumu = 'RED'
            AND karar_tarihi IS NOT NULL AND teslim_tarihi IS NULL)
    ),

    -- Tarih sırası: açılış <= karar <= teslim
    CONSTRAINT chk_talep_tarih_sirasi CHECK (
            (karar_tarihi  IS NULL OR karar_tarihi  >= acilis_tarihi)
        AND (teslim_tarihi IS NULL OR teslim_tarihi >= karar_tarihi)
    )
);
GO
