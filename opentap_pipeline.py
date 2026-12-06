import yaml
from kfp import compiler, dsl

DEFAULT_TAP_PLAN_XML = (
    '<?xml version="1.0" encoding="utf-8"?>'
    '<TestPlan type="OpenTap.TestPlan">'
    "<Steps>"
    '<TestStep type="OpenTap.Plugins.BasicSteps.DelayStep" Id="a1b2c3d4-0001-0001-0001-000000000001">'
    "<DelaySecs>1</DelaySecs>"
    "<Name>Smoke Test Delay</Name>"
    "</TestStep>"
    "</Steps>"
    "</TestPlan>"
)


@dsl.container_component
def run_opentap_step(
    tap_plan_xml: str,
    results_dir: dsl.Output[dsl.Artifact],
):
    return dsl.ContainerSpec(
        image="opentap-runner:v1.0",
        command=["/bin/bash", "-c"],
        args=[
            (
                'set -euo pipefail; '
                'mkdir -p /tmp/plans /opt/tap/Results "$1"; '
                'printf "%s\\n" "$0" > /tmp/plans/RuntimePlan.TapPlan; '
                'set +e; '
                '/opt/tap/tap run /tmp/plans/RuntimePlan.TapPlan | tee "$1/tap_stdout.log"; '
                'TAP_EXIT=${PIPESTATUS[0]}; '
                'set -e; '
                'cp -r /opt/tap/Results/* "$1/" 2>/dev/null || true; '
                'exit "$TAP_EXIT"'
            ),
            tap_plan_xml,
            results_dir.path,
        ],
    )


@dsl.component(base_image="python:3.11-slim")
def evaluate_opentap_results(
    results_dir: dsl.Input[dsl.Artifact],
    metrics: dsl.Output[dsl.Metrics],
    csv_table_view: dsl.Output[dsl.HTML],
) -> str:
    import csv
    import glob
    import html
    import os

    csv_files = glob.glob(os.path.join(results_dir.path, "**", "*.csv"), recursive=True)

    pass_count = 0
    fail_count = 0
    html_sections = [
        "<html><head><style>",
        "body { font-family: Arial, sans-serif; margin: 16px; color: #202124; }",
        "table { border-collapse: collapse; width: 100%; margin-bottom: 24px; font-size: 13px; }",
        "th, td { border: 1px solid #dadce0; padding: 8px 10px; text-align: left; }",
        "th { background-color: #1a73e8; color: #ffffff; }",
        "tr:nth-child(even) { background-color: #f8f9fa; }",
        ".pass { color: #137333; font-weight: bold; }",
        ".fail { color: #c5221f; font-weight: bold; }",
        "</style></head><body>",
        "<h2>OpenTAP CSV Results</h2>",
    ]

    if not csv_files:
        html_sections.append(
            "<p><b>No CSV files found in results artifact directory.</b> "
            "Ensure the OpenTAP CSV plugin and Results.xml listener are enabled.</p>"
        )
    else:
        for csv_path in sorted(csv_files):
            filename = os.path.basename(csv_path)
            html_sections.append(f"<h3>File: {html.escape(filename)}</h3>")

            with open(csv_path, mode="r", encoding="utf-8-sig") as f:
                reader = list(csv.reader(f))

            if not reader:
                html_sections.append("<p>(Empty CSV file)</p>")
                continue

            headers = reader[0]
            rows = reader[1:]

            html_sections.append("<table><thead><tr>")
            for h in headers:
                html_sections.append(f"<th>{html.escape(h)}</th>")
            html_sections.append("</tr></thead><tbody>")

            for row in rows:
                html_sections.append("<tr>")
                for cell in row:
                    val = cell.strip()
                    css_class = ""
                    if val.lower() == "pass":
                        pass_count += 1
                        css_class = ' class="pass"'
                    elif val.lower() in ("fail", "error"):
                        fail_count += 1
                        css_class = ' class="fail"'
                    html_sections.append(f"<td{css_class}>{html.escape(val)}</td>")
                html_sections.append("</tr>")

            html_sections.append("</tbody></table>")

    html_sections.append("</body></html>")

    with open(csv_table_view.path, "w", encoding="utf-8") as out_html:
        out_html.write("\n".join(html_sections))

    total = pass_count + fail_count
    pass_rate = (pass_count / total * 100.0) if total > 0 else 0.0
    metrics.log_metric("pass_count", pass_count)
    metrics.log_metric("fail_count", fail_count)
    metrics.log_metric("pass_rate_pct", round(pass_rate, 2))

    return "PASS" if fail_count == 0 else "FAIL"


@dsl.pipeline(
    name="opentap-validation-pipeline",
    description="Runs OpenTAP with dynamic .TapPlan XML and renders CSV results in Kubeflow UI",
)
def opentap_pipeline(
    tap_plan_xml: str = DEFAULT_TAP_PLAN_XML,
):
    tap_task = run_opentap_step(tap_plan_xml=tap_plan_xml)
    eval_task = evaluate_opentap_results(results_dir=tap_task.outputs["results_dir"])
    eval_task.after(tap_task)


if __name__ == "__main__":
    output_yaml = "opentap_validation_pipeline.yaml"
    compiler.Compiler().compile(
        pipeline_func=opentap_pipeline,
        package_path=output_yaml,
    )

    with open(output_yaml, "r", encoding="utf-8") as f:
        docs = list(yaml.safe_load_all(f))
    for doc in docs:
        if isinstance(doc, dict):
            doc.pop("platform_spec", None)
            doc.pop("platforms", None)
    with open(output_yaml, "w", encoding="utf-8") as f:
        yaml.safe_dump_all(docs, f, sort_keys=False)

    print("Wrote:", output_yaml)
