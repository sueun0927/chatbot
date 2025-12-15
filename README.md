# 💬 Chatbot template

A simple Streamlit app that shows how to build a chatbot using OpenAI's GPT-3.5.

[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://chatbot-template.streamlit.app/)

### How to run it on your own machine

1. Install the requirements

   ```
   $ pip install -r requirements.txt
   ```

2. Run the app

   ```
   $ streamlit run streamlit_app.py
   ```

Notes
 - Add your OpenAI API key to `.streamlit/secrets.toml` with the key `OPENAI_API_KEY`. Example:

```toml
# .streamlit/secrets.toml
OPENAI_API_KEY="sk-REPLACE_WITH_YOUR_KEY"
```

- Or set an environment variable `OPENAI_API_KEY` before running the app:

```bash
export OPENAI_API_KEY="sk-..."
streamlit run streamlit_app.py
```

- The app uses `gpt-4o-mini` via the official OpenAI Python client. You can adjust response `temperature` and `max_tokens` from the sidebar.

- **Security:** Never commit your actual API key to the repository. Keep it in `.streamlit/secrets.toml` (ignored by Streamlit) or use environment variables.

Validation helper
 - A small script to validate the assistant JSON parsing logic is provided at `scripts/validate_parsing.py`.
    Run it with:

```bash
python scripts/validate_parsing.py
```
 It prints whether the sample assistant output is parsed correctly and shows parsed fields.
