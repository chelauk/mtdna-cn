process MOSDEPTH {

    tag "${sample}"

    cpus 4
    memory '8 GB'
    time '1h'

    container 'https://depot.galaxyproject.org/singularity/mosdepth:0.3.10--h4e814b3_1'

    input:
    tuple val(sample), path(cram), path(crai)
    tuple path(fasta), path(fai)
    val mapq
    val exclude_flags
    val fast_mode

    output:
    tuple val(sample), path("${sample}.mosdepth.summary.txt"), emit: summary
    tuple val(sample), path("${sample}.mosdepth.global.dist.txt"), emit: distribution
    tuple val(sample), path("${sample}.mosdepth.command.txt"), emit: command
    path "versions.yml", emit: versions

    script:
    def fast_arg = fast_mode ? '--fast-mode' : ''

    """
    cat > ${sample}.mosdepth.command.txt <<'END_COMMAND'
    mosdepth \\
        --threads ${task.cpus} \\
        --fasta ${fasta} \\
        --mapq ${mapq} \\
        --flag ${exclude_flags} \\
        --no-per-base \\
        ${fast_arg} \\
        ${sample} \\
        ${cram}
    END_COMMAND

    bash ${sample}.mosdepth.command.txt

    cat <<-END_VERSIONS > versions.yml
    "${task.process}":
        mosdepth: \$(mosdepth --version 2>&1 | sed 's/^.*mosdepth //; s/ .*\$//')
    END_VERSIONS
    """
}
