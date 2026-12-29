"""Bağlantı testi: her tablodaki kayıt sayısını yazdırır."""
from db import baglan, VERITABANI

TABLOLAR = ["musteri", "servis_gorevlisi", "teknisyen", "cihaz", "servis_talebi"]

with baglan() as baglanti:
    imlec = baglanti.cursor()
    print(f"Bağlantı başarılı: {VERITABANI}")
    for tablo in TABLOLAR:
        imlec.execute(f"SELECT COUNT(*) FROM {tablo}")
        print(f"  {tablo}: {imlec.fetchone()[0]} kayıt")
