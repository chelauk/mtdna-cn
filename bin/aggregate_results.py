#!/usr/bin/env python3

import argparse
import csv
import json
import math
import statistics
from pathlib import Path


FIELDS = [
    "region",
    "Np",
    "mt",
    "var.mt",
    "mt.dup",
    "var.mt.dup",
    "chrX",
    "chrY",
]

SUFFIX = ".mitoCN.txt"


def read_samplesheet(path):
    with open(path) as handle:
        reader = csv.DictReader(handle)
        samples = [row["sample"] for row in reader]

    if not samples or any(not s for s in samples):
        raise ValueError("Empty or invalid sample sheet")

    if len(samples) != len(set(samples)):
        raise ValueError("Duplicate sample identifiers")

    return samples


def read_result(path, expected_region):
    with open(path) as handle:
        reader = csv.DictReader(handle, delimiter="\t")

        if reader.fieldnames != FIELDS:
            raise ValueError(f"Unexpected columns: {path}")

        rows = list(reader)

    if len(rows) != 1:
        raise ValueError(f"Expected one result row: {path}")

    row = rows[0]

    if row["region"] != expected_region:
        raise ValueError(f"Unexpected region: {path}")

    for field in FIELDS[1:]:
        value = float(row[field])

        if not math.isfinite(value) or value < 0:
            raise ValueError(
                f"Invalid {field} in {path}: {value}"
            )

        row[field] = value

    if row["Np"] <= 0 or row["mt"] <= 0:
        raise ValueError(f"Non-positive coverage or CN: {path}")

    return row


def write_tsv(path, rows):
    with open(path, "w") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=list(rows[0]),
            delimiter="\t",
        )
        writer.writeheader()
        writer.writerows(rows)


def describe(values):
    return {
        "n": len(values),
        "mean": round(statistics.mean(values), 8),
        "median": round(statistics.median(values), 8),
        "sd": round(statistics.stdev(values), 8)
            if len(values) > 1 else None,
        "min": round(min(values), 8),
        "max": round(max(values), 8),
    }

def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("--samplesheet", required=True, type=Path)
    parser.add_argument("--region", default="k500")
    parser.add_argument("--results", nargs="+", required=True, type=Path)
    parser.add_argument("--outdir", required=True, type=Path)

    args = parser.parse_args()

    expected_samples = read_samplesheet(args.samplesheet)

    results = {}

    for path in args.results:
        if not path.name.endswith(SUFFIX):
            raise ValueError(f"Unexpected filename: {path}")

        sample = path.name.removesuffix(SUFFIX)

        if sample in results:
            raise ValueError(f"Duplicate result: {sample}")

        results[sample] = read_result(path, args.region)

    missing = set(expected_samples) - set(results)
    unexpected = set(results) - set(expected_samples)

    if missing or unexpected:
        raise ValueError(
            f"Missing samples: {sorted(missing)}; "
            f"Unexpected samples: {sorted(unexpected)}"
        )

    cohort = [
        {"sample": sample, **results[sample]}
        for sample in sorted(expected_samples)
    ]

    qc = []

    for row in cohort:
        duplicate_effect = (
            100 * (row["mt.dup"] / row["mt"] - 1)
        )

        flags = []

        if row["mt.dup"] < row["mt"]:
            flags.append("DUP_INCLUSIVE_LOWER")

        qc.append({
            "sample": row["sample"],
            "autosomal_depth": row["Np"],
            "mtdna_cn": row["mt"],
            "mtdna_cn_dup": row["mt.dup"],
            "duplicate_effect_pct": round(duplicate_effect, 4),
            "model_standard_error": round(
                math.sqrt(row["var.mt"]), 4
            ),
            "chrX": row["chrX"],
            "chrY": row["chrY"],
            "qc_status": ";".join(flags) if flags else "PASS",
        })

    summary = {
        "method": "mitoCN",
        "region": args.region,
        "primary_estimator": "mt",
        "expected_samples": len(expected_samples),
        "observed_samples": len(cohort),
        "qc_pass": sum(r["qc_status"] == "PASS" for r in qc),
        "qc_flagged": sum(r["qc_status"] != "PASS" for r in qc),
        "mtdna_cn": describe([r["mt"] for r in cohort]),
        "mtdna_cn_dup": describe([r["mt.dup"] for r in cohort]),
        "autosomal_depth": describe([r["Np"] for r in cohort]),
        "duplicate_effect_pct": describe(
            [r["duplicate_effect_pct"] for r in qc]
        ),
    }

    args.outdir.mkdir(parents=True, exist_ok=True)

    write_tsv(args.outdir / "mitocn_cohort.tsv", cohort)
    write_tsv(args.outdir / "mitocn_qc.tsv", qc)

    with open(args.outdir / "mitocn_summary.json", "w") as handle:
        json.dump(summary, handle, indent=2, allow_nan=False)
        handle.write("\n")

    print(f"Successfully aggregated {len(cohort)} samples")


if __name__ == "__main__":
    main()
