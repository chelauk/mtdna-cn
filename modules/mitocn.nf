process MITOCN {

    tag "${sample}"

    cpus 1
    memory '4 GB'
    time '1h'

    container params.container

    input:
    tuple val(sample), path(cram), path(crai)
    tuple path(fasta), path(fai)
    val mitocn_commit
    val region
    val reference_build
    val mt_contig

    output:
    tuple val(sample),
        path("${sample}.mitoCN.txt"),
        emit: result

    tuple val(sample),
        path("${sample}.mitoCN.provenance.txt"),
        emit: provenance

    path "versions.yml", emit: versions

    script:
    """
    set -euo pipefail

    unset PYTHONPATH

    MITOCN_DIR=/opt/mitoCN
    WORK_DIR=\$(pwd)

    # Verify upstream software identity
    actual_commit=\$(git \
        -c safe.directory=/opt/mitoCN \
        -C "\$MITOCN_DIR" rev-parse HEAD)

    if [[ "\$actual_commit" != "${mitocn_commit}" ]]; then
        echo "Unexpected mitoCN Git commit" >&2
        exit 1
    fi

    # Stage inputs with predictable names
    mkdir inputs results

    ln -s "\$WORK_DIR/${cram}" \
        "inputs/${sample}.cram"

    ln -s "\$WORK_DIR/${crai}" \
        "inputs/${sample}.cram.crai"

    ln -s "\$WORK_DIR/${fasta}" \
        inputs/reference.fa

    ln -s "\$WORK_DIR/${fai}" \
        inputs/reference.fa.fai

    # Run the published implementation
    bash "\$MITOCN_DIR/mitoCN.sh" \
        -d "\$MITOCN_DIR" \
        -k "${region}" \
        -m "${mt_contig}" \
        -v "${reference_build}" \
        -f "\$WORK_DIR/inputs/${sample}.cram" \
        -a "\$WORK_DIR/inputs/reference.fa" \
        -o "\$WORK_DIR/results"

    # Validate expected output
    RESULT="results/${sample}/${sample}_${region}.mitoCN.txt"

    test -s "\$RESULT"

    cp "\$RESULT" "${sample}.mitoCN.txt"

    # Record software versions
    MOSDEPTH_VERSION=\$(mosdepth --version 2>&1)
    R_VERSION=\$(Rscript --version 2>&1)

    cat > versions.yml <<-END_VERSIONS
    "${task.process}":
        mitoCN: "\$actual_commit"
        mosdepth: "\$MOSDEPTH_VERSION"
        R: "\$R_VERSION"
    END_VERSIONS

    # Record analysis provenance
    cat > "${sample}.mitoCN.provenance.txt" <<-END_PROVENANCE
    sample=${sample}
    cram=${cram}
    crai=${crai}
    fasta=${fasta}
    fai=${fai}
    mitocn_commit=\$actual_commit
    container=${task.container}
    region=${region}
    reference_build=${reference_build}
    mitochondrial_contig=${mt_contig}
    mosdepth=\$MOSDEPTH_VERSION
    R=\$R_VERSION
    minimum_mapq=30
    exclusion_flags=3844
    duplicate_inclusive_flags=2820
    fast_mode=true
    END_PROVENANCE
    """
}
