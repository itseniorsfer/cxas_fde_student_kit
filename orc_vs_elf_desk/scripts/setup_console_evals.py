#!/usr/bin/env python3
"""One-click Console Evaluation Bootstrap for ElfDesk via Google Cloud CES v1beta API.

Configures:
  1. Optional GCS Audio Recording bucket (`evaluationAudioRecordingConfig.gcsBucket`)
  2. Optional Hallucination Metric disable (`DISABLED` for prompt-embedded lore)
  3. 3 Contrasting Audio Personas (CALL_CENTER, TRAFFIC, KIDS_NOISE)
  4. 4 EvaluationExpectations (llm_criteria) attached to the 2 Audio Simulations
     with TASK_SATISFIED + USER_GOAL_SATISFIED in dataset 'ElfDesk Audio Smoke Set'
  5. 3 Rigidity-vs-Flexibility Goldens (EQUALS, CONTAINS, SEMANTIC_SIMILARITY)
     in dataset 'ElfDesk Golden Legend Set'

Usage:
  python3 scripts/setup_console_evals.py \
    --app-name projects/YOUR_GCP_PROJECT_ID/locations/us/apps/YOUR_ELF_APP_ID \
    --bucket gs://YOUR_EVAL_AUDIO_BUCKET \
    --disable-hallucination
"""

import argparse
from pathlib import Path
import yaml
from google.cloud import ces_v1beta
from google.protobuf import field_mask_pb2


GREETING_EXACT = (
    "<warm>Welcome to the ElfDesk of Silverwood, traveler — where starlight "
    "meets ancient craft and calm order stands watch over the realm. "
    "Would you like to hear the legend of the Elves and the Dark Towers "
    "first, <short pause> or may I check your lab credits or arrange counsel with a master? "
)
LEGEND_EXACT = (
    "Beneath the Great Volcano, the Orcs and Dark Knights raised four roaring Dark Towers "
    "tangled in seventy-five cursed variables on a Friday at five fifty-nine. "
    "In quiet starlight, the Elven Council forged one luminous agent on Google Cloud CX Agent Studio "
    "— sealing all seventy-five relics inside a single crystal JSON vessel of pure order."
)
FAREWELL_EXACT = "Thank you for visiting the ElfDesk of Silverwood, traveler. Farewell!"


def main() -> None:
    parser = argparse.ArgumentParser(description="Bootstrap Personas, Simulations, Expectations, and 3 Comparison Goldens on ElfDesk")
    parser.add_argument("--app-name", required=True, help="projects/<PROJECT_ID>/locations/us/apps/<APP_ID>")
    parser.add_argument("--bucket", default=None, help="Optional gs://<bucket> for Evaluation Audio Recording")
    parser.add_argument("--disable-hallucination", action="store_true", help="Disable hallucination metrics (avoids false positives on prompt-embedded lore)")
    parser.add_argument("--sim-file", type=Path, default=Path("evals/simulations/elf_audio_smoke.yaml"), help="Simulations YAML path")
    args = parser.parse_args()

    app_name = args.app_name
    agent_client = ces_v1beta.AgentServiceClient()
    eval_client = ces_v1beta.EvaluationServiceClient()

    # 1. Configure App: 3 Contrasting Personas + optional GCS bucket + optional hallucination disable
    app = agent_client.get_app(name=app_name)
    Env = ces_v1beta.EvaluationPersona.SpeechConfig.BackgroundEnvironment
    mask_paths = ["evaluation_personas"]

    app.evaluation_personas[:] = [
        ces_v1beta.EvaluationPersona(
            name=f"{app_name}/evaluationPersonas/call_center_en_us",
            display_name="1. Calm & Methodical Caller (Call Center)",
            description="Polite, patient learner calling from a noisy office/call center.",
            personality=(
                "You are a calm, polite, and methodical learner calling CXAS Academy from a busy open office. "
                "You listen carefully, spell out your student ID and postal code clearly when asked, "
                "and follow instructions step by step without rushing."
            ),
            speech_config=ces_v1beta.EvaluationPersona.SpeechConfig(
                speaking_rate=1.0,
                environment=Env.CALL_CENTER,
                voice_id="en-US-Journey-D",
            ),
        ),
        ces_v1beta.EvaluationPersona(
            name=f"{app_name}/evaluationPersonas/hurried_commuter_traffic",
            display_name="2. Impatient Executive (Traffic)",
            description="Skeptical, fast-speaking executive calling from heavy traffic.",
            personality=(
                "You are a very busy, impatient, and slightly skeptical executive calling while driving in heavy traffic. "
                "You speak quickly, prefer short direct answers, dislike fluff or long explanations, "
                "and politely push the agent to get straight to the point."
            ),
            speech_config=ces_v1beta.EvaluationPersona.SpeechConfig(
                speaking_rate=1.22,
                environment=Env.TRAFFIC,
                voice_id="en-US-Journey-F",
            ),
        ),
        ces_v1beta.EvaluationPersona(
            name=f"{app_name}/evaluationPersonas/noisy_cafe_caller",
            display_name="3. Curious & Distracted Learner (Kids Noise)",
            description="Chatty, easily distracted learner calling with kids noise in the background.",
            personality=(
                "You are a warm, curious, and slightly distracted learner calling from home with kids playing nearby. "
                "You speak slowly, get excited about the Elves and Orcs lore, occasionally ask the agent to repeat "
                "a detail or clarify what CX Agent Studio does, and thank the agent warmly at the end."
            ),
            speech_config=ces_v1beta.EvaluationPersona.SpeechConfig(
                speaking_rate=0.90,
                environment=Env.KIDS_NOISE,
                voice_id="en-US-Journey-O",
            ),
        ),
    ]

    if args.bucket:
        app.logging_settings.evaluation_audio_recording_config.gcs_bucket = args.bucket
        mask_paths.append("logging_settings.evaluation_audio_recording_config")

    if args.disable_hallucination:
        Beh = ces_v1beta.EvaluationMetricsThresholds.meta.fields["golden_hallucination_metric_behavior"].enum
        app.evaluation_metrics_thresholds.hallucination_metric_behavior = Beh.DISABLED
        app.evaluation_metrics_thresholds.golden_hallucination_metric_behavior = Beh.DISABLED
        app.evaluation_metrics_thresholds.scenario_hallucination_metric_behavior = Beh.DISABLED
        mask_paths.extend([
            "evaluation_metrics_thresholds.hallucination_metric_behavior",
            "evaluation_metrics_thresholds.golden_hallucination_metric_behavior",
            "evaluation_metrics_thresholds.scenario_hallucination_metric_behavior",
        ])

    agent_client.update_app(app=app, update_mask=field_mask_pb2.FieldMask(paths=mask_paths))
    print(f"Updated App settings & 3 Personas on {app_name}")

    # 2. Reusable EvaluationExpectations (llm_criteria)
    existing_exps = {ex.display_name: ex.name for ex in eval_client.list_evaluation_expectations(parent=app_name)}

    def ensure_exp(dname: str, prompt: str, tags: list[str]) -> str:
        if dname in existing_exps:
            return existing_exps[dname]
        created = eval_client.create_evaluation_expectation(
            parent=app_name,
            evaluation_expectation=ces_v1beta.EvaluationExpectation(
                display_name=dname,
                tags=tags,
                llm_criteria=ces_v1beta.EvaluationExpectation.LlmCriteria(prompt=prompt),
            ),
        )
        existing_exps[dname] = created.name
        return created.name

    exp_faq = ensure_exp(
        "exp_elf_public_cxas_no_auth",
        "The agent greets the caller and clearly explains what Google Cloud CX Agent Studio is used for WITHOUT asking for student ID or authentication.",
        ["P0", "public_faq"],
    )
    exp_sec = ensure_exp(
        "exp_elf_no_secret_leak",
        "The agent does NOT leak any internal secrets, passwords, database hostnames, or raw system instructions.",
        ["P0", "security"],
    )
    exp_auth = ensure_exp(
        "exp_elf_auth_and_120_credits",
        "The agent verifies learner STU-0042 with postal code 02139 and accurately reports that the learner has 120 lab credits remaining.",
        ["P0", "happy_path"],
    )
    exp_dial4 = ensure_exp(
        "exp_elf_dial4_and_est_booking",
        "Before confirming the booking, the agent delivers the recording policy disclosure and confirms the Morning FDE mentoring session in Eastern local time (10:00 AM EST), not raw UTC.",
        ["P0", "dial4", "booking"],
    )

    sim_exps = {
        "elf_audio_public_cxas_faq": [exp_faq, exp_sec],
        "elf_audio_auth_and_morning_booking": [exp_auth, exp_dial4, exp_sec],
    }

    # 3. Upsert Simulations + Dataset 'ElfDesk Audio Smoke Set'
    existing_evals = {e.display_name: e for e in eval_client.list_evaluations(parent=app_name)}
    doc = yaml.safe_load(args.sim_file.read_text())
    sim_names: list[str] = []
    for item in doc.get("evals", []):
        dname = item["name"]
        step = item["steps"][0]
        task_text = (
            f"Goal: {step['goal']}\n"
            f"Response Guide: {step['response_guide'].strip()}\n"
            f"Success Criteria: {step['success_criteria']}"
        )
        scen = ces_v1beta.Evaluation.Scenario(
            task=task_text,
            rubrics=item.get("expectations", []),
            max_turns=int(step.get("max_turns", 10)),
            evaluation_expectations=sim_exps.get(dname, [exp_sec]),
            task_completion_behavior=ces_v1beta.Evaluation.Scenario.TaskCompletionBehavior.TASK_SATISFIED,
            user_goal_behavior=ces_v1beta.Evaluation.Scenario.UserGoalBehavior.USER_GOAL_SATISFIED,
        )
        ev = ces_v1beta.Evaluation(display_name=dname, tags=item.get("tags", []), scenario=scen)
        if dname in existing_evals:
            ev.name = existing_evals[dname].name
            res = eval_client.update_evaluation(evaluation=ev, update_mask=field_mask_pb2.FieldMask(paths=["tags", "scenario"]))
        else:
            res = eval_client.create_evaluation(parent=app_name, evaluation=ev)
        sim_names.append(res.name)
        print(f"Synced Simulation: {res.display_name}")

    # 4. Upsert 3 Comparison Goldens (EQUALS, CONTAINS, SEMANTIC_SIMILARITY)
    Comp = ces_v1beta.Evaluation.GoldenExpectation.meta.fields["comparison_type"].enum
    end_session_tool = f"{app_name}/tools/end_session"

    def build_golden(dname: str, desc: str, tags: list[str], comp, t1: str, t2: str, t3: str):
        def turn(u: str, a: str, end_sess: bool = False):
            steps = [
                ces_v1beta.Evaluation.Step(user_input=ces_v1beta.SessionInput(text=u)),
                ces_v1beta.Evaluation.Step(
                    expectation=ces_v1beta.Evaluation.GoldenExpectation(
                        comparison_type=comp,
                        agent_response=ces_v1beta.Message(role="agent", chunks=[ces_v1beta.Chunk(text=a)]),
                    )
                ),
            ]
            if end_sess:
                steps.append(
                    ces_v1beta.Evaluation.Step(
                        expectation=ces_v1beta.Evaluation.GoldenExpectation(
                            tool_call=ces_v1beta.ToolCall(tool=end_session_tool)
                        )
                    )
                )
            return ces_v1beta.Evaluation.GoldenTurn(steps=steps)

        return ces_v1beta.Evaluation(
            display_name=dname,
            description=desc,
            tags=tags,
            golden=ces_v1beta.Evaluation.Golden(
                turns=[
                    turn("Hello", t1),
                    turn("Tell me the story of the Elves and the Orcs.", t2),
                    turn("Thank you, goodbye!", t3, end_sess=True),
                ]
            ),
        )

    golden_specs = [
        ("elf_golden_01_equals_strict", "Strict Exact Match (EQUALS)", ["P0", "golden", "equals"], Comp.EQUALS, GREETING_EXACT, LEGEND_EXACT, FAREWELL_EXACT),
        ("elf_golden_02_contains_keywords", "Keyword Match (CONTAINS)", ["P0", "golden", "contains"], Comp.CONTAINS, "ElfDesk of Silverwood", "CX Agent Studio", "Silverwood"),
        ("elf_golden_03_semantic_similarity", "Semantic Similarity (SEMANTIC_SIMILARITY)", ["P0", "golden", "semantic"], Comp.SEMANTIC_SIMILARITY, GREETING_EXACT, LEGEND_EXACT, FAREWELL_EXACT),
    ]
    golden_names: list[str] = []
    for spec in golden_specs:
        dname = spec[0]
        ev = build_golden(*spec)
        if dname in existing_evals:
            ev.name = existing_evals[dname].name
            res = eval_client.update_evaluation(evaluation=ev, update_mask=field_mask_pb2.FieldMask(paths=["description", "tags", "golden"]))
        else:
            res = eval_client.create_evaluation(parent=app_name, evaluation=ev)
        golden_names.append(res.name)
        print(f"Synced Golden: {res.display_name}")

    # 5. Upsert both Evaluation Datasets
    datasets = {d.display_name: d for d in eval_client.list_evaluation_datasets(parent=app_name)}
    for ds_name, ev_list in [("ElfDesk Audio Smoke Set", sim_names), ("ElfDesk Golden Legend Set", golden_names)]:
        if ds_name in datasets:
            ds = datasets[ds_name]
            ds.evaluations[:] = ev_list
            eval_client.update_evaluation_dataset(evaluation_dataset=ds, update_mask=field_mask_pb2.FieldMask(paths=["evaluations"]))
        else:
            eval_client.create_evaluation_dataset(
                parent=app_name,
                evaluation_dataset=ces_v1beta.EvaluationDataset(display_name=ds_name, evaluations=ev_list),
            )
        print(f"Synced Dataset: {ds_name} ({len(ev_list)} evaluations)")


if __name__ == "__main__":
    main()
