# Alexa to Wegmans

Voice-activated grocery ordering: manage your grocery list via Amazon Echo, then say the word and have your Wegmans cart automatically filled — ready for pickup or delivery.

```
[Amazon Echo]
     |  voice command
     v
[Alexa Cloud / OpenClaw Voice]
     |  HTTPS POST (signed)
     v
[GCP Cloud Run — Python/Flask]
     |                   |
     v                   v
[Wegmans API]     [Playwright → wegmans.com]
(product search)  (login + add to cart)
     |
     v
[Notifications]
  • Alexa Echo chime (Proactive Events API)
  • Telegram message (OpenClaw bot)
```

## Prerequisites

| Requirement | Where to get it |
|---|---|
| Amazon Developer account | [developer.amazon.com](https://developer.amazon.com) |
| GCP project with billing enabled | [console.cloud.google.com](https://console.cloud.google.com) |
| Wegmans account (email + password) | [wegmans.com](https://www.wegmans.com) — your normal login |
| OpenClaw Voice account | [openclawvoice.com](https://openclawvoice.com) |
| Telegram bot token | Message [@BotFather](https://t.me/BotFather) on Telegram |

> **No Wegmans API key required.** Cart search and add-to-cart are fully automated through browser automation (Playwright headless Chromium) on wegmans.com using your regular account credentials.

---

## Setup: GCP

### 1. Enable required APIs

```bash
gcloud config set project YOUR_PROJECT_ID

gcloud services enable \
  run.googleapis.com \
  firestore.googleapis.com \
  secretmanager.googleapis.com \
  cloudbuild.googleapis.com \
  artifactregistry.googleapis.com
```

### 2. Create Firestore database (Native mode)

```bash
gcloud firestore databases create --location=us-east1
```

### 3. Grant IAM roles to the Cloud Run service account

```bash
bash infra/iam.sh
```

### 4. Create Secret Manager secrets

```bash
bash scripts/setup_secrets.sh
```

Then populate each secret with its actual value:

```bash
echo -n "YOUR_VALUE" | gcloud secrets versions add wegmans-username --data-file=-
echo -n "YOUR_VALUE" | gcloud secrets versions add wegmans-password --data-file=-
echo -n "YOUR_VALUE" | gcloud secrets versions add alexa-client-id --data-file=-
echo -n "YOUR_VALUE" | gcloud secrets versions add alexa-client-secret --data-file=-
echo -n "YOUR_VALUE" | gcloud secrets versions add openclaw-hook-token --data-file=-
echo -n "YOUR_VALUE" | gcloud secrets versions add telegram-bot-token --data-file=-
echo -n "YOUR_VALUE" | gcloud secrets versions add telegram-chat-id --data-file=-
```

---

## Setup: Alexa Skill

### 1. Install the ASK CLI

```bash
npm install -g ask-cli
ask configure
```

### 2. Deploy the skill

```bash
cd skill/
ask deploy
```

### 3. Copy the Skill ID

After deployment, the console will print your Skill ID. Add it to `.env`:

```
ALEXA_SKILL_ID=amzn1.ask.skill.xxxxxxxx-...
```

### 4. Configure the skill endpoint

In the [Alexa Developer Console](https://developer.amazon.com/alexa/console/ask):

1. Open your skill → **Build** → **Endpoint**
2. Set **HTTPS** endpoint to: `https://<CLOUD_RUN_URL>/alexa`
3. Select **"My development endpoint is a sub-domain of a domain that has a wildcard certificate"**
4. Save endpoint

### 5. Enable notifications permission

In the Alexa Developer Console → **Build** → **Permissions**, enable:
- **Alexa Notifications**

Users must also grant this permission in the Alexa companion app when they enable the skill.

---

## Setup: Local Development

### 1. Clone and configure environment

```bash
git clone https://github.com/jtunnessen/alexa-to-wegmans.git
cd alexa-to-wegmans
cp .env.example .env
# Edit .env and fill in your values
```

### 2. Install Python dependencies

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Install Playwright browser

```bash
playwright install chromium
```

### 4. Start the development server

```bash
VERIFY_SIGNATURE=false VERIFY_TIMESTAMP=false \
  flask --app "app:create_app()" run --port=5000
```

Health check:

```bash
curl http://localhost:5000/health
# {"status": "ok"}
```

### 5. Send a test Alexa request

```bash
curl -X POST http://localhost:5000/alexa \
  -H "Content-Type: application/json" \
  -d @tests/fixtures/alexa_add_item_request.json
```

---

## Setup: Cloud Run Deployment

```bash
bash scripts/deploy.sh
```

Or manually:

```bash
gcloud run deploy wegmans-shopper \
  --source . \
  --region us-east1 \
  --memory 2Gi \
  --cpu 2 \
  --timeout 120 \
  --min-instances 0 \
  --max-instances 3 \
  --set-env-vars GCP_PROJECT_ID=YOUR_PROJECT_ID,ALEXA_SKILL_ID=amzn1.ask.skill.xxx,...
```

---

## Setup: OpenClaw Voice

1. Log in to [openclawvoice.com](https://openclawvoice.com)
2. Create a new skill or webhook integration pointing to `https://<CLOUD_RUN_URL>/alexa`
3. Copy the webhook token into `.env` as `OPENCLAW_HOOK_TOKEN`
4. Configure your Telegram bot and copy the token + chat ID into `.env`

---

## Usage

Once everything is deployed, use these voice commands with your Echo:

| Say | Action |
|---|---|
| "Alexa, open Wegmans Shopper" | Launch the skill |
| "Add milk to my list" | Add an item |
| "Add eggs, bread, and butter" | Add multiple items (one at a time) |
| "What's on my list?" | Hear your grocery list read back |
| "Remove milk" | Remove an item |
| "Clear my list" | Empty the list |
| "Send my list to Wegmans" | Fill Wegmans cart (takes 1–2 min) |

When the cart is filled, you'll receive:
- An **Echo chime + announcement**: "Your Wegmans cart is ready!"
- A **Telegram message** with item count and a link to review your cart

Open the **Wegmans app** to review, adjust quantities, and complete checkout/delivery scheduling.

---

## Testing

### Run unit tests

```bash
pytest tests/ -v
```

### Run with Firestore emulator

```bash
gcloud emulators firestore start --host-port=localhost:8081 &
export FIRESTORE_EMULATOR_HOST=localhost:8081
pytest tests/test_services/ -v
```

### Test Playwright cart automation (headed mode)

```bash
HEADLESS=false python -c "
import asyncio, os
from app.wegmans.cart_automator import WegmansCartAutomator
from app.wegmans.models import SearchResult

result = SearchResult('12345', 'Organic Whole Milk', 'Wegmans', 4.99, 'gal', '')
automator = WegmansCartAutomator(
    username=os.environ['WEGMANS_USERNAME'],
    password=os.environ['WEGMANS_PASSWORD'],
    store_id=os.environ['WEGMANS_STORE_ID']
)
results = asyncio.run(automator.fill_cart([('milk', result)]))
print(results)
"
```

### Test Telegram notification

```bash
python -c "
import os
from app.services.notification_service import NotificationService
svc = NotificationService(
    alexa_client_id=os.environ['ALEXA_CLIENT_ID'],
    alexa_client_secret=os.environ['ALEXA_CLIENT_SECRET'],
    telegram_bot_token=os.environ['TELEGRAM_BOT_TOKEN'],
    telegram_chat_id=os.environ['TELEGRAM_CHAT_ID']
)
svc.send_telegram_notification(filled_count=5, total_count=5)
print('Telegram message sent')
"
```

---

## Cart Review Page

After you say "send my list to Wegmans", the skill fills your cart in the background. When it finishes, you receive:

1. **Echo chime** — "Your Wegmans cart is ready!"
2. **Telegram message** — includes two links:
   - **See what was added** → opens the cart review page (served by this app)
   - **Open Wegmans cart** → goes directly to `wegmans.com/cart`

The review page (`/cart-review/<job-id>`) shows a table of every item, the matched product, and whether it was successfully added. It auto-refreshes every 5 seconds while the job is still running. Once complete, a **Open Wegmans Cart** button appears for final checkout.

## Architecture Notes

- **Alexa 8-second timeout:** The `SendToWegmansIntent` immediately returns a voice response and fires off a background thread for cart filling. Alexa's timeout is never hit.
- **Playwright on Cloud Run:** Uses `--no-sandbox` and `--disable-dev-shm-usage` flags. The container is based on Microsoft's official Playwright image which pre-installs all Chromium dependencies.
- **Login state caching:** Playwright's browser storage state (session cookies) is cached in Firestore to avoid re-logging into Wegmans on every request.
- **Secrets:** All sensitive values live in GCP Secret Manager. The `.env` file is only for local development and is git-ignored.
