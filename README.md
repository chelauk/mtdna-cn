# mtdna-cn

A containerised Nextflow DSL2 workflow for estimating mitochondrial DNA copy number (mtDNA-CN) from whole-genome sequencing data using the published mitoCN method.

## Overview

The workflow estimates mitochondrial DNA copy number from aligned sequencing reads using the mitoCN implementation developed by the Bahlo laboratory.

It provides:

- Parallel processing of individual samples.
- Containerised and version-pinned software dependencies.
- Sample sheet validation before computational task submission.
- Individual sample results and software provenance.
- Cohort-level aggregation and quality-control summaries.
- Support for local and SLURM execution.
- Nextflow caching and execution resumption.

## Scientific methodology

The workflow uses the original [mitoCN implementation](https://github.com/bahlolab/mitoCN).

Reference publication:

Wang et al. (2024). *npj Parkinson's Disease*.  
https://doi.org/10.1038/s41531-024-00831-x

The method estimates mitochondrial DNA copy number using selected mitochondrial and autosomal genomic regions while accounting for GC-content-related coverage bias.

The default implementation uses the following parameters:

| Parameter | Value |
|---|---|
| Reference build | hg38 |
| Region set | k500 |
| Mitochondrial contig | chrM |
| Minimum mapping quality | 30 |
| Primary read exclusion flags | 3844 |
| Duplicate-inclusive exclusion flags | 2820 |
| Mosdepth fast mode | Enabled |

The primary estimate excludes reads marked as duplicates. A secondary, duplicate-inclusive estimate is retained for comparison.

## Requirements

The workflow has been developed and tested using:

| Software | Version |
|---|---|
| Nextflow | 25.10.3 |
| Singularity | 3.8.5 |
| Mosdepth | 0.3.7 |
| R | 4.3.3 |
| Python | 3.10.19 |

Mosdepth, R, Python and mitoCN are provided by the container and do not require separate installation on the host.

## Installation

Clone the workflow repository and select the release:

```bash
git clone https://github.com/chelauk/mtdna-cn.git
cd mtdna-cn
git checkout v0.2.0
```

Access to the repository is required.

## Container

The container is built using a locked Pixi environment and an automated GitHub Actions workflow.

Acquire the validated container using Singularity:

```bash
singularity pull mtdna-cn.sif \
    docker://ghcr.io/chelauk/mtdna-cn:sha-1bb72a22181974e09d47dbe962759d733f10ec4b
```

The container includes the following pinned upstream mitoCN revision:

```text
9a8e5990f6db5cb466c22de29ebb4ce6e3457b70
```

Container build files and dependency specifications are available in the `containers/` directory.

For reproducible analyses, record the SHA256 checksum of the acquired SIF image and avoid replacing an existing validated image.

## Input data

The workflow requires:

- Coordinate-sorted CRAM files.
- Corresponding CRAI index files.
- A compatible reference genome FASTA.
- A reference FASTA index.
- A CSV sample sheet.

The supplied reference genome must be compatible with both the aligned CRAM files and the selected mitoCN genomic regions.

### Sample sheet

The sample sheet must contain three columns:

```csv
sample,cram,crai
sample01,/data/sample01.cram,/data/sample01.cram.crai
sample02,/data/sample02.cram,/data/sample02.cram.crai
```

Sample identifiers must be unique and may contain letters, numbers, underscores and hyphens.

Empty sample sheets, duplicate identifiers, invalid identifiers and missing input paths are rejected during input validation.

## Configuration

Create a YAML parameter file, for example `params.yaml`:

```yaml
input: "/data/samplesheet.csv"

fasta: "/references/genome.fa"
fai: "/references/genome.fa.fai"

container: "/containers/mtdna-cn.sif"

region: "k500"
reference_build: "hg38"
mt_contig: "chrM"

outdir: "/results/mtdna-cn"
```

The default upstream mitoCN Git revision is defined in `nextflow.config`.

## Usage

### Local execution

```bash
nextflow run main.nf \
    -profile local,singularity \
    -params-file params.yaml
```

### SLURM execution

```bash
nextflow run main.nf \
    -profile slurm,singularity \
    -params-file params.yaml
```

The supplied SLURM profile uses a queue named `cpuq`. Adapt the queue and resource configuration to the local computing environment.

### Execution reports

```bash
nextflow run main.nf \
    -profile slurm,singularity \
    -params-file params.yaml \
    -work-dir /scratch/mtdna-cn/work \
    -with-trace trace.tsv \
    -with-report report.html \
    -with-timeline timeline.html \
    -with-dag dag.html
```

### Resume an execution

Add `-resume` to the original execution command to reuse eligible cached tasks.

Preserve the Nextflow cache and working directory to support execution resumption.

## Output files

The workflow produces the following output structure:

```text
results/
├── mitocn/
│   ├── sample01.mitoCN.txt
│   ├── sample01.mitoCN.provenance.txt
│   ├── sample02.mitoCN.txt
│   └── sample02.mitoCN.provenance.txt
└── cohort/
    ├── mitocn_cohort.tsv
    ├── mitocn_qc.tsv
    ├── mitocn_summary.json
    └── aggregation.versions.yml
```

### Individual sample results

The individual mitoCN output preserves the original upstream output fields.

| Field | Description |
|---|---|
| region | Selected genomic region set |
| Np | Estimated nuclear sequencing depth |
| mt | Primary mitochondrial copy-number estimate |
| var.mt | Estimated variance of the primary estimate |
| mt.dup | Duplicate-inclusive copy-number estimate |
| var.mt.dup | Estimated variance of the duplicate-inclusive estimate |
| chrX | Chromosome X copy-number estimate |
| chrY | Chromosome Y copy-number estimate |

Each sample is accompanied by a provenance record containing software identity, input filenames, container path and analysis parameters.

### Cohort results

| File | Description |
|---|---|
| `mitocn_cohort.tsv` | Combined individual sample estimates |
| `mitocn_qc.tsv` | Sample-level quality-control metrics |
| `mitocn_summary.json` | Cohort-level descriptive statistics |
| `aggregation.versions.yml` | Aggregation software version |

The aggregation script validates the completeness and structure of individual sample results.

Descriptive statistics in the JSON summary are rounded to eight decimal places to minimise insignificant floating-point differences between execution environments. Individual sample estimates are not modified.

## Computational resources

The default resource configuration is:

| Process | CPUs | Memory | Time limit |
|---|---:|---:|---:|
| MITOCN | 1 | 4 GB | 1 hour |
| AGGREGATE_RESULTS | 1 | 2 GB | 15 minutes |

The MITOCN process is limited to 20 concurrent tasks.

Resource requirements and execution times may vary depending on sequencing depth, storage performance and computing infrastructure.

## Validation

The workflow has been tested using approximately 30× human whole-genome sequencing data.

Validation included:

- Eleven individual sample comparisons against standalone mitoCN execution.
- Container software version verification.
- SHA256 verification of 15 upstream source and reference resource files.
- Byte-for-byte comparison of individual sample results between Pixi-based and containerised execution.
- Reproducibility of cohort-level TSV outputs.
- Reproducibility of rounded JSON summary statistics.
- Rejection of empty sample sheets and duplicate identifiers.
- Successful Nextflow execution resumption without submitting additional computational tasks.

The containerised implementation reproduced the individual sample estimates obtained using the original standalone implementation.

These tests establish computational reproducibility for the evaluated samples, rather than independent biological validation of the published method.

## Reproducibility and provenance

The workflow uses:

- A pinned upstream mitoCN Git revision.
- A locked software dependency environment.
- Automated container builds.
- Version-specific container identifiers.
- Per-sample analysis provenance.
- Nextflow execution records.

The container image checksum, workflow revision, parameter files, input manifests and execution reports should be preserved for each production analysis.

## Limitations

- The workflow has primarily been tested with human GRCh38 whole-genome sequencing data and the k500 region set.
- Reference compatibility must be established before processing new datasets.
- Bulk sequencing estimates represent aggregate mitochondrial DNA copy number across the sampled cell population.
- Estimates may be influenced by sample composition, sequencing characteristics and alignment quality.
- The workflow does not perform mitochondrial variant calling or heteroplasmy estimation.
- Quality-control flags are computational checks and should not be interpreted as clinical classifications.

## Citation

When using this workflow, cite the original mitoCN publication and record the version of this workflow used for the analysis.

## Acknowledgements

This workflow wraps the original mitoCN software developed by the Bahlo laboratory.

It uses Nextflow, Singularity, Mosdepth, R, Python and Pixi.
