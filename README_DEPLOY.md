
# Deploying for Your Team

## Docker Compose (single server)
1) Copy files to server, then create .env from .env.example and set values.
2) Run:
   docker compose up -d --build
3) App at http://SERVER:8501 (protected with APP_PASSWORD if set)
4) Ingestion worker runs when invoked:
   docker compose run --rm worker
   (Add to crontab for hourly runs.)

## Render (managed)
- Push repo with these files; Render reads render.yaml.
- Set APP_PASSWORD in Render env vars.
- Add a Render Cron job to run: python integrations/homeharvest_adapter.py

## Local dev
pip install -r requirements.txt
export DATABASE_URL="sqlite:///listings.db"
streamlit run app.py
