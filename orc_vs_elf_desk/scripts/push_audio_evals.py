#!/usr/bin/env python3
"""Upload YAML simulation evals (evals:) directly to CX Agent Studio Console via CES v1beta API.

Workaround for cxas-scrapi 1.11.0 `cxas push-eval` Milestone REST import (`Field 'source' must be specified`).

Usage:
  python3 scripts/push_audio_evals.py \
    --app-name projects/<PROJECT_ID>/locations/us/apps/<APP_ID> \
    --file evals/simulations/elf_audio_smoke.yaml \
    --dataset-name "ElfDesk Audio Smoke Set"
"""

import argparse
from pathlib import Path
import yaml
from google.cloud import ces_v1beta


def main() -> None:
    parser = argparse.ArgumentParser(description="Upload YAML simulation evaluations to CX Agent Studio Console")
    parser.add_argument("--app-name", required=True, help="Full CES app resource name (projects/.../locations/.../apps/...)")
    parser.add_argument("--file", type=Path, default=Path("evals/simulations/elf_audio_smoke.yaml"), help="Path to simulations YAML")
    parser.add_argument("--dataset-name", default="ElfDesk Audio Smoke Set", help="Evaluation Dataset display name")
    args = parser.parse_args()

    doc = yaml.safe_load(args.file.read_text())
    items = doc.get("evals", [])
    if not items:
        raise SystemExit(f"No 'evals' entries found in {args.file}")

    client = ces_v1beta.EvaluationServiceClient()
    created_names: list[str] = []

    for item in items:
        step = item["steps"][0]
        task_text = (
            f"Goal: {step['goal']}\n"
            f"Response Guide: {step['response_guide'].strip()}\n"
            f"Success Criteria: {step['success_criteria']}"
        )
        ev = ces_v1beta.Evaluation(
            display_name=item["name"],
            description=f"Level 3 Audio Simulation ({', '.join(item.get('tags', []))})",
            tags=item.get("tags", []),
            scenario=ces_v1beta.Evaluation.Scenario(
                task=task_text,
                rubrics=item.get("expectations", []),
                max_turns=int(step.get("max_turns", 10)),
            ),
        )
        created = client.create_evaluation(parent=args.app_name, evaluation=ev)
        created_names.append(created.name)
        print(f"CREATED Evaluation: {created.display_name} -> {created.name}")

    ds = ces_v1beta.EvaluationDataset(
        display_name=args.dataset_name,
        evaluations=created_names,
    )
    created_ds = client.create_evaluation_dataset(parent=args.app_name, evaluation_dataset=ds)
    print(f"CREATED Dataset:    {created_ds.display_name} -> {created_ds.name}")


if __name__ == "__main__":
    main()
