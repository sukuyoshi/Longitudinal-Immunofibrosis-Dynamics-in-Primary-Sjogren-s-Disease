import concurrent.futures
import csv
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST_CSV = os.path.join(BASE_DIR, "data", "E-MTAB-15225", "emtab15225_tractiss_manifest.csv")
QUANT_DIR = os.path.join(BASE_DIR, "data", "E-MTAB-15225", "salmon_quant")
TMP_DIR = os.path.join(BASE_DIR, "data", "E-MTAB-15225", "tmp_fastq")
TMP_SRA_DIR = os.path.join(BASE_DIR, "data", "E-MTAB-15225", "tmp_sra")
QC_JSON = os.path.join(BASE_DIR, "results", "tractiss_salmon_qc.json")

PILOT_PATIENTS = {"N00319-009", "N00319-004"}


def download_s3_parallel(run_acc, dest_path, workers=6, chunk_mb=16):
    url = f"https://sra-pub-run-odp.s3.amazonaws.com/sra/{run_acc}/{run_acc}"
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        total_size = int(r.headers["Content-Length"])

    chunk_size = chunk_mb * 1024 * 1024
    ranges = []
    start = 0
    while start < total_size:
        end = min(start + chunk_size - 1, total_size - 1)
        ranges.append((start, end))
        start = end + 1

    with open(dest_path, "wb") as f:
        f.truncate(total_size)

    def fetch_part(rng):
        s, e = rng
        for attempt in range(5):
            try:
                rq = urllib.request.Request(url, headers={"Range": f"bytes={s}-{e}", "User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(rq, timeout=90) as resp:
                    data = resp.read()
                if len(data) != (e - s + 1):
                    raise IOError(f"Short read {len(data)} != {e - s + 1}")
                return s, data
            except Exception:
                if attempt == 4:
                    raise
                time.sleep(3 * (attempt + 1))

    t0 = time.time()
    with open(dest_path, "r+b") as f:
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            futures = [ex.submit(fetch_part, r) for r in ranges]
            for fut in concurrent.futures.as_completed(futures):
                offset, blob = fut.result()
                f.seek(offset)
                f.write(blob)
    dt = max(time.time() - t0, 0.1)
    return total_size, dt


def clean_dir(path):
    if os.path.exists(path):
        for nm in os.listdir(path):
            full = os.path.join(path, nm)
            if os.path.isdir(full):
                shutil.rmtree(full, ignore_errors=True)
            else:
                try:
                    os.remove(full)
                except OSError:
                    pass


def run_sample(row, threads=3, cpu_limit="3.5", dl_workers=6):
    sid = row["sample_id"]
    run_acc = row["ena_run"]
    out_dir = os.path.join(QUANT_DIR, sid)
    sf_path = os.path.join(out_dir, "quant.sf")
    meta_path = os.path.join(out_dir, "aux_info", "meta_info.json")
    if os.path.exists(sf_path) and os.path.getsize(sf_path) > 1000 and os.path.exists(meta_path):
        with open(meta_path, "r", encoding="utf-8") as f:
            mi = json.load(f)
        return {
            "sample_id": sid,
            "ena_run": run_acc,
            "patient_id": row["patient_id"],
            "arm": row["arm"],
            "week": int(row["week"]),
            "status": "skipped_existing",
            "num_processed": mi.get("num_processed"),
            "percent_mapped": round(float(mi.get("percent_mapped", 0.0)), 2),
        }

    sra_local = os.path.join(TMP_DIR, f"{run_acc}.sra")
    fq1_local = os.path.join(TMP_DIR, f"{run_acc}_1.fastq")
    fq2_local = os.path.join(TMP_DIR, f"{run_acc}_2.fastq")
    try:
        clean_dir(TMP_DIR)
        clean_dir(TMP_SRA_DIR)
        total_size, dl_sec = download_s3_parallel(run_acc, sra_local, workers=dl_workers, chunk_mb=16)
        print(f"  Downloaded {run_acc}.sra ({total_size/(1024**3):.2f} GB) in {dl_sec:.1f}s ({(total_size/(1024**2))/dl_sec:.1f} MB/s)", flush=True)

        t1 = time.time()
        cmd_dump = [
            "docker", "run", "--rm",
            "--cpus", str(cpu_limit),
            "--cpu-shares", "256",
            "-v", f"{BASE_DIR}:/work",
            "ncbi/sra-tools:latest",
            "fasterq-dump",
            f"/work/data/E-MTAB-15225/tmp_fastq/{run_acc}.sra",
            "--split-files",
            "--skip-technical",
            "--disk-limit", "120G",
            "--disk-limit-tmp", "120G",
            "-e", str(threads),
            "-O", "/work/data/E-MTAB-15225/tmp_fastq",
            "-t", "/work/data/E-MTAB-15225/tmp_sra",
        ]
        subprocess.run(cmd_dump, check=True)
        dump_sec = time.time() - t1
        if os.path.exists(sra_local):
            os.remove(sra_local)
        clean_dir(TMP_SRA_DIR)
        print(f"  fasterq-dump done in {dump_sec:.1f}s", flush=True)

        t2 = time.time()
        cmd_salmon = [
            "docker", "run", "--rm",
            "--cpus", str(cpu_limit),
            "--cpu-shares", "256",
            "-v", f"{BASE_DIR}:/work",
            "combinelab/salmon:latest",
            "quant",
            "-i", "/work/reference/salmon_grch38_index",
            "-l", "A",
            "-1", f"/work/data/E-MTAB-15225/tmp_fastq/{run_acc}_1.fastq",
            "-2", f"/work/data/E-MTAB-15225/tmp_fastq/{run_acc}_2.fastq",
            "-p", str(threads),
            "--gcBias",
            "-o", f"/work/data/E-MTAB-15225/salmon_quant/{sid}",
        ]
        subprocess.run(cmd_salmon, check=True)
        q_sec = time.time() - t2
        with open(meta_path, "r", encoding="utf-8") as f:
            mi = json.load(f)
        return {
            "sample_id": sid,
            "ena_run": run_acc,
            "patient_id": row["patient_id"],
            "arm": row["arm"],
            "week": int(row["week"]),
            "status": "ok",
            "sra_gb": round(total_size / (1024**3), 2),
            "download_sec": round(dl_sec, 1),
            "dump_sec": round(dump_sec, 1),
            "quant_sec": round(q_sec, 1),
            "num_processed": mi.get("num_processed"),
            "percent_mapped": round(float(mi.get("percent_mapped", 0.0)), 2),
        }
    finally:
        for p in (sra_local, fq1_local, fq2_local):
            if os.path.exists(p):
                try:
                    os.remove(p)
                except OSError:
                    pass
        clean_dir(TMP_DIR)
        clean_dir(TMP_SRA_DIR)


def main():
    mode = sys.argv[1] if len(sys.argv) >= 2 else "full3"
    threads = int(sys.argv[2]) if len(sys.argv) >= 3 else 3
    cpu_limit = sys.argv[3] if len(sys.argv) >= 4 else "3.5"
    dl_workers = int(sys.argv[4]) if len(sys.argv) >= 5 else 6
    os.makedirs(QUANT_DIR, exist_ok=True)
    os.makedirs(TMP_DIR, exist_ok=True)
    os.makedirs(TMP_SRA_DIR, exist_ok=True)

    with open(MANIFEST_CSV, "r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    if mode == "smoke1":
        rows = [r for r in rows if r["sample_id"] == "N00319-009A"]
    elif mode == "pilot6":
        rows = [r for r in rows if r["patient_id"] in PILOT_PATIENTS]
    elif mode == "full3":
        rows = [r for r in rows if r["has_full_3_visits"] == "1"]
        rows.sort(key=lambda r: (0 if r["patient_id"] in PILOT_PATIENTS else 1, r["arm"] != "RTX", r["patient_id"], int(r["week"])))
    elif mode == "all":
        pass
    else:
        print(f"Unknown mode: {mode}")
        sys.exit(1)

    print(
        f"Running TRACTISS AWS-S3 + Docker Salmon pipeline: mode={mode}, n_samples={len(rows)}, threads={threads}, cpus={cpu_limit}, dl_workers={dl_workers}",
        flush=True,
    )
    results = []
    for idx, row in enumerate(rows, 1):
        print(f"[{idx}/{len(rows)}] Starting {row['sample_id']} ({row['ena_run']}, {row['arm']} Week {row['week']})...", flush=True)
        try:
            info = run_sample(row, threads=threads, cpu_limit=cpu_limit, dl_workers=dl_workers)
            print(f"[{idx}/{len(rows)}] Done {info['sample_id']}: status={info['status']} mapped={info['percent_mapped']}% reads={info['num_processed']}", flush=True)
        except Exception as exc:
            info = {
                "sample_id": row["sample_id"],
                "ena_run": row["ena_run"],
                "patient_id": row["patient_id"],
                "arm": row["arm"],
                "week": int(row["week"]),
                "status": "error",
                "error": str(exc),
            }
            print(f"[{idx}/{len(rows)}] ERROR {row['sample_id']}: {exc}", flush=True)
        results.append(info)
        with open(QC_JSON, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "mode": mode,
                    "threads": threads,
                    "cpu_limit": cpu_limit,
                    "completed_count": sum(1 for x in results if x["status"] in ("ok", "skipped_existing")),
                    "error_count": sum(1 for x in results if x["status"] == "error"),
                    "total_target": len(rows),
                    "samples": results,
                },
                f,
                indent=2,
            )

    print("Finished mode:", mode, flush=True)


if __name__ == "__main__":
    main()
