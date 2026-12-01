"""Document Intelligence ImportExport Corp.

1) Klasifikasi jenis dokumen: TF-IDF (word 1-2 gram + char 3-5 gram) + Logistic Regression.
2) Ekstraksi field: regular expression (HS code, nilai, kuantitas, berat, B/L, kapal, negara asal, nomor izin).
3) Rule engine kesiapan dokumen (kelengkapan & konsistensi) -> status COMPLETE / INCOMPLETE + daftar isu.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import joblib
import pandas as pd
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import FeatureUnion, Pipeline

DOC_TYPES = ["INVOICE", "PACKING_LIST", "BILL_OF_LADING", "CERT_ORIGIN", "IMPORT_PERMIT", "INSURANCE"]
UNKNOWN = "TIDAK_DIKENALI"       # label untuk teks kosong / acak / keyakinan model di bawah ambang
DEFAULT_MIN_CONFIDENCE = 0.5


class DocClassifier:
    def __init__(self, model_dir: Path, train_csv: Path):
        self.path = Path(model_dir) / "doc_clf.joblib"
        self.metrics_path = Path(model_dir) / "doc_clf_metrics.json"
        self.train_csv = Path(train_csv)
        self.pipe: Pipeline | None = None
        self.metrics: dict = {}

    def load_or_train(self) -> "DocClassifier":
        """Muat model tersimpan; latih ulang bila file belum ada, rusak, atau dibuat versi scikit-learn lain."""
        try:
            if not (self.path.exists() and self.metrics_path.exists()):
                raise FileNotFoundError(self.path)
            metrics = json.loads(self.metrics_path.read_text(encoding="utf-8"))
            if metrics.get("sklearn_version") != sklearn.__version__:
                raise RuntimeError("model dilatih dengan versi scikit-learn berbeda")
            pipe = joblib.load(self.path)
            if sorted(pipe.classes_) != sorted(DOC_TYPES):
                raise RuntimeError("label model tidak cocok dengan DOC_TYPES")
            pipe.predict_proba(["uji muat model"])
            self.pipe, self.metrics = pipe, metrics
        except Exception:
            self.train()
        return self

    def train(self) -> dict:
        df = pd.read_csv(self.train_csv)
        Xtr, Xte, ytr, yte = train_test_split(df["teks"], df["jenis"], test_size=0.25, random_state=42,
                                              stratify=df["jenis"])
        feats = FeatureUnion([("word", TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)),
                              ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=3, max_features=20000))])
        self.pipe = Pipeline([("tfidf", feats), ("clf", LogisticRegression(max_iter=2000, C=4.0))])
        self.pipe.fit(Xtr, ytr)
        pred = self.pipe.predict(Xte)
        self.metrics = {"model": "TF-IDF(word1-2 + char3-5) + LogisticRegression", "n_train": int(len(Xtr)),
                        "n_test": int(len(Xte)), "accuracy": round(float(accuracy_score(yte, pred)), 4),
                        "labels": DOC_TYPES,
                        "confusion_matrix": confusion_matrix(yte, pred, labels=DOC_TYPES).tolist(),
                        "report": classification_report(yte, pred, output_dict=True, zero_division=0),
                        "sklearn_version": sklearn.__version__}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self.pipe, self.path)
        self.metrics_path.write_text(json.dumps(self.metrics, indent=2), encoding="utf-8")
        return self.metrics

    def predict(self, text: str) -> tuple[str, float]:
        """Prediksi mentah model: (label dengan probabilitas tertinggi, probabilitasnya)."""
        proba = self.pipe.predict_proba([text or ""])[0]
        i = int(proba.argmax())
        return str(self.pipe.classes_[i]), round(float(proba[i]), 4)

    def classify(self, text: str, min_confidence: float = DEFAULT_MIN_CONFIDENCE) -> dict:
        """Klasifikasi untuk dipakai sistem: teks kosong / keyakinan rendah diberi label TIDAK_DIKENALI sehingga
        dokumen acak tidak dihitung sebagai dokumen wajib oleh rule engine."""
        if not (text or "").strip():
            return {"jenis": UNKNOWN, "keyakinan": 0.0, "dikenali": False, "kandidat": []}
        proba = self.pipe.predict_proba([text])[0]
        ranked = sorted(zip(self.pipe.classes_, proba), key=lambda x: -x[1])
        label, p = str(ranked[0][0]), round(float(ranked[0][1]), 4)
        ok = p >= float(min_confidence)
        return {"jenis": label if ok else UNKNOWN, "keyakinan": p, "dikenali": ok,
                "kandidat": [{"jenis": str(c), "p": round(float(q), 4)} for c, q in ranked[:3]]}


# Catatan: pemisah memakai [ \t]* (bukan \s*) supaya field yang nilainya kosong tidak "menyeberang" ke baris berikutnya.
_PATTERNS = {
    "invoice_no": r"(?:Invoice No|Ref\. Invoice No)[ \t]*:[ \t]*([A-Z0-9\-]+)",
    "hs_code": r"(?:HS Code|Pos Tarif / HS)[ \t]*:[ \t]*(\d{4}\.\d{2})",
    "total_value_usd": r"Total Amount[ \t]*:[ \t]*USD[ \t]*([\d,]+\.\d{2})",
    "quantity": r"(?:Quantity|Jumlah Kuota)[ \t]*:[ \t]*([\d,]+)",
    "gross_weight_kg": r"Gross Weight[ \t]*:[ \t]*([\d,]+)[ \t]*kg",
    "containers": r"(?:Number of Containers[ \t]*:[ \t]*(\d+)|Packages[ \t]*:[ \t]*(\d+)[ \t]*x)",
    "bl_no": r"B/L No[ \t]*:[ \t]*([A-Z0-9]+)",
    "vessel": r"(?:Vessel|Conveyance)[ \t]*:[ \t]*(MV [A-Za-z ]+?)(?:[ \t]{2,}|[ \t]+Voyage|$)",
    "origin": r"(?:Country of Origin|Negara Asal)[ \t]*:[ \t]*([A-Za-z ]+)",
    "consignee": r"(?:Buyer / Consignee|Consignee|Diberikan kepada|Insured)[ \t]*:[ \t]*([A-Za-z .]+)",
    "permit_no": r"Nomor[ \t]*:[ \t]*(PI-[\d./]+)",
    "scheme": r"Scheme[ \t]*:[ \t]*([A-Za-z \-]+)",
}
_FLOAT_FIELDS = ("total_value_usd",)
_INT_FIELDS = ("quantity", "gross_weight_kg", "containers")


def extract_fields(text: str) -> dict:
    """Ekstraksi field dengan regex. Nilai yang tidak bisa diurai (mis. derau OCR 'Quantity: ,') dilewati,
    tidak pernah melempar exception."""
    out = {}
    text = (text or "").replace("\r\n", "\n").replace("\r", "\n")  # teks dari Windows / unggahan browser
    for k, pat in _PATTERNS.items():
        m = re.search(pat, text, flags=re.MULTILINE)
        if not m:
            continue
        val = next((g for g in m.groups() if g), "").strip()
        if not val:
            continue
        try:
            if k in _FLOAT_FIELDS:
                val = float(val.replace(",", ""))
            elif k in _INT_FIELDS:
                val = int(val.replace(",", ""))
        except ValueError:
            continue
        out[k] = val
    return out


def check_readiness(po: dict | None, shipment: dict, docs: list[dict], vessel_name: str | None) -> dict:
    """Rule engine kesiapan dokumen impor.
    po: {kode_hs, nilai_usd, jumlah, klaim_fta, wajib_izin_impor}; docs: [{jenis, fields}]"""
    known = [d for d in docs if d.get("jenis") in DOC_TYPES]
    unrecognized = [d.get("nama_file") or d.get("jenis") or "?" for d in docs if d.get("jenis") not in DOC_TYPES]
    present = {d["jenis"]: (d.get("fields") or {}) for d in known}
    if not po:  # data induk tidak lengkap: jangan crash, laporkan sebagai isu blocking
        return {"status": "INCOMPLETE", "score": 0.0, "required": [], "present": sorted(present), "missing": [],
                "issues": ["R0 pesanan pembelian (PO) untuk pengiriman ini tidak ditemukan"], "warnings": [],
                "checks": [{"rule": "R0 PO tersedia", "passed": False}], "consistency": 0.0,
                "unrecognized": unrecognized}
    required = ["INVOICE", "PACKING_LIST", "BILL_OF_LADING"]
    if po.get("klaim_fta"):
        required.append("CERT_ORIGIN")
    if int(po.get("wajib_izin_impor") or 0):
        required.append("IMPORT_PERMIT")
    issues, warnings, checks = [], [], []
    missing = [r for r in required if r not in present]
    for m in missing:
        issues.append(f"R1 dokumen wajib belum ada: {m}")
    checks.append(("R1 kelengkapan dokumen wajib", not missing))
    inv, pl, bl = present.get("INVOICE", {}), present.get("PACKING_LIST", {}), present.get("BILL_OF_LADING", {})
    ok = not (inv and pl) or inv.get("quantity") == pl.get("quantity")
    checks.append(("R2 kuantitas invoice = packing list", ok))
    if not ok:
        issues.append(f"R2 kuantitas berbeda: invoice {inv.get('quantity')} vs PL {pl.get('quantity')}")
    hs_docs = {d: f.get("hs_code") for d, f in present.items() if f.get("hs_code")}
    ok = all(h == po.get("kode_hs") for h in hs_docs.values())
    checks.append(("R3 HS code konsisten dengan PO", ok))
    if not ok:
        issues.append(f"R3 HS code tidak konsisten: {hs_docs} vs PO {po.get('kode_hs')}")
    ok = not bl or not vessel_name or (bl.get("vessel") or "").strip() == vessel_name
    checks.append(("R4 nama kapal B/L = arrival notice", ok))
    if not ok:
        issues.append(f"R4 kapal B/L '{bl.get('vessel')}' != '{vessel_name}'")
    cons = [f.get("consignee", "").strip() for f in present.values() if f.get("consignee")]
    ok = all(c.startswith("PT ImportExport Corp") for c in cons)
    checks.append(("R5 consignee = PT ImportExport Corp", ok))
    if not ok:
        issues.append(f"R5 consignee tidak sesuai: {sorted(set(cons))}")
    val = inv.get("total_value_usd")
    po_val = float(po.get("nilai_usd") or 0.0)
    ok = val is not None and abs(val - po_val) <= 0.05 * po_val
    checks.append(("R6 nilai invoice sesuai PO (±5%)", ok))
    if not ok and inv:
        issues.append(f"R6 nilai invoice {val} vs PO {po.get('nilai_usd')}")
    if pl.get("gross_weight_kg") and bl.get("gross_weight_kg") and pl["gross_weight_kg"] != bl["gross_weight_kg"]:
        diff = abs(pl["gross_weight_kg"] - bl["gross_weight_kg"]) / bl["gross_weight_kg"]
        (warnings if diff <= 0.02 else issues).append(
            f"R7 berat PL {pl['gross_weight_kg']} vs B/L {bl['gross_weight_kg']} (selisih {diff:.1%})")
        checks.append(("R7 berat PL ~ B/L (toleransi 2%)", diff <= 0.02))
    score = sum(1 for _, ok in checks if ok) / len(checks)
    return {"status": "COMPLETE" if not issues else "INCOMPLETE", "score": round(score, 3), "required": required,
            "present": sorted(present), "missing": missing, "issues": issues, "warnings": warnings,
            "checks": [{"rule": r, "passed": ok} for r, ok in checks],
            "consistency": round(max(0.0, 1.0 - 0.15 * len(warnings)
                                     - 0.25 * len([i for i in issues if not i.startswith("R1")])), 3),
            "unrecognized": unrecognized}
