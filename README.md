# Sistem Manajemen Zakat Berbasis Ontologi

Aplikasi web berbasis Flask untuk membantu menentukan kewajiban zakat muzakki dan kelayakan mustahik menggunakan ontologi OWL, aturan SWRL, serta reasoning Pellet.

---

## Deskripsi Proyek

Proyek ini menerapkan konsep **Basis Pengetahuan dan Penalaran** pada domain manajemen zakat. Pengguna dapat memasukkan data diri, kondisi harta, dan kondisi khusus, kemudian sistem mengolahnya menjadi rekomendasi berbasis aturan.

Sistem mendukung:

* Pemeriksaan apakah seseorang wajib membayar zakat maal.
* Perhitungan zakat fitrah berdasarkan jumlah jiwa/tanggungan.
* Pemeriksaan golongan penerima zakat atau mustahik.
* Penjelasan hasil reasoning melalui catatan penalaran dan landasan Al-Qur'an, hadist, fikih, serta peraturan.
* Penyimpanan hasil inferensi ke format Turtle/N-Triples dan pengiriman opsional ke Apache Jena Fuseki.

## Fitur Utama

### Cek Muzakki

Form muzakki menerima data berikut:

| Data | Keterangan |
| :--- | :--- |
| Nama | Nama lengkap pengguna. |
| Status Muslim | Menentukan apakah aturan kewajiban zakat diterapkan. |
| Status pernikahan | Status pernikahan pengguna. |
| Jumlah tanggungan | Digunakan dalam perhitungan zakat fitrah. |
| Penghasilan dan pendapatan tahunan | Data pendukung profil muzakki. |
| Tabungan/harta | Nilai harta yang digunakan dalam pemeriksaan nisab. |
| Status haul dan lama haul | Menentukan apakah harta telah dimiliki selama satu tahun. |
| Menjelang Idul Fitri | Mengaktifkan perhitungan zakat fitrah. |

Hasilnya menampilkan status wajib zakat, nominal zakat maal, nominal zakat fitrah, kelas hasil inferensi, catatan reasoning, dan landasan yang relevan.

### Cek Mustahik

Sistem juga menyediakan pemeriksaan kelayakan penerima zakat berdasarkan data calon mustahik dan mengklasifikasikannya ke dalam asnaf yang sesuai, seperti fakir, miskin, amil, mualaf, riqab, gharimin, fisabilillah, atau ibnu sabil.

## Teknologi

* **Python 3**
* **Flask** untuk web server dan routing
* **Owlready2** untuk memuat ontologi OWL dan menjalankan reasoning
* **Pellet Reasoner** untuk inferensi kelas dan nilai properti
* **SWRL** untuk aturan perhitungan zakat
* **Apache Jena Fuseki** sebagai penyimpanan/query RDF opsional
* **SPARQLWrapper** dan **Requests** untuk komunikasi dengan Fuseki
* **Bootstrap 5** dan Bootstrap Icons melalui CDN pada antarmuka web

## Struktur File Penting

```text
.
├── web_app.py                 # Entry point aplikasi Flask
├── main.py                    # Script eksplorasi dan reasoning ontologi
├── SROIQ(D).owl               # Ontologi utama yang dimuat aplikasi
├── ontologi_zakat.ttl         # Ontologi zakat dalam format Turtle
├── data_zakat_manajemen.csv   # Contoh data manajemen zakat
├── after_reasoning.ttl        # Hasil export setelah reasoning
├── export_after_reasoning.ttl # Artefak export RDF lainnya
├── requirements.txt           # Dependensi Python
├── templates/
│   ├── form.html               # Form muzakki dan mustahik
│   ├── result.html             # Hasil pemeriksaan muzakki
│   └── result_mustahik.html    # Hasil pemeriksaan mustahik
└── kbr/                        # Salinan/varian berkas proyek
```

## Alur Penalaran

1. Pengguna mengirim data melalui form pada halaman utama.
2. Sistem memvalidasi data nama, angka, status Muslim, dan status haul.
3. Jika pengguna bukan Muslim atau belum memenuhi haul, sistem mengembalikan hasil dari aturan bisnis langsung.
4. Jika syarat awal terpenuhi, sistem membuat individu `Muzaki` dan `Tabungan` pada ontologi.
5. Pellet menjalankan reasoning untuk menentukan kelas seperti `MuzakiWajibZakat`.
6. Aturan SWRL digunakan untuk memperoleh nilai zakat maal dan zakat fitrah.
7. Sistem menampilkan hasil, catatan penalaran, dan landasan pengetahuan.
8. Hasil ontologi diekspor ke `after_reasoning.ttl` dan dapat dikirim ke Fuseki jika server tersedia.

## Instalasi

Pastikan Python 3 dan Java telah tersedia. Pellet membutuhkan Java Runtime Environment.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Dependensi yang digunakan aplikasi juga mencakup `requests` dan `SPARQLWrapper`. Jika keduanya belum terpasang pada environment, jalankan:

```powershell
pip install requests SPARQLWrapper
```

## Menjalankan Aplikasi

Jalankan dari folder root proyek:

```powershell
python web_app.py
```

Kemudian buka alamat Flask yang muncul di terminal, biasanya:

```text
http://127.0.0.1:5000
```

## Konfigurasi Fuseki (Opsional)

Aplikasi tetap dapat digunakan untuk reasoning lokal tanpa Fuseki. Untuk mengaktifkan export dan verifikasi melalui Fuseki, jalankan dataset Fuseki dengan konfigurasi berikut:

| Konfigurasi | Nilai default |
| :--- | :--- |
| Dataset | `SROIQ(D)` |
| Data endpoint | `http://localhost:3030/SROIQ(D)/data` |
| Query endpoint | `http://localhost:3030/SROIQ(D)/query` |

Endpoint tersebut didefinisikan di bagian konfigurasi `web_app.py` dan dapat disesuaikan dengan server lokal.

## Catatan Implementasi

* File `SROIQ(D).owl` adalah ontologi yang dimuat oleh `web_app.py`.
* File Turtle dan CSV berfungsi sebagai artefak pengetahuan/data pendukung dan contoh.
* `after_reasoning.ttl` dapat berubah setiap kali proses reasoning berhasil melakukan export.
* `main.py` merupakan script eksplorasi ontologi terpisah dari server Flask. Nama file ontologi di dalamnya perlu disesuaikan apabila ingin dijalankan langsung.
* Nilai nisab, kadar zakat, dan zakat fitrah mengikuti aturan yang tertanam pada ontologi atau fallback di kode aplikasi. Untuk penggunaan nyata, nilai tersebut perlu diverifikasi dan diperbarui sesuai kebijakan lembaga zakat yang digunakan.

Proyek ini mendemonstrasikan:

* Representasi pengetahuan menggunakan OWL/RDF.
* Pemodelan kelas, individu, object property, dan data property.
* Inferensi berbasis deskripsi logika dengan Pellet.
* Pemanfaatan SWRL untuk aturan bisnis zakat.
* Integrasi reasoning dengan aplikasi web dan penyimpanan RDF melalui SPARQL.
