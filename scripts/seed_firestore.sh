#!/usr/bin/env bash
# Creates Firestore composite indexes required by the application.
# Alternatively, deploy infra/firestore.indexes.json via Firebase CLI.
set -euo pipefail

PROJECT_ID="${GCP_PROJECT_ID:-$(gcloud config get-value project)}"

echo "Deploying Firestore indexes for project: $PROJECT_ID"

# Requires Firebase CLI: npm install -g firebase-tools
firebase use "$PROJECT_ID"
firebase deploy --only firestore:indexes \
  --config infra/firestore.indexes.json \
  --project "$PROJECT_ID"

echo "Firestore indexes deployed."
