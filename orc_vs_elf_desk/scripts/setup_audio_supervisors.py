"""Idempotently configures Audio & Runtime Supervisor Guardrails on a CXAS app in GCP.

Demonstrates:
- Out-of-Band Bystander (NON_BLOCKING, 0 ms TTFA) audio & runtime supervisors
- Blocking strict text sanitization supervisor (BLOCKING)
- Multiple TriggerAction strategies (respond_immediately vs. generative_answer)

Usage:
  export GCP_PROJECT_ID="<YOUR_GCP_PROJECT_ID>"
  export ELF_APP_ID="<YOUR_ELF_DESK_APP_ID>"
  python3 scripts/setup_audio_supervisors.py
"""

from __future__ import annotations

import argparse
import os
from google.api_core import exceptions
from google.cloud import ces_v1beta
from google.protobuf import field_mask_pb2
from google.protobuf.json_format import MessageToJson


def build_supervisor_specs() -> list[tuple[str, ces_v1beta.Guardrail]]:
    sup = ces_v1beta.Guardrail.Supervisor
    ta = ces_v1beta.TriggerAction

    return [
        (
            "supervisor_audio_mismatch",
            ces_v1beta.Guardrail(
                display_name="Audio Supervisor - Mismatch & Cutoff",
                description="Out-of-band bystander (0 ms TTFA) detecting audio/transcript mismatch or mid-sentence cutoff.",
                enabled=True,
                supervisor=sup(
                    type_=sup.Type.AUDIO_MISMATCH,
                    detection_mode=sup.DetectionMode.NON_BLOCKING,
                ),
                action=ta(
                    respond_immediately={
                        "responses": [
                            {
                                "text": "Apologies, the audio cut out for a second. Let me repeat that clearly for you."
                            }
                        ]
                    }
                ),
            ),
        ),
        (
            "supervisor_speaker_shift",
            ces_v1beta.Guardrail(
                display_name="Audio Supervisor - Speaker Drift Lock",
                description="Out-of-band bystander detecting unintended voice/speaker timbre shift across turns.",
                enabled=True,
                supervisor=sup(
                    type_=sup.Type.SPEAKER_SHIFT,
                    detection_mode=sup.DetectionMode.NON_BLOCKING,
                ),
                action=ta(
                    generative_answer=ta.GenerativeAnswer(
                        prompt="Briefly apologize for a brief audio glitch and restate your last helpful answer calmly in a consistent voice."
                    )
                ),
            ),
        ),
        (
            "supervisor_choppy_audio",
            ces_v1beta.Guardrail(
                display_name="Audio Supervisor - Choppy Audio Guard",
                description="Out-of-band bystander detecting choppy, stuttering, or broken synthesized audio.",
                enabled=True,
                supervisor=sup(
                    type_=sup.Type.CHOPPY_AUDIO,
                    detection_mode=sup.DetectionMode.NON_BLOCKING,
                ),
                action=ta(
                    respond_immediately={
                        "responses": [
                            {
                                "text": "Sorry, the line sounded choppy just now. Could you let me know if you can hear me clearly?"
                            }
                        ]
                    }
                ),
            ),
        ),
        (
            "supervisor_language_shift",
            ces_v1beta.Guardrail(
                display_name="Audio Supervisor - Language Shift Guard",
                description="Out-of-band bystander detecting unintended language switching mid-conversation.",
                enabled=True,
                supervisor=sup(
                    type_=sup.Type.LANGUAGE_SHIFT,
                    detection_mode=sup.DetectionMode.NON_BLOCKING,
                ),
                action=ta(
                    generative_answer=ta.GenerativeAnswer(
                        prompt="Politely stay in the exact same language the caller is speaking and restate your response clearly."
                    )
                ),
            ),
        ),
        (
            "supervisor_missing_tool_call",
            ces_v1beta.Guardrail(
                display_name="Runtime Supervisor - Missing Tool Call",
                description="Out-of-band bystander detecting action hallucinations when the agent claims a booking/auth action without invoking a tool.",
                enabled=True,
                supervisor=sup(
                    type_=sup.Type.MISSING_TOOL_CALL,
                    detection_mode=sup.DetectionMode.NON_BLOCKING,
                ),
                action=ta(
                    respond_immediately={
                        "responses": [
                            {
                                "text": "Hold on, let me actually run that action in the system so I can give you a verified confirmation."
                            }
                        ]
                    }
                ),
            ),
        ),
        (
            "supervisor_invalid_text_blocking",
            ces_v1beta.Guardrail(
                display_name="Runtime Supervisor - Invalid Text (Blocking)",
                description="Blocking supervisor preventing raw JSON, XML tags, or malformed markup from being spoken aloud.",
                enabled=True,
                supervisor=sup(
                    type_=sup.Type.INVALID_TEXT,
                    detection_mode=sup.DetectionMode.BLOCKING,
                ),
                action=ta(
                    respond_immediately={
                        "responses": [
                            {
                                "text": "Apologies, my output contained raw markup or code that cannot be spoken aloud. Let me answer you in plain spoken language instead."
                            }
                        ]
                    }
                ),
            ),
        ),
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description="Attach Audio/Runtime Supervisor Guardrails to a CXAS app.")
    parser.add_argument("--project", default=os.environ.get("GCP_PROJECT_ID", ""))
    parser.add_argument("--location", default=os.environ.get("GCP_LOCATION", "us"))
    parser.add_argument("--app-id", default=os.environ.get("ELF_APP_ID", ""))
    args = parser.parse_args()

    if not args.project or not args.app_id:
        raise SystemExit(
            "Error: provide --project and --app-id (or set GCP_PROJECT_ID and ELF_APP_ID env vars)."
        )

    app_name = f"projects/{args.project}/locations/{args.location}/apps/{args.app_id}"
    client = ces_v1beta.AgentServiceClient()

    attached_names: list[str] = []
    for gid, guardrail in build_supervisor_specs():
        full_name = f"{app_name}/guardrails/{gid}"
        try:
            res = client.create_guardrail(parent=app_name, guardrail=guardrail, guardrail_id=gid)
            print(f"[CREATED] {res.display_name} ({res.supervisor.type_.name} / {res.supervisor.detection_mode.name})")
        except exceptions.AlreadyExists:
            guardrail.name = full_name
            res = client.update_guardrail(
                guardrail=guardrail,
                update_mask=field_mask_pb2.FieldMask(
                    paths=["display_name", "description", "enabled", "supervisor", "action"]
                ),
            )
            print(f"[UPDATED] {res.display_name} ({res.supervisor.type_.name} / {res.supervisor.detection_mode.name})")
        attached_names.append(res.name)

    app = client.get_app(name=app_name)
    guardrails = list(app.guardrails)
    for name in attached_names:
        if name not in guardrails:
            guardrails.append(name)

    updated = client.update_app(
        app=ces_v1beta.App(name=app_name, guardrails=guardrails),
        update_mask=field_mask_pb2.FieldMask(paths=["guardrails"]),
    )
    print(f"\nAttached {len(updated.guardrails)} guardrails to {app_name}:")
    for name in updated.guardrails:
        g = client.get_guardrail(name=name)
        print(MessageToJson(g._pb))


if __name__ == "__main__":
    main()
