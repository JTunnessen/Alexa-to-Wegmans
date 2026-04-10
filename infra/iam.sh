#!/usr/bin/env bash
# Grant the Cloud Run service account the IAM roles it needs.
# Run once after creating the GCP project.
set -euo pipefail

PROJECT_ID="${GCP_PROJECT_ID:-$(gcloud config get-value project)}"
PROJECT_NUMBER=$(gcloud projects describe "$PROJECT_ID" --format="value(projectNumber)")
SA_EMAIL="${PROJECT_NUMBER}-compute@developer.gserviceaccount.com"

echo "Granting roles to service account: $SA_EMAIL"

# Secret Manager: read secrets
for SECRET in wegmans-api-key wegmans-username wegmans-password \
              alexa-client-id alexa-client-secret openclaw-hook-token \
              telegram-bot-token telegram-chat-id; do
  gcloud secrets add-iam-policy-binding "$SECRET" \
    --member="serviceAccount:${SA_EMAIL}" \
    --role="roles/secretmanager.secretAccessor" \
    --project="$PROJECT_ID"
  echo "  + secretmanager.secretAccessor on $SECRET"
done

# Firestore: read/write
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:${SA_EMAIL}" \
  --role="roles/datastore.user"
echo "  + datastore.user on project"

echo ""
echo "IAM grants complete."
