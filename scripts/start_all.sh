#!/bin/bash
set -e
cd /workspaces/trading-signals-system

(cd services/data-ingestion && uvicorn app.main:app --host 0.0.0.0 --port 8010 > /tmp/data-ingestion.log 2>&1 &)
(cd services/ml-prediction && uvicorn app.main:app --host 0.0.0.0 --port 8011 > /tmp/ml-prediction.log 2>&1 &)
(cd services/sentiment-agent && uvicorn app.main:app --host 0.0.0.0 --port 8012 > /tmp/sentiment-agent.log 2>&1 &)
(cd services/technical-analysis && uvicorn app.main:app --host 0.0.0.0 --port 8013 > /tmp/technical-analysis.log 2>&1 &)
(cd services/decision-synthesizer && uvicorn app.main:app --host 0.0.0.0 --port 8014 > /tmp/decision-synthesizer.log 2>&1 &)
(cd services/paper-trading-sim && uvicorn app.main:app --host 0.0.0.0 --port 8015 > /tmp/paper-trading-sim.log 2>&1 &)
(cd services/performance-tracker && uvicorn app.main:app --host 0.0.0.0 --port 8016 > /tmp/performance-tracker.log 2>&1 &)

sleep 6
echo "--- Health checks ---"
for port in 8010 8011 8012 8013 8014 8015 8016; do
  status=$(curl -s -o /dev/null -w "%{http_code}" --max-time 3 http://localhost:$port/health)
  echo "Port $port: $status"
done
