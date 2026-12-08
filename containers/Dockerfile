FROM ghcr.io/prefix-dev/pixi:0.78.0

USER root

LABEL org.opencontainers.image.title="mtdna-cn"
LABEL org.opencontainers.image.description="Mitochondrial DNA copy number estimation using mitoCN"
LABEL org.opencontainers.image.source="https://github.com/chelauk/mtdna-cn"

ARG MITOCN_COMMIT=9a8e5990f6db5cb466c22de29ebb4ce6e3457b70

LABEL org.opencontainers.image.mitocn.revision=$MITOCN_COMMIT

# Install system utilities
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        git \
        ca-certificates \
        procps \
        gzip \
        time && \
    rm -rf /var/lib/apt/lists/*

# Install locked software environment
WORKDIR /opt/mitocn-env

COPY pixi.toml pixi.lock ./

RUN pixi install --locked

# Install pinned upstream mitoCN
RUN git clone https://github.com/bahlolab/mitoCN.git \
        /opt/mitoCN && \
    git -C /opt/mitoCN checkout --detach "$MITOCN_COMMIT" && \
    test "$(git -C /opt/mitoCN rev-parse HEAD)" = "$MITOCN_COMMIT"

# Make installed tools directly available to Nextflow
ENV PATH="/opt/mitocn-env/.pixi/envs/default/bin:${PATH}"

# Verify software installation
RUN mosdepth --version && \
    Rscript --version && \
    python --version && \
    test -s /opt/mitoCN/mitoCN.sh && \
    test -s /opt/mitoCN/mtDNA_CN.R && \
    test -s /opt/mitoCN/hg38/chrM/k500.bed

WORKDIR /tmp

ENTRYPOINT []
CMD ["/bin/bash"]
