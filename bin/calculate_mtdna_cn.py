#!/usr/bin/env python3

"""Estimate mitochondrial DNA copy number from mosdepth summaries."""

import argparse
import csv
from pathlib import Path


AUTOSOMES = {f"chr{i}" for i in range(1, 23)}
MITOCHONDRIAL = "chrM"
EXPECTED_MT_LENGTH = 16569


def calculate_mtdna_cn(summary_path):

    required = AUTOSOMES | {MITOCHONDRIAL}
    coverage = {}

    with open(summary_path) as handle:

        reader = csv.DictReader(handle, delimiter="\t")

        required_columns = {"chrom", "length", "bases"}

        if not required_columns.issubset(reader.fieldnames or []):
            raise ValueError("Missing required mosdepth columns")

        for row in reader:

            chrom = row["chrom"]

            if chrom not in required:
                continue

            if chrom in coverage:
                raise ValueError(f"Duplicate chromosome: {chrom}")

            length = int(row["length"])
            bases = int(row["bases"])

            if length <= 0 or bases < 0:
                raise ValueError(f"Invalid coverage data: {chrom}")

            coverage[chrom] = {
                "length": length,
                "bases": bases,
            }

    missing = required - set(coverage)

    if missing:
        raise ValueError(
            f"Missing chromosomes: {', '.join(sorted(missing))}"
        )

    auto_length = sum(
        coverage[chrom]["length"] for chrom in AUTOSOMES
    )

    auto_bases = sum(
        coverage[chrom]["bases"] for chrom in AUTOSOMES
    )

    mt_length = coverage[MITOCHONDRIAL]["length"]
    mt_bases = coverage[MITOCHONDRIAL]["bases"]

    if mt_length != EXPECTED_MT_LENGTH:
        raise ValueError(
            f"Unexpected mitochondrial length: {mt_length}"
        )

    if auto_bases == 0:
        raise ValueError("Zero autosomal coverage")

    auto_depth = auto_bases / auto_length
    mt_depth = mt_bases / mt_length

    mt_cn = 2 * mt_depth / auto_depth

    return {
        "autosome_count": len(AUTOSOMES),
        "autosomal_length": auto_length,
        "autosomal_bases": auto_bases,
        "autosomal_depth": auto_depth,
        "mitochondrial_length": mt_length,
        "mitochondrial_bases": mt_bases,
        "mitochondrial_depth": mt_depth,
        "mtdna_copy_number": mt_cn,
        "qc_status": (
            "PASS" if mt_bases > 0 else "ZERO_MT_COVERAGE"
        ),
    }


def main():

    parser = argparse.ArgumentParser(
        description="Estimate mitochondrial DNA copy number"
    )

    parser.add_argument("--sample", required=True)
    parser.add_argument("--summary", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)

    args = parser.parse_args()

    metrics = calculate_mtdna_cn(args.summary)

    result = {
        "sample": args.sample,
        **metrics,
    }

    with args.output.open("w") as handle:

        writer = csv.DictWriter(
            handle,
            fieldnames=list(result),
            delimiter="\t",
            lineterminator="\n",
        )

        writer.writeheader()
        writer.writerow(result)

    print(
        f"{args.sample}: "
        f"mtDNA copy number = "
        f"{metrics['mtdna_copy_number']:.3f}"
    )


if __name__ == "__main__":
    main()
