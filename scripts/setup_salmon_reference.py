import csv
import gzip
import os
import re
import subprocess

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF_DIR = os.path.join(BASE_DIR, "reference")
os.makedirs(REF_DIR, exist_ok=True)

CDNA_URL = "https://ftp.ensembl.org/pub/release-113/fasta/homo_sapiens/cdna/Homo_sapiens.GRCh38.cdna.all.fa.gz"
CDNA_GZ = os.path.join(REF_DIR, "Homo_sapiens.GRCh38.cdna.all.fa.gz")
TX2GENE_TSV = os.path.join(REF_DIR, "tx2gene_grch38_r113.tsv")
INDEX_DIR = os.path.join(REF_DIR, "salmon_grch38_index")


def main():
    if not os.path.exists(CDNA_GZ) or os.path.getsize(CDNA_GZ) < 70_000_000:
        print("Downloading Ensembl GRCh38 r113 cDNA...")
        subprocess.run(["curl.exe", "-fSL", "--retry", "3", "-o", CDNA_GZ, CDNA_URL], check=True)
    print(f"cDNA ready: {os.path.getsize(CDNA_GZ)} bytes")

    if not os.path.exists(TX2GENE_TSV) or os.path.getsize(TX2GENE_TSV) == 0:
        print("Generating tx2gene_grch38_r113.tsv...")
        sym_re = re.compile(r"gene_symbol:(\S+)")
        gid_re = re.compile(r"gene:(\S+)")
        n_tx = 0
        n_sym = 0
        with gzip.open(CDNA_GZ, "rt", encoding="utf-8", errors="replace") as fin, open(TX2GENE_TSV, "w", newline="", encoding="utf-8") as fout:
            writer = csv.writer(fout, delimiter="\t")
            writer.writerow(["transcript_id", "gene_id", "gene_symbol"])
            for line in fin:
                if line.startswith(">"):
                    n_tx += 1
                    tid = line[1:].split()[0].strip()
                    m_gid = gid_re.search(line)
                    m_sym = sym_re.search(line)
                    gid = m_gid.group(1) if m_gid else ""
                    sym = m_sym.group(1).upper() if m_sym else ""
                    if sym:
                        n_sym += 1
                    writer.writerow([tid, gid, sym])
        print(f"tx2gene generated: {n_tx} transcripts, {n_sym} with gene_symbol")

    version_json = os.path.join(INDEX_DIR, "versionInfo.json")
    if not os.path.exists(version_json):
        print("Building Salmon index in Docker (10 threads)...")
        cmd = [
            "docker", "run", "--rm",
            "-v", f"{BASE_DIR}:/work",
            "combinelab/salmon:latest",
            "index",
            "-t", "/work/reference/Homo_sapiens.GRCh38.cdna.all.fa.gz",
            "-i", "/work/reference/salmon_grch38_index",
            "-p", "10",
        ]
        subprocess.run(cmd, check=True)
    print("Salmon index ready:", INDEX_DIR)


if __name__ == "__main__":
    main()
