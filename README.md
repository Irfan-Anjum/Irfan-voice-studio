# Irfan Voice Studio

A Streamlit-based multilingual, real-time voice assistant with hands-free conversation, speech recognition, spoken responses, interruption support, voice settings, and a dark interface.

## Features

- OpenAI or Anthropic API-key sign-in, plus a limited guest mode.
- Multilingual speech recognition and replies, including English, Urdu, Punjabi, Spanish, Russian, Hindi, Arabic, French, and German.
- Voice playback and configurable voice settings.
- Interruptible conversations, microphone controls, and optional wake-word mode.
- Noise suppression, echo cancellation, and automatic gain control options.
- Browser-based interface built with Streamlit.

## Requirements

- Python 3.10 or newer (use a currently supported Python release).
- Google Chrome or Microsoft Edge for browser speech recognition and microphone access.
- An OpenAI or Anthropic API key for AI conversation mode. Guest mode provides basic functionality.

## Run locally

```bash
# Create and activate a virtual environment
python -m venv .venv

# Windows PowerShell
.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate

# Install dependencies
python -m pip install -r requirements.txt

# Start the app
streamlit run app.py
```

Open the local URL printed by Streamlit, normally `http://localhost:8501`.

## API key and security

- Do not commit API keys, `.env` files, Streamlit secrets, passwords, or tokens.
- The app accepts an API key at sign-in. The key is used in the active Streamlit session and is passed to the browser voice component so it can make requests to the selected provider.
- Treat the browser session and the computer running it as trusted. Do not enter a personal API key into a public/shared deployment or a deployment operated by someone you do not trust.
- Keep API usage and billing limits enabled with your API provider.
- If a key has ever been committed to a public repository, revoke it and create a replacement. Removing it from the latest commit is not enough.

## Notes

- Microphone and speech-recognition behavior depends on browser support and permissions.
- API-provider availability, model access, and charges are controlled by the provider and your account.
- This repository contains the application source and UI assets; it does not include API credentials.

## License

Add a license before permitting reuse or redistribution. Until a license is added, the source remains under the default copyright rules.
