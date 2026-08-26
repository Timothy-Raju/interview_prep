# AeroSpeak

AeroSpeak is a Streamlit English-speaking mentor. Practice realistic conversations or structured mock interviews, speak your answers, and receive feedback on grammar, vocabulary, clarity, and professional communication.

## Features

- Conversation practice for coffee chats, restaurants, travel, directions, interviews, and custom topics
- Beginner, intermediate, and advanced difficulty levels
- Structured mock interviews for HR/behavioral, technical, and management rounds
- Question-by-question feedback and a final interview report
- Browser speech recognition for live transcription
- Browser speech synthesis for the mentor's questions and adjustable voice pace and pitch
- Optional local OpenAI Whisper transcription fallback
- Local Ollama, Google Gemini, or Groq as the language-model provider
- Conversation history written to `conversation_log.txt`

## Requirements

- Python 3.11, as specified in `runtime.txt`
- A modern browser with microphone permission for the Browser Web Speech API
- One of the following language-model options:
  - Ollama running locally with a downloaded chat model
  - A Google AI Studio Gemini API key
  - A Groq API key

The default provider is local Ollama. Install Ollama from [ollama.com](https://ollama.com/), start it, and download a model, for example:

```text
ollama pull gemma2:2b
```

## Run Locally

Create and activate a virtual environment, then install the dependencies:

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS/Linux
source .venv/bin/activate
pip install -r requirements.txt
```

Start the app:

```bash
streamlit run app.py
```

Open the local URL printed by Streamlit, usually `http://localhost:8501`.

In the sidebar, choose a model provider, configure the topic and difficulty, select a speech-to-text mode, and use **Restart & Clear Session** to reset the current practice session.

## Language Models

### Local Ollama

Start Ollama before launching a session. AeroSpeak checks `http://localhost:11434` and lists the models available locally. If Ollama is unavailable, the app uses built-in opening questions and feedback fallbacks, but live AI evaluation is unavailable.

### Gemini

Select **Gemini API (Cloud - Fast/Free)** and paste a Google AI Studio key into the sidebar. The app queries the available Gemini models and selects a compatible Flash model.

### Groq

Select **Groq API (Cloud - Ultra Fast)**, paste a Groq key into the sidebar, and choose one of the supported Groq models.

API keys are entered at runtime and are not stored in this repository.

## Optional Whisper Fallback

The default speech mode is the browser Web Speech API. Local Whisper is optional because it requires larger downloads and system audio dependencies. To enable it, install the commented packages in `requirements.txt` and make sure `ffmpeg` is available on your system:

```bash
pip install openai-whisper soundfile
```

Then select **Local OpenAI Whisper (Offline Fallback)** in the sidebar and choose a model size. `tiny.en` is fastest; `base.en` is the default balance of speed and accuracy; `small.en` is more accurate but slower.

## Streamlit Community Cloud

1. Push the repository to GitHub.
2. Create a new app at [share.streamlit.io](https://share.streamlit.io/).
3. Select the repository and branch, and set the main file to `app.py`.
4. Deploy with the dependencies in `requirements.txt` and Python 3.11 from `runtime.txt`.

For cloud deployment, use Gemini or Groq because a local Ollama process is not available inside Streamlit Community Cloud. Keep Whisper disabled unless the deployment environment has the required model storage and `ffmpeg` support.

## Project Files

- `app.py`: Streamlit application, provider integrations, session state, interview logic, and logging
- `speech_component/index.html`: Embedded browser speech-recognition and speech-synthesis component
- `requirements.txt`: Python dependencies
- `runtime.txt`: Python runtime version
- `conversation_log.txt`: Appended local conversation log generated during use
