"""Teknik Servis ve Tamir Takip Sistemi (TSTT) - Flask uygulaması.

Vize kararları korunur:
- Veritabanı şeması (schema.sql) değiştirilmez; kurallar CHECK kısıtlarındadır (NFR-01).
- Kimlik doğrulama kapsam dışıdır: kullanıcı, rolünü ve kim olduğunu listeden seçer.
- Vizede "Bilinen sınırlamalar" olarak bırakılan iki kural (durum sırası ve teklif
  kararının kesinliği) uygulama katmanında, koşullu UPDATE ile denetlenir.
"""
import os
from decimal import Decimal, InvalidOperation

import pyodbc
from functools import wraps

from flask import Flask, abort, flash, redirect, render_template, request, session, url_for

from db import baglan

app = Flask(__name__)
# Oturum anahtarı her çalıştırmada rastgele üretilir; koda gizli anahtar yazılmaz.
app.secret_key = os.environ.get("TSTT_GIZLI_ANAHTAR") or os.urandom(24)

ROLLER = {
    "musteri": ("Müşteri", "musteri"),
    "gorevli": ("Servis görevlisi", "servis_gorevlisi"),
    "teknisyen": ("Teknisyen", "teknisyen"),
}

# Veritabanı kısıt adı -> kullanıcıya gösterilecek mesaj
KISIT_MESAJLARI = {
    "uq_cihaz_seri_no": "Bu seri numarasıyla kayıtlı bir cihaz zaten var.",
    "uq_musteri_telefon": "Bu telefon numarasıyla kayıtlı bir müşteri zaten var.",
    "fk_talep_teknisyen": "Seçilen teknisyen bulunamadı.",
    "chk_cihaz_tur": "Cihaz türü LAPTOP, TELEFON, TABLET veya DIGER olmalıdır.",
    "chk_talep_teklif_tutari": "Teklif tutarı 0'dan büyük olmalıdır.",
    "chk_talep_teklif_birlikte": "Teklifin tutarı, açıklaması ve durumu birlikte girilmelidir.",
    "chk_talep_atama_birlikte": "Teknisyen ve atamayı yapan görevli birlikte kaydedilmelidir.",
    "chk_talep_durum_uyumu": "Talebin durumu ile girilen bilgiler uyuşmuyor.",
    "chk_talep_tarih_sirasi": "Tarihler açılış ≤ karar ≤ teslim sırasında olmalıdır.",
}


def sorgu(sql, parametreler=(), tek=False):
    """SELECT çalıştırır; satırları sözlük listesi (ya da tek satır) olarak döndürür."""
    with baglan() as baglanti:
        imlec = baglanti.cursor()
        imlec.execute(sql, parametreler)
        sutunlar = [s[0] for s in imlec.description]
        satirlar = [dict(zip(sutunlar, satir)) for satir in imlec.fetchall()]
    if tek:
        return satirlar[0] if satirlar else None
    return satirlar


def degistir(sql, parametreler=()):
    """INSERT/UPDATE çalıştırır ve etkilenen satır sayısını döndürür.

    Veritabanı bir kısıtı ihlal eden kaydı reddederse (pyodbc.IntegrityError),
    kısıtın adı bulunup kullanıcıya anlaşılır bir mesaj gösterilir ve None döner.
    0 ise kural ihlali yoktur ama koşula uyan satır bulunamamıştır.
    """
    try:
        with baglan() as baglanti:
            imlec = baglanti.cursor()
            imlec.execute(sql, parametreler)
            etkilenen = imlec.rowcount
            baglanti.commit()
            return etkilenen
    except pyodbc.IntegrityError as hata:
        metin = str(hata)
        mesaj = next((m for k, m in KISIT_MESAJLARI.items() if k in metin),
                     "Kayıt veritabanı kuralları tarafından reddedildi.")
        flash(mesaj, "hata")
        return None
    except pyodbc.ProgrammingError as hata:
        # SQL Server 2628/8152: "String or binary data would be truncated" (alan uzunluğu aşıldı).
        if "2628" in str(hata) or "8152" in str(hata):
            flash("Girilen değer izin verilen uzunluğu aşıyor.", "hata")
            return None
        raise


def aktif_kullanici():
    """Oturumdaki rolü ve kullanıcıyı döndürür; seçilmemişse None."""
    rol, kid = session.get("rol"), session.get("kullanici_id")
    if rol not in ROLLER or kid is None:
        return None
    tablo = ROLLER[rol][1]
    kisi = sorgu(f"SELECT id, ad, soyad FROM {tablo} WHERE id = ?", (kid,), tek=True)
    if kisi is None:
        return None
    return {"rol": rol, "rol_adi": ROLLER[rol][0], **kisi}


def rol_gerekli(rol):
    """Sayfayı yalnızca seçilen role açar; başka rol 403 alır."""
    def dekorator(fonksiyon):
        @wraps(fonksiyon)
        def sarmal(*args, **kwargs):
            k = aktif_kullanici()
            if k is None:
                return redirect(url_for("giris"))
            if k["rol"] != rol:
                abort(403)
            return fonksiyon(k, *args, **kwargs)
        return sarmal
    return dekorator


@app.context_processor
def sablon_degiskenleri():
    return {"kullanici": aktif_kullanici()}


@app.route("/")
def giris():
    """Rol ve kullanıcı seçimi (kimlik doğrulama kapsam dışı)."""
    listeler = {
        rol: sorgu(f"SELECT id, ad, soyad FROM {tablo} ORDER BY ad, soyad")
        for rol, (_, tablo) in ROLLER.items()
    }
    return render_template("giris.html", listeler=listeler, roller=ROLLER)


@app.route("/sec/<rol>/<int:kid>")
def kullanici_sec(rol, kid):
    if rol not in ROLLER:
        flash("Geçersiz rol.", "hata")
        return redirect(url_for("giris"))
    session["rol"], session["kullanici_id"] = rol, kid
    if aktif_kullanici() is None:
        session.clear()
        flash("Kullanıcı bulunamadı.", "hata")
        return redirect(url_for("giris"))
    return redirect(url_for("ana_sayfa"))


@app.route("/cikis")
def cikis():
    session.clear()
    return redirect(url_for("giris"))


@app.route("/ana")
def ana_sayfa():
    k = aktif_kullanici()
    if k is None:
        return redirect(url_for("giris"))
    if k["rol"] == "musteri":
        return redirect(url_for("musteri_talepler"))
    if k["rol"] == "teknisyen":
        return redirect(url_for("teknisyen_talepler"))
    if k["rol"] == "gorevli":
        return redirect(url_for("gorevli_talepler"))
    return render_template("ana.html")

# ---------------------------------------------------------------------------
# Müşteri ekranları: FR-01, FR-02, FR-06
# ---------------------------------------------------------------------------

CIHAZ_TURLERI = ["LAPTOP", "TELEFON", "TABLET", "DIGER"]


@app.route("/musteri/cihazlar", methods=["GET", "POST"])
@rol_gerekli("musteri")
def musteri_cihazlar(k):
    """FR-01: Müşteri cihaz kaydeder; aynı seri numarası reddedilir (uq_cihaz_seri_no)."""
    if request.method == "POST":
        tur = request.form.get("tur", "")
        marka = request.form.get("marka", "").strip()
        model = request.form.get("model", "").strip()
        seri_no = request.form.get("seri_no", "").strip()
        if not (marka and model and seri_no):
            flash("Marka, model ve seri numarası boş bırakılamaz.", "hata")
        elif max(len(marka), len(model), len(seri_no)) > 50:  # schema.sql: NVARCHAR(50)/VARCHAR(50)
            flash("Marka, model ve seri numarası en fazla 50 karakter olabilir.", "hata")
        elif degistir(
            "INSERT INTO cihaz (musteri_id, tur, marka, model, seri_no) VALUES (?, ?, ?, ?, ?)",
            (k["id"], tur, marka, model, seri_no),
        ):
            flash("Cihaz kaydedildi.", "basari")
            return redirect(url_for("musteri_cihazlar"))
        # Hata durumunda girilen değerler korunur (Bug düzeltmesi).
        session["cihaz_taslak"] = {"tur": tur, "marka": marka, "model": model, "seri_no": seri_no}
        return redirect(url_for("musteri_cihazlar"))
    taslak = session.pop("cihaz_taslak", {})
    cihazlar = sorgu(
        "SELECT id, tur, marka, model, seri_no FROM cihaz WHERE musteri_id = ? ORDER BY id",
        (k["id"],),
    )
    return render_template("musteri_cihazlar.html", cihazlar=cihazlar, turler=CIHAZ_TURLERI,
                           taslak=taslak)


@app.route("/musteri/talepler", methods=["GET", "POST"])
@rol_gerekli("musteri")
def musteri_talepler(k):
    """FR-02: Müşteri kayıtlı cihazı için talep açar (ACIK, açılış tarihi otomatik).
    FR-06: Müşteri teklifi görüntüler; karar verme ayrı bir POST ile yapılır."""
    if request.method == "POST":
        cihaz_id = request.form.get("cihaz_id", type=int)
        ariza = request.form.get("ariza_aciklamasi", "").strip()
        if not ariza:
            flash("Arıza açıklaması boş bırakılamaz.", "hata")
        elif len(ariza) > 500:  # schema.sql: NVARCHAR(500)
            flash("Arıza açıklaması en fazla 500 karakter olabilir.", "hata")
        else:
            # Cihaz bu müşteriye ait değilse INSERT hiçbir satır eklemez.
            etkilenen = degistir(
                "INSERT INTO servis_talebi (cihaz_id, ariza_aciklamasi) "
                "SELECT id, ? FROM cihaz WHERE id = ? AND musteri_id = ?",
                (ariza, cihaz_id, k["id"]),
            )
            if etkilenen:
                flash("Servis talebi açıldı (durum: ACIK).", "basari")
            elif etkilenen == 0:
                flash("Talep açılamadı: kayıtlı cihazlarınızdan birini seçin.", "hata")
        return redirect(url_for("musteri_talepler"))
    # «include»: talep açarken müşterinin kayıtlı cihazları listelenir.
    cihazlar = sorgu(
        "SELECT id, tur, marka, model, seri_no FROM cihaz WHERE musteri_id = ? ORDER BY id",
        (k["id"],),
    )
    talepler = sorgu(
        "SELECT t.id, c.marka, c.model, c.seri_no, t.ariza_aciklamasi, t.durum, "
        "       t.acilis_tarihi, t.teklif_tutari, t.teklif_aciklamasi, t.teklif_durumu, "
        "       t.karar_tarihi, t.teslim_tarihi "
        "FROM servis_talebi t JOIN cihaz c ON c.id = t.cihaz_id "
        "WHERE c.musteri_id = ? ORDER BY t.id DESC",
        (k["id"],),
    )
    return render_template("musteri_talepler.html", cihazlar=cihazlar, talepler=talepler)


@app.route("/musteri/talep/<int:talep_id>/karar", methods=["POST"])
@rol_gerekli("musteri")
def musteri_teklif_karari(k, talep_id):
    """FR-06: Kabul -> ONARIMDA, ret -> KAPANDI; karar tarihi kaydedilir.

    Koşullu UPDATE (WHERE durum = 'TEKLIF_BEKLIYOR' AND teklif_durumu = 'BEKLIYOR'),
    vizedeki iki bilinen sınırlamayı uygulama katmanında kapatır: karar yalnızca
    bekleyen teklife verilebilir ve verilen karar sonradan değiştirilemez (Varsayım 6).
    """
    karar = request.form.get("karar")
    if karar not in ("KABUL", "RED"):
        flash("Geçersiz karar.", "hata")
        return redirect(url_for("musteri_talepler"))
    yeni_durum = "ONARIMDA" if karar == "KABUL" else "KAPANDI"
    etkilenen = degistir(
        "UPDATE servis_talebi "
        "SET teklif_durumu = ?, durum = ?, karar_tarihi = SYSDATETIME() "
        "WHERE id = ? AND durum = 'TEKLIF_BEKLIYOR' AND teklif_durumu = 'BEKLIYOR' "
        "  AND cihaz_id IN (SELECT id FROM cihaz WHERE musteri_id = ?)",
        (karar, yeni_durum, talep_id, k["id"]),
    )
    if etkilenen:
        flash(f"Teklif {'kabul edildi; talep ONARIMDA' if karar == 'KABUL' else 'reddedildi; talep KAPANDI'}.", "basari")
    elif etkilenen == 0:
        flash("Bu talep için karar verilemez: teklif beklemiyor ya da karar zaten verilmiş.", "hata")
    return redirect(url_for("musteri_talepler"))

# ---------------------------------------------------------------------------
# Teknisyen ekranları: FR-04, FR-05, FR-07
# Her geçiş koşullu UPDATE'tir: talep bu teknisyene atanmış ve doğru durumda
# değilse hiçbir satır değişmez (vizedeki "durum sırası" sınırlaması kapatılır).
# ---------------------------------------------------------------------------


def _teknisyen_gecisi(k, talep_id, sql_set, beklenen_durum, parametreler, basari, taslak=None):
    etkilenen = degistir(
        f"UPDATE servis_talebi SET {sql_set} "
        "WHERE id = ? AND teknisyen_id = ? AND durum = ?",
        (*parametreler, talep_id, k["id"], beklenen_durum),
    )
    if etkilenen:
        flash(basari, "basari")
    elif etkilenen == 0:
        flash(f"İşlem yapılamadı: talep size atanmış ve {beklenen_durum} durumunda olmalı.", "hata")
    if not etkilenen and taslak:
        session["teklif_taslak"] = taslak  # Hata durumunda girilen değerler korunur (Bug düzeltmesi).
    return redirect(url_for("teknisyen_talepler"))


@app.route("/teknisyen/talepler")
@rol_gerekli("teknisyen")
def teknisyen_talepler(k):
    talepler = sorgu(
        "SELECT t.id, c.tur, c.marka, c.model, c.seri_no, t.ariza_aciklamasi, t.durum, "
        "       t.acilis_tarihi, t.teklif_tutari, t.teklif_aciklamasi, t.teklif_durumu, "
        "       m.ad + ' ' + m.soyad AS musteri "
        "FROM servis_talebi t "
        "JOIN cihaz c ON c.id = t.cihaz_id JOIN musteri m ON m.id = c.musteri_id "
        "WHERE t.teknisyen_id = ? ORDER BY t.id DESC",
        (k["id"],),
    )
    taslak = session.pop("teklif_taslak", {})
    return render_template("teknisyen_talepler.html", talepler=talepler, taslak=taslak)


@app.route("/teknisyen/talep/<int:talep_id>/incele", methods=["POST"])
@rol_gerekli("teknisyen")
def teknisyen_incele(k, talep_id):
    """FR-04: Atanan teknisyen talebi INCELEMEDE durumuna alır."""
    return _teknisyen_gecisi(k, talep_id, "durum = 'INCELEMEDE'", "ATANDI", (),
                             "Talep incelemeye alındı (INCELEMEDE).")


@app.route("/teknisyen/talep/<int:talep_id>/teklif", methods=["POST"])
@rol_gerekli("teknisyen")
def teknisyen_teklif(k, talep_id):
    """FR-05: İncelemedeki talep için tutarlı ve açıklamalı teklif -> TEKLIF_BEKLIYOR.
    Tutarın 0'dan büyük olması veritabanında (chk_talep_teklif_tutari) denetlenir."""
    aciklama = request.form.get("teklif_aciklamasi", "").strip()
    tutar_metni = request.form.get("teklif_tutari", "").strip()
    taslak = {"talep_id": talep_id, "tutar": tutar_metni, "aciklama": aciklama}
    try:
        tutar = Decimal(tutar_metni.replace(",", "."))
        if not tutar.is_finite():  # Decimal("NaN") ve Decimal("Infinity") de sayı kabul edilir.
            raise InvalidOperation
    except InvalidOperation:
        flash("Teklif tutarı sayı olmalıdır.", "hata")
        session["teklif_taslak"] = taslak
        return redirect(url_for("teknisyen_talepler"))
    if not aciklama or len(aciklama) > 500:  # schema.sql: NVARCHAR(500)
        flash("Teklif açıklaması boş bırakılamaz ve en fazla 500 karakter olabilir.", "hata")
        session["teklif_taslak"] = taslak
        return redirect(url_for("teknisyen_talepler"))
    return _teknisyen_gecisi(
        k, talep_id,
        "durum = 'TEKLIF_BEKLIYOR', teklif_tutari = ?, teklif_aciklamasi = ?, teklif_durumu = 'BEKLIYOR'",
        "INCELEMEDE", (tutar, aciklama),
        "Teklif hazırlandı; müşteri kararı bekleniyor (TEKLIF_BEKLIYOR).",
        taslak=taslak,
    )


@app.route("/teknisyen/talep/<int:talep_id>/onarildi", methods=["POST"])
@rol_gerekli("teknisyen")
def teknisyen_onarildi(k, talep_id):
    """FR-07: Onarımdaki talep ONARILDI durumuna alınır."""
    return _teknisyen_gecisi(k, talep_id, "durum = 'ONARILDI'", "ONARIMDA", (),
                             "Onarım tamamlandı (ONARILDI).")

# ---------------------------------------------------------------------------
# Servis görevlisi ekranları: FR-03, FR-08, FR-09, FR-10
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Yeni modül (Seçenek 3 - Kurallı uyarı): FR-11, FR-12
# Teknisyen iş yükü uyarısı. "Açık talep" tanımı FR-09 ile aynıdır:
# durumu TESLIM_EDILDI ve KAPANDI dışında olan talep.
# ---------------------------------------------------------------------------

YOGUNLUK_ESIGI = 3  # Açık talep sayısı bu değere eşit veya büyükse uyarı gösterilir.


def teknisyen_is_yukleri():
    """FR-12: Her çağrıda veritabanındaki güncel veriden yeniden hesaplanır (önbellek yok)."""
    satirlar = sorgu(
        "SELECT tk.id, tk.ad, tk.soyad, COUNT(t.id) AS acik_sayisi "
        "FROM teknisyen tk "
        "LEFT JOIN servis_talebi t ON t.teknisyen_id = tk.id "
        "     AND t.durum NOT IN ('TESLIM_EDILDI', 'KAPANDI') "
        "GROUP BY tk.id, tk.ad, tk.soyad "
        "ORDER BY tk.ad, tk.soyad"
    )
    for tk in satirlar:
        tk["yogun"] = tk["acik_sayisi"] >= YOGUNLUK_ESIGI  # FR-11
    return satirlar


@app.route("/gorevli/talepler")
@rol_gerekli("gorevli")
def gorevli_talepler(k):
    ortak = (
        "SELECT t.id, c.marka, c.model, c.seri_no, t.ariza_aciklamasi, t.durum, t.acilis_tarihi, "
        "       m.ad + ' ' + m.soyad AS musteri, tk.ad + ' ' + tk.soyad AS teknisyen "
        "FROM servis_talebi t "
        "JOIN cihaz c ON c.id = t.cihaz_id JOIN musteri m ON m.id = c.musteri_id "
        "LEFT JOIN teknisyen tk ON tk.id = t.teknisyen_id "
    )
    acik = sorgu(ortak + "WHERE t.durum = 'ACIK' ORDER BY t.acilis_tarihi")
    onarilan = sorgu(ortak + "WHERE t.durum = 'ONARILDI' ORDER BY t.acilis_tarihi")
    teknisyenler = teknisyen_is_yukleri()
    yogunlar = [tk for tk in teknisyenler if tk["yogun"]]
    return render_template("gorevli_talepler.html", acik=acik, onarilan=onarilan,
                           teknisyenler=teknisyenler, yogunlar=yogunlar,
                           esik=YOGUNLUK_ESIGI)


@app.route("/gorevli/talep/<int:talep_id>/ata", methods=["POST"])
@rol_gerekli("gorevli")
def gorevli_ata(k, talep_id):
    """FR-03: ACIK talep bir teknisyene atanır -> ATANDI; teknisyen ve atayan görevli kaydedilir."""
    teknisyen_id = request.form.get("teknisyen_id", type=int)
    etkilenen = degistir(
        "UPDATE servis_talebi SET durum = 'ATANDI', teknisyen_id = ?, atayan_gorevli_id = ? "
        "WHERE id = ? AND durum = 'ACIK'",
        (teknisyen_id, k["id"], talep_id),
    )
    if etkilenen:
        flash("Talep teknisyene atandı (ATANDI).", "basari")
    elif etkilenen == 0:
        flash("Atama yapılamadı: talep ACIK durumunda olmalı.", "hata")
    return redirect(url_for("gorevli_talepler"))


@app.route("/gorevli/talep/<int:talep_id>/teslim", methods=["POST"])
@rol_gerekli("gorevli")
def gorevli_teslim(k, talep_id):
    """FR-08: Onarılan cihazın teslimi kaydedilir -> TESLIM_EDILDI; teslim tarihi kaydedilir."""
    etkilenen = degistir(
        "UPDATE servis_talebi SET durum = 'TESLIM_EDILDI', teslim_tarihi = SYSDATETIME() "
        "WHERE id = ? AND durum = 'ONARILDI'",
        (talep_id,),
    )
    if etkilenen:
        flash("Teslim kaydedildi (TESLIM_EDILDI).", "basari")
    elif etkilenen == 0:
        flash("Teslim kaydedilemedi: talep ONARILDI durumunda olmalı.", "hata")
    return redirect(url_for("gorevli_talepler"))


@app.route("/gorevli/rapor/acik-talepler")
@rol_gerekli("gorevli")
def gorevli_rapor_acik(k):
    """FR-09: Seçilen teknisyene atanmış açık talepler (vize queries.sql, Sorgu 1)."""
    teknisyenler = sorgu("SELECT id, ad, soyad FROM teknisyen ORDER BY ad, soyad")
    teknisyen_id = request.args.get("teknisyen_id", type=int)
    satirlar = []
    if teknisyen_id:
        satirlar = sorgu(
            "SELECT t.id AS talep_no, t.durum, m.ad + N' ' + m.soyad AS musteri, "
            "       c.marka + N' ' + c.model AS cihaz, t.ariza_aciklamasi, t.acilis_tarihi "
            "FROM servis_talebi AS t "
            "JOIN cihaz AS c ON c.id = t.cihaz_id JOIN musteri AS m ON m.id = c.musteri_id "
            "WHERE t.teknisyen_id = ? AND t.durum NOT IN ('TESLIM_EDILDI', 'KAPANDI') "
            "ORDER BY t.acilis_tarihi",
            (teknisyen_id,),
        )
    return render_template("gorevli_rapor_acik.html", teknisyenler=teknisyenler,
                           secili=teknisyen_id, satirlar=satirlar)


@app.route("/gorevli/rapor/bekleyen-teklifler")
@rol_gerekli("gorevli")
def gorevli_rapor_teklif(k):
    """FR-10: Müşteri kararı bekleyen fiyat teklifleri (vize queries.sql, Sorgu 2)."""
    satirlar = sorgu(
        "SELECT t.id AS talep_no, m.ad + N' ' + m.soyad AS musteri, m.telefon, "
        "       c.marka + N' ' + c.model AS cihaz, tk.ad + N' ' + tk.soyad AS teknisyen, "
        "       t.teklif_tutari, t.teklif_aciklamasi "
        "FROM servis_talebi AS t "
        "JOIN cihaz AS c ON c.id = t.cihaz_id JOIN musteri AS m ON m.id = c.musteri_id "
        "JOIN teknisyen AS tk ON tk.id = t.teknisyen_id "
        "WHERE t.teklif_durumu = 'BEKLIYOR' ORDER BY t.acilis_tarihi"
    )
    return render_template("gorevli_rapor_teklif.html", satirlar=satirlar)


if __name__ == "__main__":
    app.run(debug=True)
