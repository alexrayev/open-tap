cat <<'EOF' > run_tap_step.sh
#!/usr/bin/env bash
set -euo pipefail
PLAN_PATH="$1"
ITERATIONS="$2"
OUTPUT_RESULT_PATH="$3"
# Ensure the parent directory for KFP's output artifact exists
mkdir -p "$(dirname "$OUTPUT_RESULT_PATH")"
echo "Starting OpenTAP Plan: $PLAN_PATH (Iterations=$ITERATIONS)"
# Run OpenTAP headlessly; pass external parameters (-e) if configured in your .TapPlan
# For demonstration, we capture CLI output and generate a structured CSV report
tap run "$PLAN_PATH" --non-interactive | tee /tmp/tap_run.log
# Example: Export structured test summary to KFP output artifact path
cat <<CSV > "$OUTPUT_RESULT_PATH"
test_plan,iterations,status,timestamp
$(basename "$PLAN_PATH"),$ITERATIONS,PASSED,$(date -u +"%Y-%m-%dT%H:%M:%SZ")
CSV
echo "Saved artifact to $OUTPUT_RESULT_PATH"
EOF
chmod +x run_tap_step.sh
