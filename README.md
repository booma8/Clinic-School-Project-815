# Self Clinic AI

A non-agentic Streamlit prototype that uses a free local Ollama model to provide safety-focused educational symptom guidance. It does not diagnose and does not replace professional medical care.

## Architecture

1. Streamlit gathers symptom details through text fields, selectors, a severity slider, an optional temperature field, warning-sign selection, and an optional CSV uploader.
2. Deterministic emergency rules screen the input before any model call.
3. Ollama runs `gemma3:4b` locally and returns a structured JSON result.
4. The app validates the result before displaying it.
5. A rule-based fallback keeps the demonstration functional if Ollama is unavailable.

## Setup on Windows

### Install Ollama and the model

Install Ollama, then run:

```powershell
ollama pull gemma3:4b
ollama list
```

### Create the Python environment

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
```

If PowerShell blocks activation:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### Start the app

```powershell
py -m streamlit run app.py
```

No paid API key is required. Ollama must remain running locally for AI-generated responses.

## Suggested test input

- Age group: 18-64
- Symptoms: `I have had a sore throat, chills, and a mild cough since yesterday.`
- Duration: 1-3 days
- Severity: 4
- Temperature: 100.2 F

## Safety note

This is a student demonstration. It provides educational information only and must not be used as a substitute for a medical professional or emergency services.
