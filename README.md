# Final Project — Personalized Agent with Long-Term Memory

From the course root:

```bash
pip install -r requirements.txt
docker compose up -d
```

Copy `.env.example` to `.env` and add your Groq API key.

Run:

```bash
uvicorn project.main:app --reload
```

Open `http://127.0.0.1:8000`.

Recommended demo:
1. `My name is Alex and I prefer Python for backend development.`
2. `Which language should I use for my next API?`
3. `I now prefer Go for new backend services.`
4. `Which language do I currently prefer?`
5. Show memory inspection and deletion from the UI.
