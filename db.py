"""Veritabanı bağlantısı.

Uygulama, vize projesindeki SQL Server veritabanına (schema.sql) bağlanır.
Şemaya dokunulmaz: tablolar ve CHECK kısıtları vizedeki haliyle kullanılır.
Windows oturumuyla bağlanıldığı için şifre gerekmez (gizli anahtar yok).
"""
import os

import pyodbc

SUNUCU = os.environ.get("TSTT_SUNUCU", "localhost")
VERITABANI = os.environ.get("TSTT_VERITABANI", "teknik_servis")

BAGLANTI_METNI = (
    "DRIVER={ODBC Driver 18 for SQL Server};"
    f"SERVER={SUNUCU};"
    f"DATABASE={VERITABANI};"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)


def baglan():
    """Yeni bir veritabanı bağlantısı döndürür."""
    return pyodbc.connect(BAGLANTI_METNI)
