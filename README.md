# AeroSpeak — Streamlit demo deployment

This repository contains a Streamlit app (`app.py`) for an English-speaking mentor demo.

Quick steps to deploy on Streamlit Community Cloud:

1. Push this repository to GitHub.
2. Go to https://share.streamlit.io and log in with your GitHub account.
3. Click **New app**, choose the repository and branch, and set the main file to `app.py`.
4. Add any required secrets (API keys) in the Streamlit Cloud "Secrets" settings.

Notes:

- Keep `openai-whisper` commented in `requirements.txt` — local Whisper requires large models and extra system deps (ffmpeg) and is not recommended on Streamlit Cloud.
- If you require GPU inference or heavy models, deploy to a cloud VM or managed service instead.

If you want, I can create a GitHub Actions workflow to auto-deploy or help push this repo to GitHub.
