#!/usr/bin/env bash
# Deploy the wegmans-shopper Cloud Run service.
# Requires: gcloud CLI authenticated, GCP_PROJECT_ID set.
set -euo pipefail

PROJECT_ID="${GCP_PROJECT_ID:-$(gcloud config get-value project)}"
REGION="${REGION:-us-east1}"
SERVICE="wegmans-shopper"
IMAGE="gcr.io/$PROJECT_ID/$SERVICE"

echo "Building and deploying $SERVICE to Cloud Run ($REGION)..."

gcloud run deploy "$SERVICE" \
  --source . \
  --region "$REGION" \
  --project "$PROJECT_ID" \
  --memory 2Gi \
  --cpu 2 \
  --timeout 120 \
  --concurrency 10 \
  --min-instances 0 \
  --max-instances 3 \
  --set-env-vars "GCP_PROJECT_ID=$PROJECT_ID" \
  --set-secrets "WEGMANS_API_KEY=wegmans-api-key:latest,WEGMANS_USERNAME=wegmans-username:latest,WEGMANS_PASSWORD=wegmans-password:latest,ALEXA_CLIENT_ID=alexa-client-id:latest,ALEXA_CLIENT_SECRET=alexa-client-secret:latest,OPENCLAW_HOOK_TOKEN=openclaw-hook-token:latest,TELEGRAM_BOT_TOKEN=telegram-bot-token:latest,TELEGRAM_CHAT_ID=telegram-chat-id:latest" \
  --no-allow-unauthenticated

SERVICE_URL=$(gcloud run services describe "$SERVICE" \
  --region "$REGION" \
  --project "$PROJECT_ID" \
  --format "value(status.url)")

echo ""
echo "Deployed! Service URL: $SERVICE_URL"
echo "Alexa endpoint:        $SERVICE_URL/alexa"
echo "Health check:          $SERVICE_URL/health"
echo ""
echo "Update skill/manifest.json with the URL above, then redeploy the Alexa skill."
