"""Self Clinic AI

A safety-focused Streamlit prototype that uses a free local Ollama model.
The application provides educational guidance only and never claims to diagnose.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

import pandas as pd
import requests
import streamlit as st


# -----------------------------
# Application configuration
# -----------------------------
st.set_page_config(page_title="Self Clinic AI", page_icon="🩺", layout="wide")

OLLAMA_BASE_URL = "http://localhost:11434"
DEFAULT_MODEL = "gemma3:4b"


# -----------------------------
# Intake model
# -----------------------------
@dataclass
class Intake:
    """All information collected from the Streamlit form."""

    age_group: str
    symptoms: str
    duration: str
    severity: int
    temperature_f: float | None
    selected_red_flags: list[str]
    medical_history: str
    medications: str


# -----------------------------
# Deterministic emergency screening
# -----------------------------
RED_FLAG_OPTIONS = [
    "Severe trouble breathing",
    "Chest pain or pressure",
    "Fainting, confusion, or difficult to wake",
    "Possible stroke signs",
    "Severe allergic reaction or face/throat swelling",
    "Uncontrolled bleeding",
    "Seizure",
    "Sudden severe headache",
    "Unable to keep fluids down",
]

RED_FLAG_PATTERNS: dict[str, list[str]] = {
    "Severe trouble breathing": [
        r"\b(can'?t|cannot|unable to) breathe\b",
        r"\bsevere shortness of breath\b",
        r"\bblue lips\b",
    ],
    "Chest pain or pressure": [r"\bchest pain\b", r"\bchest pressure\b"],
    "Fainting, confusion, or difficult to wake": [
        r"\bfaint(ed|ing)?\b",
        r"\bunconscious\b",
        r"\bconfus(ed|ion)\b",
        r"\bdifficult to wake\b",
    ],
    "Possible stroke signs": [
        r"\bface droop\w*\b",
        r"\barm weakness\b",
        r"\bslurred speech\b",
    ],
    "Severe allergic reaction or face/throat swelling": [
        r"\bthroat swelling\b",
        r"\bface swelling\b",
        r"\banaphylaxis\b",
    ],
    "Uncontrolled bleeding": [r"\buncontrolled bleeding\b", r"\bwon'?t stop bleeding\b"],
    "Seizure": [r"\bseizure\b", r"\bconvuls\w*\b"],
}


# -----------------------------
# Prompt template and output schema
# -----------------------------
SYSTEM_PROMPT = """
You are the reasoning component of a student prototype named Self Clinic AI.

Provide cautious educational symptom guidance only. Do not diagnose, claim certainty,
prescribe medication, or provide medication dosages. Use phrases such as "could be
consistent with" or "one possibility is." Prefer common explanations and avoid rare,
frightening conditions unless the supplied information strongly supports them.

Classify urgency as exactly one of: Emergency, Urgent, Soon, Routine, or Self-care.
Recommend professional care when symptoms are severe, worsening, persistent, or
concerning. The limitations field must clearly say the output is educational and not a
diagnosis. Return no more than three possible explanations.
""".strip()

RESULT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "urgency": {
            "type": "string",
            "enum": ["Emergency", "Urgent", "Soon", "Routine", "Self-care"],
        },
        "possible_explanations": {
            "type": "array",
            "maxItems": 3,
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "why_it_might_fit": {"type": "string"},
                    "confidence": {"type": "string", "enum": ["low", "moderate"]},
                },
                "required": ["name", "why_it_might_fit", "confidence"],
            },
        },
        "recommended_steps": {"type": "array", "items": {"type": "string"}},
        "when_to_seek_help": {"type": "array", "items": {"type": "string"}},
        "limitations": {"type": "string"},
    },
    "required": [
        "summary",
        "urgency",
        "possible_explanations",
        "recommended_steps",
        "when_to_seek_help",
        "limitations",
    ],
}


def ollama_is_running() -> bool:
    """Return True when the local Ollama server responds."""
    try:
        return requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=3).ok
    except requests.RequestException:
        return False


def get_installed_models() -> list[str]:
    """Read the local model names currently available in Ollama."""
    try:
        response = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=5)
        response.raise_for_status()
        return [model["name"] for model in response.json().get("models", [])]
    except (requests.RequestException, KeyError, ValueError, TypeError):
        return []


def detect_red_flags(symptoms: str, selected_flags: list[str]) -> list[str]:
    """Combine manually selected warning signs with phrase-based screening."""
    found = list(selected_flags)
    lowered = symptoms.lower()

    for label, patterns in RED_FLAG_PATTERNS.items():
        if any(re.search(pattern, lowered) for pattern in patterns) and label not in found:
            found.append(label)
    return found


def emergency_response(flags: list[str]) -> dict[str, Any]:
    """Create a deterministic response when an emergency warning sign is present."""
    return {
        "summary": "One or more emergency warning signs were reported.",
        "urgency": "Emergency",
        "possible_explanations": [],
        "recommended_steps": [
            "Contact emergency services now or ask a trusted adult to help.",
            "Do not depend on this application for emergency care.",
        ],
        "when_to_seek_help": flags,
        "limitations": "This is educational information, not a diagnosis.",
    }


def rule_based_fallback(intake: Intake) -> dict[str, Any]:
    """Provide a safe response if Ollama is unavailable or fails."""
    text = intake.symptoms.lower()
    possibilities: list[dict[str, str]] = []
    steps = [
        "Rest, drink fluids if safe, and monitor how the symptoms change.",
        "Record new symptoms and anything that makes them better or worse.",
    ]

    if any(term in text for term in ["cough", "sore throat", "congestion", "chills", "fever"]):
        possibilities.append(
            {
                "name": "A common respiratory illness",
                "why_it_might_fit": "Cough, throat discomfort, congestion, chills, and fever can occur with common respiratory illnesses.",
                "confidence": "low",
            }
        )

    if any(term in text for term in ["nausea", "vomit", "diarrhea", "stomach", "abdominal"]):
        possibilities.append(
            {
                "name": "A gastrointestinal illness or irritation",
                "why_it_might_fit": "Digestive symptoms can occur with several common short-term gastrointestinal problems.",
                "confidence": "low",
            }
        )

    if any(term in text for term in ["headache", "fatigue", "tired", "dizzy"]):
        possibilities.append(
            {
                "name": "A nonspecific cause such as dehydration, poor sleep, stress, or a minor illness",
                "why_it_might_fit": "Headache, fatigue, and dizziness have many possible causes and require additional context.",
                "confidence": "low",
            }
        )

    if not possibilities:
        possibilities.append(
            {
                "name": "A symptom pattern requiring more information",
                "why_it_might_fit": "The current description is not specific enough for a useful educational match.",
                "confidence": "low",
            }
        )

    urgency = "Self-care"
    if intake.severity >= 8:
        urgency = "Urgent"
        steps.insert(0, "Because the reported severity is high, seek same-day medical advice.")
    elif intake.severity >= 5 or intake.duration in {"4-7 days", "More than 1 week"}:
        urgency = "Soon"
        steps.insert(0, "Consider contacting a clinician soon, especially if symptoms continue.")

    if intake.temperature_f is not None and intake.temperature_f >= 103.0:
        urgency = "Urgent"
        steps.insert(0, "A high temperature was reported; contact a clinician promptly.")

    return {
        "summary": "The symptoms may fit more than one common explanation. More information or a clinician's evaluation may be needed.",
        "urgency": urgency,
        "possible_explanations": possibilities[:3],
        "recommended_steps": list(dict.fromkeys(steps)),
        "when_to_seek_help": [
            "Symptoms become severe or rapidly worsen.",
            "Trouble breathing, chest pain, confusion, fainting, or another emergency warning sign develops.",
        ],
        "limitations": "This is educational information, not a diagnosis.",
    }


def build_user_prompt(intake: Intake) -> str:
    """Convert the form values into a compact structured prompt."""
    payload = {
        "age_group": intake.age_group,
        "symptoms": intake.symptoms,
        "duration": intake.duration,
        "severity_1_to_10": intake.severity,
        "temperature_f": intake.temperature_f,
        "medical_history": intake.medical_history or "Not provided",
        "medications": intake.medications or "Not provided",
    }
    return "Review this symptom intake and return the required structured result:\n" + json.dumps(payload, indent=2)


def call_ollama(intake: Intake, model: str) -> dict[str, Any]:
    """Send the intake to the selected local Ollama model."""
    response = requests.post(
        f"{OLLAMA_BASE_URL}/api/chat",
        json={
            "model": model,
            "stream": False,
            "format": RESULT_SCHEMA,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": build_user_prompt(intake)},
            ],
            "options": {"temperature": 0.2},
        },
        timeout=180,
    )
    response.raise_for_status()
    result = json.loads(response.json()["message"]["content"])
    validate_result(result)
    return result


def validate_result(result: dict[str, Any]) -> None:
    """Reject incomplete or malformed model output before displaying it."""
    required = set(RESULT_SCHEMA["required"])
    missing = required.difference(result)
    if missing:
        raise ValueError(f"Model output is missing fields: {sorted(missing)}")

    valid_urgencies = {"Emergency", "Urgent", "Soon", "Routine", "Self-care"}
    if result["urgency"] not in valid_urgencies:
        raise ValueError("The model returned an invalid urgency classification.")


def analyze_intake(intake: Intake, use_ai: bool, model: str) -> tuple[dict[str, Any], str]:
    """Run safety screening first, then local AI, then fallback if necessary."""
    flags = detect_red_flags(intake.symptoms, intake.selected_red_flags)
    if flags:
        return emergency_response(flags), "Deterministic emergency safety rules"

    if use_ai and model:
        try:
            return call_ollama(intake, model), f"Local Ollama model: {model}"
        except Exception as exc:  # Display a safe fallback instead of crashing the UI.
            st.warning(f"The local AI request failed. The built-in fallback was used: {exc}")

    return rule_based_fallback(intake), "Built-in rule-based fallback"


# -----------------------------
# Streamlit interface
# -----------------------------
st.title("🩺 Self Clinic AI")
st.caption("Free local-AI prototype - educational guidance, not a diagnosis")

running = ollama_is_running()
models = get_installed_models() if running else []

with st.sidebar:
    st.header("Local AI status")
    st.write(f"Ollama server: {'Connected' if running else 'Not detected'}")
    st.write(f"Installed models: {len(models)}")

    if models:
        default_index = models.index(DEFAULT_MODEL) if DEFAULT_MODEL in models else 0
        selected_model = st.selectbox("Local model", models, index=default_index)
    else:
        selected_model = ""
        st.code("ollama pull gemma3:4b", language="powershell")

    use_ai = st.toggle("Use local Ollama AI", value=bool(models), disabled=not bool(models))

with st.expander("Important safety notice", expanded=True):
    st.warning(
        "This student prototype does not replace a doctor. For severe or rapidly "
        "worsening symptoms, contact emergency services or a trusted adult."
    )

input_column, result_column = st.columns([1.1, 0.9])

with input_column:
    st.subheader("Symptom intake")
    age_group = st.selectbox("Age group", ["Under 13", "13-17", "18-64", "65 or older"])
    symptoms = st.text_area(
        "Describe the symptoms",
        height=150,
        placeholder="Example: I have had a sore throat, chills, and a mild cough since yesterday.",
    )
    duration = st.selectbox(
        "How long have the symptoms been present?",
        ["Less than 24 hours", "1-3 days", "4-7 days", "More than 1 week"],
    )
    severity = st.slider("Overall severity", min_value=1, max_value=10, value=3)

    has_temperature = st.checkbox("I measured a temperature")
    temperature_f = None
    if has_temperature:
        temperature_f = st.number_input(
            "Temperature (degrees F)", min_value=90.0, max_value=110.0, value=98.6, step=0.1
        )

    selected_red_flags = st.multiselect("Emergency warning signs", RED_FLAG_OPTIONS)

    with st.expander("Optional background information"):
        medical_history = st.text_area("Relevant medical history")
        medications = st.text_area("Current medications")

    uploaded_file = st.file_uploader("Optional: upload a mock intake CSV", type=["csv"])
    if uploaded_file is not None:
        try:
            uploaded_df = pd.read_csv(uploaded_file)
            st.success(f"Loaded {len(uploaded_df)} mock intake record(s).")
            st.dataframe(uploaded_df, use_container_width=True)
        except Exception as exc:
            st.error(f"Could not read the CSV: {exc}")

    analyze_clicked = st.button("Analyze symptoms", type="primary", use_container_width=True)

with result_column:
    st.subheader("Educational result")

    if analyze_clicked:
        if not symptoms.strip():
            st.error("Enter a symptom description before analyzing.")
        else:
            intake = Intake(
                age_group=age_group,
                symptoms=symptoms.strip(),
                duration=duration,
                severity=severity,
                temperature_f=temperature_f,
                selected_red_flags=selected_red_flags,
                medical_history=medical_history.strip(),
                medications=medications.strip(),
            )

            with st.spinner("Running the local analysis..."):
                result, backend = analyze_intake(intake, use_ai, selected_model)

            urgency = result["urgency"]
            if urgency == "Emergency":
                st.error(f"Urgency: {urgency}")
            elif urgency in {"Urgent", "Soon"}:
                st.warning(f"Urgency: {urgency}")
            else:
                st.success(f"Urgency: {urgency}")

            st.write(result["summary"])

            if result["possible_explanations"]:
                st.markdown("#### Possible educational explanations")
                for explanation in result["possible_explanations"]:
                    with st.expander(explanation["name"]):
                        st.write(explanation["why_it_might_fit"])
                        st.caption(f"Confidence: {explanation['confidence']}")

            st.markdown("#### Recommended next steps")
            for step in result["recommended_steps"]:
                st.write(f"- {step}")

            st.markdown("#### Seek help if")
            for sign in result["when_to_seek_help"]:
                st.write(f"- {sign}")

            st.info(result["limitations"])
            st.caption(f"Backend used: {backend}")

            with st.expander("View structured backend output"):
                st.json(result)
    else:
        st.info("Complete the form and select **Analyze symptoms**.")
