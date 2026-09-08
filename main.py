from owlready2 import *

# ============================================================
# 1. LOAD ONTOLOGY
# ============================================================
# Pastikan nama file .owl kamu benar
ONTOLOGY_FILE = "SQRID.owl"

onto = get_ontology(ONTOLOGY_FILE).load()
print("Ontology loaded:", onto)


# ============================================================
# 2. TAMPILKAN SEMUA CLASS
# ============================================================
print("\n==============================")
print("📌 LIST SEMUA CLASS")
print("==============================")
for cls in onto.classes():
    print(" -", cls)


# ============================================================
# 3. TAMPILKAN SEMUA PROPERTY
# ============================================================
print("\n==============================")
print("📌 OBJECT PROPERTY")
print("==============================")
for prop in onto.object_properties():
    print(" -", prop)

print("\n==============================")
print("📌 DATA PROPERTY")
print("==============================")
for prop in onto.data_properties():
    print(" -", prop)


# ============================================================
# 4. TAMPILKAN INDIVIDUAL
# ============================================================
print("\n==============================")
print("📌 SEMUA INDIVIDUAL")
print("==============================")
for ind in onto.individuals():
    print(" -", ind)


# ============================================================
# 5. JALANKAN REASONER (SWRL IKUT DIEKSEKUSI)
# ============================================================
print("\n==============================")
print("⚙️  RUNNING REASONER (HERMITE)")
print("==============================")

try:
    sync_reasoner()     # ini menjalankan reasoning (termasuk SWRL dalam .owl)
    print("Reasoning selesai tanpa error.")
except Exception as e:
    print("❌ ERROR saat reasoning:", e)


# ============================================================
# 6. HASIL INFERENSI
# ============================================================
print("\n==============================")
print("📌 HASIL INFERENSI PER INDIVIDUAL")
print("==============================")

for ind in onto.individuals():
    print(f"\nIndividual: {ind}")
    print("Class setelah reasoning:")
    for cls in ind.is_a:
        print("  →", cls)


# ============================================================
# 7. SIMPAN KEMBALI (opsional)
# ============================================================
SAVE_OUTPUT = False   # ubah jadi True kalau ingin menyimpan hasil inferensi

if SAVE_OUTPUT:
    onto.save(file="ontology_inferred.owl", format="rdfxml")
    print("\nOntology hasil reasoning disimpan ke ontology_inferred.owl")
