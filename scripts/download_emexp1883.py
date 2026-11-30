import csv
import gzip
import io
import json
import os
import urllib.request

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data", "E-MEXP-1883")
os.makedirs(DATA_DIR, exist_ok=True)

FTP_BASE = "https://ftp.ebi.ac.uk/biostudies/fire/E-MEXP-/883/E-MEXP-1883/Files"
GPL570_URL = "https://ftp.ncbi.nlm.nih.gov/geo/platforms/GPLnnn/GPL570/annot/GPL570.annot.gz"


def download_file(url, dest):
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        return
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        with open(dest, "wb") as f:
            f.write(resp.read())


def main():
    for fname in ["E-MEXP-1883.idf.txt", "E-MEXP-1883.sdrf.txt"]:
        download_file(f"{FTP_BASE}/{fname}", os.path.join(DATA_DIR, fname))

    sdrf_path = os.path.join(DATA_DIR, "E-MEXP-1883.sdrf.txt")
    with open(sdrf_path, "r", encoding="utf-8", errors="replace") as f:
        rows = list(csv.reader(f, delimiter="\t"))

    header = rows[0]
    derived_idx = header.index("Derived Array Data File")
    files_to_get = sorted(set(r[derived_idx].strip() for r in rows[1:] if r[derived_idx].strip()))

    for idx, fname in enumerate(files_to_get, 1):
        dest = os.path.join(DATA_DIR, fname)
        download_file(f"{FTP_BASE}/{fname}", dest)
        print(f"[{idx}/{len(files_to_get)}] {fname} ({os.path.getsize(dest)} bytes)")

    gpl_dest = os.path.join(DATA_DIR, "GPL570.annot.gz")
    download_file(GPL570_URL, gpl_dest)
    print(f"GPL570.annot.gz ({os.path.getsize(gpl_dest)} bytes)")

    sample_stats = []
    for fname in files_to_get:
        vals = []
        with open(os.path.join(DATA_DIR, fname), "r", encoding="utf-8", errors="replace") as f:
            reader = csv.reader(f, delimiter="\t")
            next(reader, None)
            for r in reader:
                if len(r) >= 2:
                    try:
                        vals.append(float(r[1]))
                    except ValueError:
                        pass
        vals.sort()
        n = len(vals)
        sample_stats.append({
            "file": fname,
            "n_probes": n,
            "min": vals[0],
            "p05": vals[int(0.05 * n)],
            "median": vals[n // 2],
            "p95": vals[int(0.95 * n)],
            "max": vals[-1],
            "n_nonpos": sum(1 for v in vals if v <= 0.0),
        })

    out_path = os.path.join(BASE_DIR, "results", "emexp1883_download_qc.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(sample_stats, f, indent=2)

    print("QC summary (first 5 samples):")
    for s in sample_stats[:5]:
        print(s)
    print(f"Total samples downloaded: {len(sample_stats)}")
    print(f"Any non-positive values: {sum(s['n_nonpos'] for s in sample_stats)}")


if __name__ == "__main__":
    main()
