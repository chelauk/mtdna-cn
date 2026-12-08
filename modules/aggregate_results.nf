process AGGREGATE_RESULTS {

    tag "cohort"

    cpus 1
    memory '2 GB'
    time '15m'

    container params.container

    input:
    path samplesheet
    path results
    val region
    path aggregation_script

    output:
    path "mitocn_cohort.tsv", emit: cohort
    path "mitocn_qc.tsv", emit: qc
    path "mitocn_summary.json", emit: summary
    path "aggregation.versions.yml", emit: versions

    script:
    """
    set -euo pipefail

    unset PYTHONPATH

    python3 "${aggregation_script}" \
        --samplesheet "${samplesheet}" \
        --region "${region}" \
        --results ${results.join(' ')} \
        --outdir .

    cat > aggregation.versions.yml <<-END_VERSIONS
    "${task.process}":
        python: "\$(python3 --version 2>&1)"
    END_VERSIONS
    """
}
