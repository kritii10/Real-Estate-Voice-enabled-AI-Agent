# Demo Day Checklist

## Quick start

```bash
cd /Users/kriti_10/Documents/Voice-assistant
source .venv/bin/activate
cp .env.example .env
python scripts/seed_demo_data.py
streamlit run app.py
```

## Recommended presentation flow

1. Open the main assistant and frame the business problem.
2. Run one buyer conversation with property matching and lead capture.
3. Save the lead and optional booking request.
4. Open `Agent Dashboard`, show `World Portfolio`, and filter to India.
5. Open `Lead Pipeline`, pick the seeded lead, and update status and notes.

## Suggested screenshots

1. Assistant landing view with lead snapshot visible.
2. Assistant after a successful property recommendation.
3. World Portfolio tab with India Spotlight visible.
4. Lead Pipeline tab with one seeded lead selected.
5. Operations tab showing appointments and conversation log.
