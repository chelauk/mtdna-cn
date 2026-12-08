nextflow.enable.dsl = 2

include { MITOCN } from './modules/mitocn'
include { AGGREGATE_RESULTS } from './modules/aggregate_results'

workflow {

    // Validate required parameters
    for (param in ['input', 'fasta', 'fai',
                   'container', 'outdir']) {
        if (!params[param]) {
            error "Missing required parameter: --${param}"
        }
    }

    // Validate the entire samplesheet before submitting tasks
    samples_ch = Channel
        .fromPath(params.input, checkIfExists: true)
        .splitCsv(header: true)
        .toList()
        .map { rows ->

            if (rows.isEmpty()) {
                error "Samplesheet contains no samples: ${params.input}"
            }

            def seen = new HashSet()
            def validated = []

            rows.each { row ->

                if (!row.sample || !row.cram || !row.crai) {
                    error "Invalid samplesheet row: ${row}"
                }

                if (!(row.sample ==~ /[A-Za-z0-9_-]+/)) {
                    error "Invalid sample identifier: ${row.sample}"
                }

                if (!seen.add(row.sample)) {
                    error "Duplicate sample identifier: ${row.sample}"
                }

                validated.add(
                    tuple(
                        row.sample,
                        file(row.cram, checkIfExists: true),
                        file(row.crai, checkIfExists: true)
                    )
                )
            }

            log.info "Samplesheet validated: ${validated.size()} samples"

            return validated
        }
        .flatMap { rows -> rows }

    // Shared reference inputs
    reference_ch = Channel.value(
        tuple(
            file(params.fasta, checkIfExists: true),
            file(params.fai, checkIfExists: true)
        )
    )

    // Run mitoCN
    MITOCN(
        samples_ch,
        reference_ch,
        params.mitocn_commit,
        params.region,
        params.reference_build,
        params.mt_contig
    )

    // Collect individual sample results
    cohort_results_ch = MITOCN.out.result
        .map { sample, result -> result }
        .collect()

    // Aggregate and validate cohort results
    AGGREGATE_RESULTS(
        Channel.value(
            file(params.input, checkIfExists: true)
        ),
        cohort_results_ch,
        params.region,
        Channel.value(
            file(
                "${projectDir}/bin/aggregate_results.py",
                checkIfExists: true
            )
        )
    )
}
