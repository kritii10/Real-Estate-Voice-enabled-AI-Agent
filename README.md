# Real Estate Voice Assistant with RAG for Lead Qualification and Property Discovery

Streamlit-based V1 demo for a domain-specific real estate assistant that can:

- capture buyer or renter requirements
- answer FAQ-style property and process questions
- recommend matching listings from local data
- request callbacks or site visits
- save structured lead summaries for agents

## What is included

- Streamlit chat UI
- lead extraction from user text
- speech-to-text with local Whisper via `faster-whisper`
- browser-based TTS playback for assistant responses
- Chroma-backed retrieval over FAQs, policies, and listings
- optional OpenAI-backed answer generation with local fallback rules
- property recommendation engine over CSV listings
- lead completeness tracking and booking validation
- SQLite storage for leads, conversations, and appointments
- premium world-property dashboard with a curated global portfolio, plus search, filters, workflow status, and notes
- premium city price intelligence dashboard with trend analytics, volatility, movers, and stream-ready architecture
- optional voice input hook via `st.audio_input`
- optional Postgres-backed market event pipeline for price intelligence

## Project structure

```text
.
├── .env.example
├── app.py
├── app/
│   ├── core/
│   ├── data/
│   └── services/
├── docs/
│   └── demo_day.md
├── data/
│   ├── faqs.json
│   └── properties.csv
├── pages/
│   ├── 1_Agent_Dashboard.py
│   └── 2_Price_Intelligence.py
├── scripts/
│   └── seed_demo_data.py
└── requirements.txt
```

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
streamlit run app.py
```

To enable the Postgres-backed price event pipeline, set:

```bash
export MARKET_DATABASE_URL="postgresql://user:password@localhost:5432/voice_assistant"
python scripts/init_market_pipeline.py
python scripts/stream_market_events.py
streamlit run app.py
```

To enable LLM answers, set an API key before launching:

```bash
export OPENAI_API_KEY="your_key_here"
export OPENAI_MODEL="gpt-4o-mini"
streamlit run app.py
```

## How to use

1. Open the chat and type a property inquiry.
2. Leave `Speak assistant replies` enabled if you want spoken responses.
3. Share details like budget, location, `2 BHK`, property type, and timeline.
4. Save the lead and optionally request a callback or site visit.
5. Open the `Agent Dashboard` page to see saved records.
6. Open the `Price Intelligence` page to explore city-wise price movement and market signals.

## Current V1 limitations

- Voice transcription depends on `faster-whisper` and runs locally, so the first use may take a little longer while the model initializes.
- TTS uses the browser's built-in speech engine, so the exact voice depends on the browser and operating system.
- Retrieval uses local hashed embeddings stored in Chroma for a lightweight vector-search workflow.
- LLM answers are optional and require `OPENAI_API_KEY`; otherwise the app falls back to rules.
- Booking is stored locally in SQLite, without calendar sync.
- Price intelligence currently runs from deterministic local price history derived from listing snapshots, designed to map later to Kafka + Materialize + Postgres.
- If `MARKET_DATABASE_URL` is set and seeded, the `Price Intelligence` page reads Postgres market events directly instead of the synthetic fallback.

## Recommended next upgrades

- Replace local hashed embeddings with higher-quality embedding models or hosted embeddings
- Add FastAPI endpoints for API-first architecture
- Add CRM, WhatsApp, and calendar integrations
