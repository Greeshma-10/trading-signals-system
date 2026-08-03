"""Standalone test — calls data-ingestion over HTTP, no cross-service imports."""
import pandas as pd
import requests

from app.indicators import compute_indicators

DATA_INGESTION_URL = "http://localhost:8010"

response = requests.get(f"{DATA_INGESTION_URL}/price-history/AAPL", params={"output_size": 250})
response.raise_for_status()
data = response.json()

history = pd.DataFrame(data["history"])
history["datetime"] = pd.to_datetime(history["datetime"])
history = history.set_index("datetime")
history.columns = [c.capitalize() for c in history.columns]

result = compute_indicators(history)

print(f"\nTechnical analysis for AAPL:")
for key, value in result.items():
    print(f"  {key}: {value}")
