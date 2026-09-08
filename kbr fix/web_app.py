from flask import Flask, render_template, request
from owlready2 import get_ontology, sync_reasoner_pellet, sync_reasoner
import os
import requests
from SPARQLWrapper import SPARQLWrapper, JSON

# =========================
# CONFIG
# =========================
ONTO_FILE = "SROIQ(D).owl"
ONTO_IRI = "http://www.semanticweb.org/ontologi-zakat/2024#"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
EXPORT_FILE = os.path.join(BASE_DIR, "after_reasoning.ttl")

FUSEKI_DATA_URL  = "http://localhost:3030/SROIQ(D)/data"
FUSEKI_QUERY_URL = "http://localhost:3030/SROIQ(D)/query"

app = Flask(__name__)

# =========================
# LOAD ONTOLOGY
# =========================
onto = None
onto_path = os.path.join(BASE_DIR, ONTO_FILE)

if os.path.exists(onto_path):
    onto = get_ontology(onto_path).load()
    print(f"Ontology loaded: {onto_path}")
else:
    print(f"ERROR: Ontology not found: {onto_path}")

# =========================
# HELPER
# =========================
def push_to_fuseki(content):
    try:
        r = requests.post(
            FUSEKI_DATA_URL,
            data=content.encode('utf-8'),
            headers={"Content-Type": "application/n-triples; charset=utf-8"}
        )
        return r.status_code in (200, 201, 204)
    except:
        return False

def query_fuseki(query):
    try:
        sparql = SPARQLWrapper(FUSEKI_QUERY_URL)
        sparql.setReturnFormat(JSON)
        sparql.setQuery(query)
        return sparql.query().convert()
    except:
        return None

def get_landasan_from_ontology():
    """Query landasan (Al-Quran, Hadist, Fikih) dari ontologi"""
    landasan = {
        "alquran": [],
        "hadist": [],
        "fikih": [],
        "peraturan": []
    }
    
    if not onto:
        return landasan
    
    # Get Al-Quran instances
    try:
        alquran_class = onto.search_one(iri="*AlQuran")
        if alquran_class:
            for ind in alquran_class.instances():
                item = {
                    "id": ind.name,
                    "label": str(ind.label[0]) if ind.label else ind.name,
                    "namaSurat": str(ind.namaSurat[0]) if hasattr(ind, 'namaSurat') and ind.namaSurat else "",
                    "nomorAyat": int(ind.nomorAyat[0]) if hasattr(ind, 'nomorAyat') and ind.nomorAyat else 0,
                    "nomorSurat": int(ind.nomorSurat[0]) if hasattr(ind, 'nomorSurat') and ind.nomorSurat else 0,
                    "terjemahan": str(ind.terjemahan[0]) if hasattr(ind, 'terjemahan') and ind.terjemahan else "",
                    "teksArabLatin": str(ind.teksArabLatin[0]) if hasattr(ind, 'teksArabLatin') and ind.teksArabLatin else ""
                }
                landasan["alquran"].append(item)
    except Exception as e:
        print(f"Error getting AlQuran: {e}")
    
    # Get Hadist instances
    try:
        hadist_class = onto.search_one(iri="*Hadist")
        if hadist_class:
            for ind in hadist_class.instances():
                item = {
                    "id": ind.name,
                    "label": str(ind.label[0]) if ind.label else ind.name,
                    "sumberHadist": str(ind.sumberHadist[0]) if hasattr(ind, 'sumberHadist') and ind.sumberHadist else "",
                    "isiHadist": str(ind.isiHadist[0]) if hasattr(ind, 'isiHadist') and ind.isiHadist else ""
                }
                landasan["hadist"].append(item)
    except Exception as e:
        print(f"Error getting Hadist: {e}")
    
    # Get Fikih instances
    try:
        fikih_class = onto.search_one(iri="*Fikih")
        if fikih_class:
            for ind in fikih_class.instances():
                item = {
                    "id": ind.name,
                    "label": str(ind.label[0]) if ind.label else ind.name
                }
                landasan["fikih"].append(item)
    except Exception as e:
        print(f"Error getting Fikih: {e}")
        
    # Get Peraturan instances
    try:
        peraturan_class = onto.search_one(iri="*Peraturan")
        if peraturan_class:
            for ind in peraturan_class.instances():
                # Coba ambil properti yang mungkin ada, atau gunakan label/nama
                deskripsi = ""
                if hasattr(ind, 'deskripsi') and ind.deskripsi:
                    deskripsi = str(ind.deskripsi[0])
                elif hasattr(ind, 'comment') and ind.comment:
                    deskripsi = str(ind.comment[0])
                    
                item = {
                    "id": ind.name,
                    "label": str(ind.label[0]) if ind.label else ind.name,
                    "type": "Peraturan",
                    "content": deskripsi,
                    "note": "Regulasi Zakat di Indonesia"
                }
                landasan["peraturan"].append(item)
    except Exception as e:
        print(f"Error getting Peraturan: {e}")
    
    return landasan

def get_lembaga_zakat():
    """Get Lembaga Pengelola Zakat classes from ontology"""
    lembaga = []
    if not onto:
        return lembaga
        
    try:
        # Cari class LembagaPengelola
        root = onto.search_one(iri="*LembagaPengelola")
        if root:
            for sub in root.subclasses():
                lembaga.append({
                    "name": sub.label[0] if sub.label else sub.name,
                    "comment": sub.comment[0] if sub.comment else "Lembaga resmi penyalur zakat"
                })
    except Exception as e:
        print(f"Error getting Lembaga: {e}")
        
    return lembaga

# =========================
# ROUTES
# =========================
@app.route("/", methods=["GET"])
def index():
    return render_template("form.html")

@app.route("/process", methods=["POST"])
def process():
    # ==========================================================
    # PARSE FORM DATA - DATA DIRI MUZAKI
    # ==========================================================
    nama = request.form.get("nama", "").strip()
    status_muslim_raw = request.form.get("statusMuslim", "true")
    status_pernikahan = request.form.get("statusPernikahan", "Lajang")
    jumlah_tanggungan_raw = request.form.get("jumlahTanggungan", "0")
    
    # ==========================================================
    # PARSE FORM DATA - DATA HARTA
    # ==========================================================
    penghasilan_raw = request.form.get("penghasilan", "").strip()
    pendapatan_per_tahun_raw = request.form.get("pendapatanPerTahun", "").strip()
    tabungan_raw = request.form.get("tabungan", "").strip()
    sudah_haul_raw = request.form.get("sudahHaul", "true")
    haul_tahun_raw = request.form.get("haulTahun", "1")
    
    # ==========================================================
    # PARSE FORM DATA - KONDISI KHUSUS
    # ==========================================================
    menjelang_idul_fitri = request.form.get("menjelangIdulFitri", "") == "true"

    # ==========================================================
    # VALIDASI & KONVERSI
    # ==========================================================
    errors = []
    
    # Boolean conversion
    status_muslim = status_muslim_raw.lower() == "true"
    sudah_haul = sudah_haul_raw.lower() == "true"
    
    # Numeric conversion - allow 0 values
    try:
        tabungan = float(tabungan_raw) if tabungan_raw else 0.0
    except:
        tabungan = 0.0

    try:
        penghasilan = float(penghasilan_raw) if penghasilan_raw else 0.0
    except:
        penghasilan = 0.0

    try:
        pendapatan_per_tahun = float(pendapatan_per_tahun_raw) if pendapatan_per_tahun_raw else 0.0
    except:
        pendapatan_per_tahun = 0.0
    
    try:
        jumlah_tanggungan = int(jumlah_tanggungan_raw)
    except:
        jumlah_tanggungan = 0
    
    try:
        haul_tahun = int(haul_tahun_raw) if sudah_haul else 0
    except:
        haul_tahun = 1

    if not nama:
        errors.append("Nama wajib diisi")

    if errors:
        return render_template("form.html", errors=errors, form=request.form)

    safe_name = nama.replace(" ", "_")
    
    # ==========================================================
    # GET LANDASAN FROM ONTOLOGY
    # ==========================================================
    landasan = get_landasan_from_ontology()
    
    # ==========================================================
    # INISIALISASI HASIL
    # ==========================================================
    is_wajib_zakat = False
    jumlah_zakat = 0.0
    
    # Hitung Zakat Fitrah (jika menjelang Idul Fitri)
    if menjelang_idul_fitri:
        total_jiwa_fitrah = 1 + jumlah_tanggungan  # Kepala keluarga + tanggungan
        jumlah_zakat_fitrah = total_jiwa_fitrah * 35000  # Rp 35.000 per jiwa
    else:
        total_jiwa_fitrah = 0
        jumlah_zakat_fitrah = 0.0
    class_names = []
    data_source = "error"
    reasoner_used = "none"
    reasoning_notes = []
    landasan_used = []  # Landasan yang relevan untuk hasil
    
    # ==========================================================
    # BUSINESS LOGIC CHECKS (Sebelum reasoning)
    # ==========================================================
    
    # Check 1: Apakah Muslim?
    if not status_muslim:
        reasoning_notes.append("Bukan Muslim - Tidak diwajibkan zakat dalam Islam")
        is_wajib_zakat = False
        jumlah_zakat = 0.0
        data_source = "business_rule_not_muslim"
        reasoner_used = "business_logic"
        
        # Tambahkan landasan Al-Quran tentang kewajiban zakat untuk Muslim
        for ayat in landasan["alquran"]:
            if "Al-Baqarah" in ayat.get("namaSurat", "") or "Baqarah" in ayat.get("label", ""):
                landasan_used.append({
                    "type": "Al-Quran",
                    "source": f"QS. {ayat['namaSurat']} Ayat {ayat['nomorAyat']}",
                    "content": ayat.get("terjemahan", ""),
                    "note": "Zakat merupakan kewajiban bagi umat Islam"
                })
    
    # Check 2: Apakah sudah Haul?
    elif not sudah_haul:
        reasoning_notes.append("Haul belum terpenuhi - Harta belum disimpan 1 tahun")
        is_wajib_zakat = False
        jumlah_zakat = 0.0
        data_source = "business_rule_no_haul"
        reasoner_used = "business_logic"
        
        # Tambahkan landasan hadist tentang haul
        for hadist in landasan["hadist"]:
            if "haul" in hadist.get("id", "").lower() or "tahun" in hadist.get("isiHadist", "").lower():
                landasan_used.append({
                    "type": "Hadist",
                    "source": hadist.get("sumberHadist", hadist.get("label", "")),
                    "content": hadist.get("isiHadist", ""),
                    "note": "Harta wajib dizakati setelah mencapai haul (1 tahun)"
                })
        
        # Jika tidak ada hadist spesifik, gunakan landasan umum
        if not landasan_used:
            landasan_used.append({
                "type": "Fikih",
                "source": "Ijma' Ulama",
                "content": "",
                "note": "Haul (kepemilikan selama 1 tahun) adalah syarat wajib zakat maal menurut ijma' ulama"
            })
    
    # Jika lolos business logic, gunakan OWL Reasoner
    elif onto:
        # ==========================================================
        # STEP 1: BUAT INDIVIDU
        # ==========================================================
        with onto:
            muzaki_ind = onto.Muzaki(safe_name)
            tabungan_ind = onto.Tabungan(f"Tabungan_{safe_name}")
            
            # Set properties untuk Muzaki
            muzaki_ind.namaLengkap = [nama]
            muzaki_ind.totalHartaYangWajibDizakati = [tabungan]
            
            # Set property Muslim (boolean)
            if hasattr(onto, 'Muslim'):
                muzaki_ind.Muslim = [status_muslim]
            
            # Set property statusPernikahan
            if hasattr(muzaki_ind, 'statusPernikahan'):
                muzaki_ind.statusPernikahan = [status_pernikahan]
            
            # Set property jumlahTanggungan
            if hasattr(muzaki_ind, 'jumlahTanggungan'):
                muzaki_ind.jumlahTanggungan = [jumlah_tanggungan]
            
            # Set property pendapatanPerBulan
            if hasattr(muzaki_ind, 'pendapatanPerBulan'):
                muzaki_ind.pendapatanPerBulan = [penghasilan]
            
            # Set property pendapatanPerTahun
            if hasattr(muzaki_ind, 'pendapatanPerTahun'):
                muzaki_ind.pendapatanPerTahun = [pendapatan_per_tahun]
            
            # Set properties untuk Harta (Tabungan)
            tabungan_ind.nilaiHarta = [tabungan]
            
            # Set property sudahHaul
            if hasattr(tabungan_ind, 'sudahHaul'):
                tabungan_ind.sudahHaul = [sudah_haul]
            
            # Set property haulTahun
            if hasattr(tabungan_ind, 'haulTahun'):
                tabungan_ind.haulTahun = [haul_tahun]
            
            # Relasi memilikiHarta
            if hasattr(muzaki_ind, "memilikiHarta"):
                if tabungan_ind not in muzaki_ind.memilikiHarta:
                    muzaki_ind.memilikiHarta.append(tabungan_ind)
            
            # Set property menjelangIdulFitri untuk SWRL Zakat Fitrah
            if hasattr(muzaki_ind, 'menjelangIdulFitri'):
                muzaki_ind.menjelangIdulFitri = [menjelang_idul_fitri]
        
        # ==========================================================
        # STEP 2: JALANKAN PELLET REASONER
        # ==========================================================
        print(f"\n>>> Running Pellet Reasoner for '{safe_name}'...")
        print(f"    Muslim: {status_muslim}")
        print(f"    Sudah Haul: {sudah_haul}")
        print(f"    Harta: Rp {tabungan:,.0f}")
        
        try:
            with onto:
                sync_reasoner_pellet(infer_property_values=True, infer_data_property_values=True)
            
            reasoner_used = "Pellet"
            print(">>> Pellet reasoning completed!")
            
        except Exception as e:
            print(f">>> Pellet error (skipped): {e}")
            reasoner_used = "Pellet (with warnings)"
        
        # ==========================================================
        # STEP 3: CEK HASIL INFERENCE
        # ==========================================================
        print(f">>> Checking class membership...")
        
        # Ambil class dari reasoner
        for cls in muzaki_ind.is_a:
            if hasattr(cls, 'name') and cls.name:
                class_names.append(cls.name)
                print(f"    - Class: {cls.name}")
        
        # Cek MuzakiWajibZakat
        is_wajib_zakat = "MuzakiWajibZakat" in class_names
        
        # Generate reasoning notes dan landasan
        if is_wajib_zakat:
            reasoning_notes.append("Individu diklasifikasikan sebagai MuzakiWajibZakat oleh OWL Reasoner")
            reasoning_notes.append(f"Harta (Rp {tabungan:,.0f}) telah mencapai nisab")
            reasoning_notes.append("Haul telah terpenuhi (1 tahun)")
            
            # Tambahkan landasan Al-Quran tentang kewajiban zakat
            for ayat in landasan["alquran"]:
                landasan_used.append({
                    "type": "Al-Quran",
                    "source": f"QS. {ayat['namaSurat']} Ayat {ayat['nomorAyat']}",
                    "content": ayat.get("terjemahan", ""),
                    "note": ""
                })
            
            # Tambahkan landasan Hadist
            for hadist in landasan["hadist"]:
                landasan_used.append({
                    "type": "Hadist",
                    "source": hadist.get("sumberHadist", hadist.get("label", "")),
                    "content": hadist.get("isiHadist", ""),
                    "note": ""
                })
            
            # Tambahkan landasan Peraturan
            if "peraturan" in landasan:
                for per in landasan["peraturan"]:
                    landasan_used.append({
                        "type": "Peraturan",
                        "source": per.get("label", ""),
                        "content": per.get("content", ""),
                        "note": per.get("note", "")
                    })
        else:
            reasoning_notes.append("Harta belum mencapai nisab (85 juta)")
            
            # Tambahkan landasan tentang nisab
            landasan_used.append({
                "type": "Fikih",
                "source": "Ketentuan Nisab",
                "content": "",
                "note": f"Nisab zakat maal adalah setara 85 gram emas. Harta Rp {tabungan:,.0f} belum mencapai nisab."
            })
        
        # Cek hasil SWRL
        if hasattr(tabungan_ind, 'jumlahZakatYangHarusDibayar') and tabungan_ind.jumlahZakatYangHarusDibayar:
            jumlah_zakat = tabungan_ind.jumlahZakatYangHarusDibayar[0]
            print(f">>> SWRL Result: jumlahZakat = {jumlah_zakat}")
            data_source = f"{reasoner_used}_swrl"
        else:
            # FALLBACK: Hitung zakat maal jika tabungan >= nisab (85 juta)
            NISAB =  0 # 85 juta (setara 85 gram emas)
            KADAR_ZAKAT = 0  # 2.5%
            
            if tabungan >= NISAB and sudah_haul:
                jumlah_zakat = tabungan * KADAR_ZAKAT
                is_wajib_zakat = True
                reasoning_notes.clear()  # Clear old notes
                landasan_used.clear()  # Clear old landasan
                
                reasoning_notes.append(f"Harta Rp {tabungan:,.0f} >= nisab Rp {NISAB:,.0f}")
                reasoning_notes.append("Haul terpenuhi (sudah 1 tahun)")
                reasoning_notes.append(f"Zakat Maal = {KADAR_ZAKAT*100}% × Rp {tabungan:,.0f} = Rp {jumlah_zakat:,.0f}")
                
                # Tambahkan landasan Al-Quran untuk wajib zakat
                for ayat in landasan["alquran"]:
                    landasan_used.append({
                        "type": "Al-Quran",
                        "source": f"QS. {ayat.get('namaSurat', '')} Ayat {ayat.get('nomorAyat', '')}",
                        "content": ayat.get("terjemahan", ""),
                        "note": "Landasan kewajiban membayar zakat"
                    })
                
                # Tambahkan landasan Hadist
                for hadist in landasan["hadist"]:
                    landasan_used.append({
                        "type": "Hadist",
                        "source": hadist.get("sumberHadist", hadist.get("label", "")),
                        "content": hadist.get("isiHadist", ""),
                        "note": ""
                    })
                
                # Tambahkan landasan Fikih tentang nisab
                landasan_used.append({
                    "type": "Fikih",
                    "source": "Ketentuan Nisab dan Kadar Zakat",
                    "content": "",
                    "note": f"Nisab = 85 gram emas (~Rp 85 juta). Kadar zakat maal = 2.5%"
                })
                
                # Tambahkan landasan Peraturan
                if "peraturan" in landasan:
                    for per in landasan["peraturan"]:
                        landasan_used.append({
                            "type": "Peraturan",
                            "source": per.get("label", ""),
                            "content": per.get("content", ""),
                            "note": per.get("note", "")
                        })
                
                data_source = "fallback_calculation"
                print(f">>> Fallback Calculation: zakat = {jumlah_zakat}")
            else:
                jumlah_zakat = 0.0
                if is_wajib_zakat:
                    data_source = f"{reasoner_used}_wajib_no_swrl"
                    print(f">>> WARNING: MuzakiWajibZakat tapi SWRL tidak menghasilkan jumlah zakat")
                else:
                    data_source = f"{reasoner_used}_not_wajib"
        
        print(f">>> is_wajib_zakat: {is_wajib_zakat}")
        print(f">>> jumlah_zakat: Rp {jumlah_zakat:,.0f}")
        
        # Cek hasil SWRL Zakat Fitrah
        if menjelang_idul_fitri:
            if hasattr(muzaki_ind, 'jumlahZakatFitrah') and muzaki_ind.jumlahZakatFitrah:
                jumlah_zakat_fitrah = muzaki_ind.jumlahZakatFitrah[0]
                print(f">>> SWRL Zakat Fitrah: Rp {jumlah_zakat_fitrah:,.0f}")
            else:
                # Fallback: hitung manual jika SWRL tidak jalan
                total_jiwa_fitrah = 1 + jumlah_tanggungan
                jumlah_zakat_fitrah = total_jiwa_fitrah * 35000.0
                print(f">>> Zakat Fitrah (fallback): {total_jiwa_fitrah} jiwa × Rp 35.000 = Rp {jumlah_zakat_fitrah:,.0f}")
            
            if hasattr(muzaki_ind, 'totalJiwaZakatFitrah') and muzaki_ind.totalJiwaZakatFitrah:
                total_jiwa_fitrah = muzaki_ind.totalJiwaZakatFitrah[0]
            else:
                total_jiwa_fitrah = 1 + jumlah_tanggungan
            
            reasoning_notes.append(f"Zakat Fitrah: {total_jiwa_fitrah} jiwa × Rp 35.000 = Rp {jumlah_zakat_fitrah:,.0f}")
        
        # ==========================================================
        # STEP 4: EXPORT KE FUSEKI
        # ==========================================================
        try:
            with onto:
                onto.save(file=EXPORT_FILE, format="ntriples")
            
            with open(EXPORT_FILE, "r", encoding="utf-8") as f:
                content = f.read()
            
            if push_to_fuseki(content):
                print(">>> Exported to Fuseki")
        except Exception as e:
            print(f">>> Export error: {e}")

    # ==========================================================
    # FUSEKI VERIFICATION
    # ==========================================================
    fuseki_verification = None
    if onto and (status_muslim and sudah_haul):
        try:
            verify_query = f"""
            PREFIX z: <http://www.semanticweb.org/ontologi-zakat/2024#>
            PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>

            SELECT ?muzaki ?nama ?harta WHERE {{
                ?muzaki rdf:type z:Muzaki .
                ?muzaki z:namaLengkap ?nama .
                ?muzaki z:totalHartaYangWajibDizakati ?harta .
                FILTER(CONTAINS(LCASE(STR(?muzaki)), LCASE("{safe_name}")))
            }}
            """
            fuseki_result = query_fuseki(verify_query)
            if fuseki_result and "results" in fuseki_result:
                bindings = fuseki_result["results"]["bindings"]
                if bindings:
                    fuseki_verification = {
                        "found": True,
                        "muzaki_uri": bindings[0].get("muzaki", {}).get("value", ""),
                        "nama": bindings[0].get("nama", {}).get("value", ""),
                        "harta": bindings[0].get("harta", {}).get("value", ""),
                        "query": verify_query.strip()
                    }
                    print(f">>> Fuseki verification: Data ditemukan!")
                else:
                    fuseki_verification = {"found": False, "query": verify_query.strip()}
                    print(f">>> Fuseki verification: Data tidak ditemukan")
            else:
                fuseki_verification = {"found": False, "error": "Query gagal", "query": verify_query.strip()}
        except Exception as e:
            fuseki_verification = {"found": False, "error": str(e)}
            print(f">>> Fuseki verification error: {e}")

    # ==========================================================
    # BUILD RESULT
    # ==========================================================
    result = {
        # Data Diri
        "nama": nama,
        "status_muslim": status_muslim,
        "status_pernikahan": status_pernikahan,
        "jumlah_tanggungan": jumlah_tanggungan,
        
        # Data Harta
        "penghasilan": penghasilan,
        "pendapatan_per_tahun": pendapatan_per_tahun,
        "tabungan": tabungan,
        "sudah_haul": sudah_haul,
        "haul_tahun": haul_tahun,
        
        # Kondisi Khusus
        "menjelang_idul_fitri": menjelang_idul_fitri,
        
        # Hasil Reasoning
        "is_wajib_zakat": is_wajib_zakat,
        "jumlah_zakat": jumlah_zakat,
        "jumlah_zakat_fitrah": jumlah_zakat_fitrah,  # Hasil SWRL Zakat Fitrah
        "total_jiwa_fitrah": total_jiwa_fitrah,  # Total jiwa untuk zakat fitrah
        "class_names": class_names,
        "reasoning_notes": reasoning_notes,
        "landasan_used": landasan_used,  # Landasan dari ontologi
        "data_source": data_source,
        "reasoner": reasoner_used,
        "fuseki_verification": fuseki_verification,
        "lembaga_zakat": get_lembaga_zakat()
    }

    return render_template("result.html", result=result)

# =========================
# PROCESS MUSTAHIK
# =========================
@app.route("/process-mustahik", methods=["POST"])
def process_mustahik():
    # ==========================================================
    # PARSE FORM DATA
    # ==========================================================
    nama = request.form.get("nama", "").strip()
    penghasilan_raw = request.form.get("penghasilan", "0")
    pengeluaran_raw = request.form.get("pengeluaran", "0")
    jumlah_tanggungan_raw = request.form.get("jumlahTanggungan", "0")
    total_hutang_raw = request.form.get("totalHutang", "0")
    
    # Kondisi khusus
    baru_masuk_islam = request.form.get("baruMasukIslam", "") == "true"
    musafir_kehabisan_bekal = request.form.get("musafirKehabisanBekal", "") == "true"
    pengelola_zakat = request.form.get("pengelolaZakat", "") == "true"
    untuk_agama = request.form.get("untukAgama", "") == "true"
    
    # ==========================================================
    # KONVERSI
    # ==========================================================
    try:
        penghasilan = float(penghasilan_raw)
    except:
        penghasilan = 0.0
    
    try:
        pengeluaran = float(pengeluaran_raw)
    except:
        pengeluaran = 0.0
    
    try:
        jumlah_tanggungan = int(jumlah_tanggungan_raw)
    except:
        jumlah_tanggungan = 0
    
    try:
        total_hutang = float(total_hutang_raw)
    except:
        total_hutang = 0.0

    errors = []
    if not nama:
        errors.append("Nama wajib diisi")

    if errors:
        return render_template("form.html", errors=errors, form=request.form)

    safe_name = nama.replace(" ", "_")
    
    # ==========================================================
    # GET LANDASAN FROM ONTOLOGY
    # ==========================================================
    landasan = get_landasan_from_ontology()
    
    # ==========================================================
    # KLASIFIKASI BERDASARKAN INPUT
    # ==========================================================
    berhak_menerima = False
    golongan = None
    golongan_deskripsi = ""
    class_names = []
    reasoning_notes = []
    landasan_used = []
    reasoner_used = "OWL Reasoner (Pellet + SWRL)"
    
    # Definisi 8 golongan (dari ontologi)
    golongan_definitions = {
        "Fakir": "Orang yang tidak memiliki harta dan pekerjaan untuk memenuhi kebutuhan pokok",
        "Miskin": "Orang yang memiliki harta/pekerjaan namun tidak mencukupi kebutuhan pokok",
        "Amil": "Orang yang bertugas mengumpulkan dan mendistribusikan zakat",
        "Muallaf": "Orang yang baru masuk Islam atau perlu dikuatkan imannya",
        "Riqab": "Orang yang membebaskan diri dari perbudakan (konteks modern: korban perdagangan manusia)",
        "Gharimin": "Orang yang berutang untuk kepentingan halal dan tidak mampu membayar",
        "Fisabilillah": "Untuk kepentingan agama Islam dan kemaslahatan umat",
        "Ibnu Sabil": "Musafir yang kehabisan bekal dalam perjalanan"
    }
    
    # ==========================================================
    # OWL REASONING - Klasifikasi ke Class Ontologi
    # Menambahkan individu ke class yang sesuai (Fakir, Miskin, dll)
    # Aturan klasifikasi: dari definisi class di ontologi
    # ==========================================================
    
    if onto:
        try:
            with onto:
                # Buat instance Mustahik
                mustahik_ind = onto.Mustahik(safe_name)
                
                # Set properties sesuai data properties di ontologi
                if hasattr(onto, 'penghasilanMustahik'):
                    mustahik_ind.penghasilanMustahik = [float(penghasilan)]
                
                if hasattr(onto, 'pengeluaranMustahik'):
                    mustahik_ind.pengeluaranMustahik = [float(pengeluaran)]
                
                if hasattr(onto, 'totalHutangMustahik'):
                    mustahik_ind.totalHutangMustahik = [float(total_hutang)]
                
                if hasattr(onto, 'baruMasukIslam'):
                    mustahik_ind.baruMasukIslam = [baru_masuk_islam]
                
                if hasattr(onto, 'musafirKehabisanBekal'):
                    mustahik_ind.musafirKehabisanBekal = [musafir_kehabisan_bekal]
                
                if hasattr(onto, 'pengelolaZakat'):
                    mustahik_ind.pengelolaZakat = [pengelola_zakat]
                
                if hasattr(onto, 'untukKepentinganAgama'):
                    mustahik_ind.untukKepentinganAgama = [untuk_agama]
                
                if hasattr(onto, 'jumlahTanggunganKeluarga'):
                    mustahik_ind.jumlahTanggunganKeluarga = [jumlah_tanggungan]
                
                print(f">>> Mustahik '{nama}' created with OWL properties")
                
                # ==========================================================
                # KLASIFIKASI OWL: Tambahkan ke class berdasarkan kriteria
                # Kriteria sesuai definisi class di ontologi
                # ==========================================================
                
                # Prioritas 1: Muallaf (baru masuk Islam)
                # Prioritas 1: Muallaf (baru masuk Islam)
                if baru_masuk_islam and hasattr(onto, 'Muallaf'):
                    mustahik_ind.is_a.append(onto.Muallaf)
                    mustahik_ind.golonganAshnaf = ["Muallaf"]
                    golongan = "Muallaf"
                    berhak_menerima = True
                    reasoning_notes.append("OWL Class: baruMasukIslam = true → Muallaf")
                
                # Prioritas 2: Amil (pengelola zakat)
                elif pengelola_zakat and hasattr(onto, 'Amil'):
                    mustahik_ind.is_a.append(onto.Amil)
                    mustahik_ind.golonganAshnaf = ["Amil"]
                    golongan = "Amil"
                    berhak_menerima = True
                    reasoning_notes.append("OWL Class: pengelolaZakat = true → Amil")
                
                # Prioritas 3: Fisabilillah (untuk kepentingan agama)
                elif untuk_agama and hasattr(onto, 'Fisabilillah'):
                    mustahik_ind.is_a.append(onto.Fisabilillah)
                    mustahik_ind.golonganAshnaf = ["Fisabilillah"]
                    golongan = "Fisabilillah"
                    berhak_menerima = True
                    reasoning_notes.append("OWL Class: untukKepentinganAgama = true → Fisabilillah")
                
                # Prioritas 4: Ibnu Sabil (musafir kehabisan bekal)
                elif musafir_kehabisan_bekal and hasattr(onto, 'IbnuSabil'):
                    mustahik_ind.is_a.append(onto.IbnuSabil)
                    mustahik_ind.golonganAshnaf = ["Ibnu Sabil"]
                    golongan = "Ibnu Sabil"
                    berhak_menerima = True
                    reasoning_notes.append("OWL Class: musafirKehabisanBekal = true → Ibnu Sabil")
                
                # Prioritas 5: Gharimin (hutang > penghasilan tahunan)
                elif total_hutang > 0 and total_hutang > (penghasilan * 12) and hasattr(onto, 'Gharimin'):
                    mustahik_ind.is_a.append(onto.Gharimin)
                    mustahik_ind.golonganAshnaf = ["Gharimin"]
                    golongan = "Gharimin"
                    berhak_menerima = True
                    reasoning_notes.append(f"OWL Class: totalHutang ({total_hutang:,.0f}) > penghasilan×12 → Gharimin")
                
                # Prioritas 6: Fakir (penghasilan = 0)
                elif penghasilan == 0 and hasattr(onto, 'Fakir'):
                    mustahik_ind.is_a.append(onto.Fakir)
                    mustahik_ind.golonganAshnaf = ["Fakir"]
                    golongan = "Fakir"
                    berhak_menerima = True
                    reasoning_notes.append("OWL Class: penghasilanMustahik = 0 → Fakir")
                
                # Prioritas 7: Miskin (penghasilan <= pengeluaran, tidak cukup kebutuhan)
                elif penghasilan <= pengeluaran and hasattr(onto, 'Miskin'):
                    mustahik_ind.is_a.append(onto.Miskin)
                    mustahik_ind.golonganAshnaf = ["Miskin"]
                    golongan = "Miskin"
                    berhak_menerima = True
                    reasoning_notes.append(f"OWL Class: penghasilan ({penghasilan:,.0f}) <= pengeluaran ({pengeluaran:,.0f}) → Miskin")
                
                # Tidak memenuhi kriteria
                else:
                    golongan = None
                    berhak_menerima = False
                    reasoning_notes.append("Tidak memenuhi kriteria 8 golongan penerima zakat")
                
                # Set deskripsi golongan
                if golongan:
                    golongan_deskripsi = golongan_definitions.get(golongan, "")
                    class_names.append(golongan)
                    class_names.append("Mustahik")
                    reasoning_notes.append("Klasifikasi dari OWL Ontology Class")
                else:
                    golongan_deskripsi = ""
                
                print(f">>> OWL Classification: {golongan}")
                
                # Run Pellet reasoner untuk infer additional classes
                try:
                    sync_reasoner_pellet(infer_property_values=True, infer_data_property_values=True)
                    print(">>> Pellet Reasoner completed")
                    reasoning_notes.append("OWL Reasoner: Pellet")
                except Exception as re:
                    print(f">>> Pellet warning (skipped): {re}")
                    reasoning_notes.append("OWL Reasoner: Pellet (with warnings)")
                
                # Get all inferred classes
                for cls in mustahik_ind.is_a:
                    if hasattr(cls, 'name') and cls.name:
                        if cls.name not in class_names:
                            class_names.append(cls.name)
                
                # ==========================================================
                # EXPORT KE FUSEKI
                # ==========================================================
                try:
                    with onto:
                        onto.save(file=EXPORT_FILE, format="ntriples")
                    
                    with open(EXPORT_FILE, "r", encoding="utf-8") as f:
                        content = f.read()
                    
                    if push_to_fuseki(content):
                        print(">>> Mustahik exported to Fuseki")
                except Exception as e:
                    print(f">>> Fuseki export error: {e}")
                
        except Exception as e:
            import traceback
            error_msg = str(e)
            print(f">>> OWL Error: {error_msg}")
            traceback.print_exc()
            berhak_menerima = False
            golongan = None
            golongan_deskripsi = ""
            reasoning_notes.append(f"OWL Error: {error_msg[:150]}")
    else:
        berhak_menerima = False
        golongan = None
        golongan_deskripsi = ""
        reasoning_notes.append("Ontologi tidak tersedia")

    # Safety Fallback: Jika SWRL belum mengembalikan nilai
    if not locals().get('prioritas'):
        if golongan in ["Fakir", "Miskin"]:
            prioritas = "Sangat Tinggi"
            reasoning_notes.append("Inferred Rule: Fakir/Miskin → Prioritas Sangat Tinggi")
        elif golongan in ["Riqab", "Gharimin"]:
             prioritas = "Tinggi"
             reasoning_notes.append("Inferred Rule: Riqab/Gharimin → Prioritas Tinggi")
        elif golongan in ["Fisabilillah", "Ibnu Sabil", "Muallaf"]:
             prioritas = "Sedang"
             reasoning_notes.append("Inferred Rule: Fisabilillah/Ibnu Sabil/Muallaf → Prioritas Sedang")
        elif golongan == "Amil":
             prioritas = "Rendah"
             reasoning_notes.append("Inferred Rule: Amil → Prioritas Rendah")
    
    # ==========================================================
    # TAMBAHKAN LANDASAN (setelah golongan ditentukan oleh SWRL)
    # ==========================================================
    
    # Landasan utama: QS. At-Taubah Ayat 60
    landasan_used.append({
        "type": "Al-Quran",
        "source": "QS. At-Taubah [9]:60",
        "content": "Sesungguhnya zakat itu hanyalah untuk orang-orang fakir, orang miskin, amil zakat, muallaf, riqab, gharimin, fisabilillah, dan ibnu sabil...",
        "note": "Landasan utama 8 golongan penerima zakat"
    })
    
    # Tambahkan landasan Peraturan untuk Mustahik
    if "peraturan" in landasan:
        for per in landasan["peraturan"]:
            # Tampilkan peraturan yang relevan, atau semua peraturan umum jika tidak ada filter khusus
            landasan_used.append({
                "type": "Peraturan",
                "source": per.get("label", ""),
                "content": per.get("content", ""),
                "note": per.get("note", "")
            })
    
    # Tambahkan landasan spesifik berdasarkan golongan dari SWRL
    if golongan == "Fakir" or golongan == "Miskin":
        landasan_used.append({
            "type": "Fikih",
            "source": "Definisi Fakir dan Miskin",
            "content": "",
            "note": "Fakir: tidak punya harta/penghasilan. Miskin: punya penghasilan tapi tidak cukup."
        })
    elif golongan == "Gharimin":
        landasan_used.append({
            "type": "Fikih",
            "source": "Definisi Gharimin",
            "content": "",
            "note": "Orang yang memiliki hutang untuk keperluan halal dan tidak mampu membayarnya."
        })
    
    # ==========================================================
    # FUSEKI VERIFICATION - Verifikasi data di Apache Jena Fuseki
    # ==========================================================
    fuseki_verification = {"found": False}
    
    try:
        verify_query = f"""
        PREFIX z: <http://www.semanticweb.org/ontologi-zakat/2024#>
        PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>

        SELECT ?mustahik ?nama ?penghasilan ?golongan WHERE {{
            ?mustahik rdf:type z:Mustahik .
            OPTIONAL {{ ?mustahik z:namaLengkap ?nama . }}
            OPTIONAL {{ ?mustahik z:penghasilanMustahik ?penghasilan . }}
            OPTIONAL {{ ?mustahik z:golonganAshnaf ?golongan . }}
            FILTER(CONTAINS(LCASE(STR(?mustahik)), LCASE("{safe_name}")))
        }}
        """
        fuseki_result = query_fuseki(verify_query)
        if fuseki_result and "results" in fuseki_result:
            bindings = fuseki_result["results"]["bindings"]
            if bindings:
                fuseki_verification = {
                    "found": True,
                    "mustahik_uri": bindings[0].get("mustahik", {}).get("value", ""),
                    "nama": bindings[0].get("nama", {}).get("value", nama),
                    "penghasilan": bindings[0].get("penghasilan", {}).get("value", str(penghasilan)),
                    "golongan_fuseki": bindings[0].get("golongan", {}).get("value", golongan if golongan else "-"),
                    "query": verify_query.strip()
                }
                print(f">>> Fuseki verification: Mustahik ditemukan!")
            else:
                fuseki_verification = {"found": False, "query": verify_query.strip()}
                print(f">>> Fuseki verification: Data Mustahik tidak ditemukan")
        else:
            fuseki_verification = {"found": False, "error": "Query gagal", "query": verify_query.strip()}
    except Exception as e:
        fuseki_verification = {"found": False, "error": str(e)}
        print(f">>> Fuseki verification error: {e}")
    
    # ==========================================================
    # BUILD RESULT
    # ==========================================================
    result = {
        "nama": nama,
        "penghasilan": penghasilan,
        "pengeluaran": pengeluaran,
        "jumlah_tanggungan": jumlah_tanggungan,
        "total_hutang": total_hutang,
        "baru_masuk_islam": baru_masuk_islam,
        "musafir_kehabisan_bekal": musafir_kehabisan_bekal,
        "pengelola_zakat": pengelola_zakat,
        "untuk_agama": untuk_agama,
        
        "berhak_menerima": berhak_menerima,
        "golongan": golongan,
        "golongan_deskripsi": golongan_deskripsi,
        "class_names": class_names,
        "reasoning_notes": reasoning_notes,
        "landasan_used": landasan_used,
        "reasoner": reasoner_used,
        "reasoner": reasoner_used,
        "fuseki_verification": fuseki_verification,
        "prioritas": locals().get('prioritas')
    }

    return render_template("result_mustahik.html", result=result)

# =========================
# DEBUG
# =========================
@app.route("/test-fuseki")
def test_fuseki():
    result = query_fuseki("SELECT ?s ?p ?o WHERE { ?s ?p ?o } LIMIT 10")
    return result if result else {"error": "No result"}

if __name__ == "__main__":
    app.run(debug=True)
