import csv
import io
import json
import os
import urllib.request

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(BASE_DIR, "data", "E-MTAB-15225")
os.makedirs(OUT_DIR, exist_ok=True)

SDRF_URL = "https://ftp.ebi.ac.uk/biostudies/fire/E-MTAB-/225/E-MTAB-15225/Files/E-MTAB-15225.sdrf.txt"
IDF_URL = "https://ftp.ebi.ac.uk/biostudies/fire/E-MTAB-/225/E-MTAB-15225/Files/E-MTAB-15225.idf.txt"

VISIT_TO_WEEK = {"A": 0, "B": 16, "E": 48}


def fetch_text(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read().decode("utf-8", errors="replace")
    with open(dest, "w", encoding="utf-8") as f:
        f.write(data)
    return data


def main():
    fetch_text(IDF_URL, os.path.join(OUT_DIR, "E-MTAB-15225.idf.txt"))
    sdrf_txt = fetch_text(SDRF_URL, os.path.join(OUT_DIR, "E-MTAB-15225.sdrf.txt"))

    rows = list(csv.reader(io.StringIO(sdrf_txt), delimiter="\t"))
    hdr = rows[0]
    i_src = hdr.index("Source Name")
    i_age = 4
    i_sex = hdr.index("Characteristics[sex]")
    i_run = hdr.index("Comment[ENA_RUN]")
    i_fq = hdr.index("Comment[FASTQ_URI]")
    i_arm = hdr.index("Factor Value[stimulus]")

    samples = {}
    for r in rows[1:]:
        sn = r[i_src].strip()
        fq = r[i_fq].strip().replace("ftp://", "https://")
        if sn not in samples:
            site, rest = sn.split("-")
            pid = f"{site}-{rest[:-1]}"
            vcode = rest[-1]
            samples[sn] = {
                "sample_id": sn,
                "patient_id": pid,
                "site_id": site,
                "visit_code": vcode,
                "week": VISIT_TO_WEEK.get(vcode, -1),
                "arm": r[i_arm].strip(),
                "age": r[i_age].strip(),
                "sex": r[i_sex].strip(),
                "ena_run": r[i_run].strip(),
                "fastq_r1": "",
                "fastq_r2": "",
            }
        if fq.endswith("_1.fastq.gz"):
            samples[sn]["fastq_r1"] = fq
        elif fq.endswith("_2.fastq.gz"):
            samples[sn]["fastq_r2"] = fq

    patient_visits = {}
    for s in samples.values():
        patient_visits.setdefault(s["patient_id"], set()).add(s["visit_code"])

    manifest = []
    for sn in sorted(samples.keys()):
        s = samples[sn]
        s["n_patient_visits"] = len(patient_visits[s["patient_id"]])
        s["has_full_3_visits"] = 1 if s["n_patient_visits"] == 3 else 0
        manifest.append(s)

    csv_path = os.path.join(OUT_DIR, "emtab15225_tractiss_manifest.csv")
    with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(manifest[0].keys()))
        w.writeheader()
        w.writerows(manifest)

    full3 = [m for m in manifest if m["has_full_3_visits"] == 1]
    summary = {
        "total_samples": len(manifest),
        "total_patients": len(patient_visits),
        "full_3_visit_samples": len(full3),
        "full_3_visit_patients": len(set(m["patient_id"] for m in full3)),
        "full_3_visit_rtx_patients": len(set(m["patient_id"] for m in full3 if m["arm"] == "RTX")),
        "full_3_visit_placebo_patients": len(set(m["patient_id"] for m in full3 if m["arm"] == "Placebo")),
        "estimated_gb_per_sample_paired": 7.7,
        "estimated_gb_full_50_samples": 385.0,
        "estimated_gb_full3_27_samples": 208.0,
    }
    with open(os.path.join(BASE_DIR, "results", "emtab15225_manifest_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
