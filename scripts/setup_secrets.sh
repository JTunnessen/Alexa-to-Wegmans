#!/usr/bin/env bash
# Creates all required Secret Manager secrets (empty; populate values separately).
# Run once per GCP project.
set -euo pipefail

PROJECT_ID="${GCP_PROJECT_ID:-$(gcloud config get-value project)}"

SECRETS=(
  wegmans-api-key
  wegmans-username
  wegmans-password
  alexa-client-id
  alexa-client-secret
  openclaw-hook-token
  telegram-bot-token
  telegram-chat-id
)

echo "Creating secrets in project: $PROJECT_ID"

for SECRET in "${SECRETS[@]}"; do
  if gcloud secrets describe "$SECRET" --project="$PROJECT_ID" &>/dev/null; then
    echo "  ✓ $SECRET already exists"
  else
    gcloud secrets create "$SECRET" \
      --replication-policy="automatic" \
      --project="$PROJECT_ID"
    echo "  + Created $SECRET"
  fi
done

echo ""
echo "Secrets created. Populate each with:"
echo "  echo -n 'VALUE' | gcloud secrets versions add SECRET_NAME --data-file=-"
