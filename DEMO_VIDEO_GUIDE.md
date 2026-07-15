# 30-Second Demo Video Recording Guide

## Before recording

1. Start Ollama and confirm the model is installed:

```powershell
ollama list
```

2. In the project folder, start Streamlit:

```powershell
py -m streamlit run app.py
```

3. Keep the browser window large enough to show both the input form and result panel.
4. Make sure the sidebar shows **Ollama server: Connected** and lists `gemma3:4b`.

## Recommended 30-second recording sequence

**0-5 seconds:** Show the Streamlit page title and briefly point to the sidebar proving Ollama is connected.

**5-15 seconds:** Enter or show this sample input:

- Age group: `18-64`
- Symptoms: `I have had a sore throat, chills, and a mild cough since yesterday.`
- Duration: `1-3 days`
- Severity: `4`
- Temperature: `100.2 F`

**15-20 seconds:** Click **Analyze symptoms**.

**20-28 seconds:** Show the dynamically generated urgency level, summary, possible explanations, and recommended steps. Scroll slightly if needed.

**28-30 seconds:** Show the line stating which backend was used, such as `Backend used: Local Ollama model: gemma3:4b`.

## Optional narration

> This is Self Clinic AI. The Streamlit interface collects symptom details and sends them to a free local Ollama model. The backend returns structured educational guidance, an urgency level, and recommended next steps. Emergency screening runs before the model, and the app clearly states that the result is not a diagnosis.

## Recording tips

- Use Windows Snipping Tool screen recording, OBS Studio, or another screen recorder.
- Record only the application window; avoid showing personal files or notifications.
- Do not enter real private medical information. Use the sample data above.
- Keep the result visible long enough for the grader to read it.
- Save the clip as MP4 unless the submission instructions specify another format.
