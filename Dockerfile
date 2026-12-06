FROM opentapio/opentap:rc-slim

ENV DEBIAN_FRONTEND=noninteractive

# Install jq for parsing KFP pipeline parameters and metrics
RUN apt-get update && apt-get install -y --no-install-recommends \
    jq \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /opt/tap

# Copy your KFP wrapper script and set up folders
COPY run_tap_step.sh /opt/tap/run_tap_step.sh
RUN chmod +x /opt/tap/run_tap_step.sh \
    && mkdir -p /opt/tap/plans /opt/tap/Results

COPY plans/ /opt/tap/plans/
ENTRYPOINT ["/opt/tap/run_tap_step.sh"]

