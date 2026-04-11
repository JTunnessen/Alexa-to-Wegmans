from flask import Blueprint, abort, current_app, render_template_string

cart_review_bp = Blueprint("cart_review", __name__)

# Inline HTML template — no separate templates directory needed
_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Wegmans Cart Review</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: #f5f5f5;
      color: #222;
      min-height: 100vh;
      display: flex;
      flex-direction: column;
      align-items: center;
      padding: 2rem 1rem;
    }
    header {
      width: 100%;
      max-width: 640px;
      margin-bottom: 1.5rem;
    }
    header h1 {
      font-size: 1.6rem;
      color: #1a5c38; /* Wegmans green */
    }
    header p { margin-top: 0.4rem; color: #555; font-size: 0.95rem; }

    .status-badge {
      display: inline-block;
      padding: 0.25rem 0.75rem;
      border-radius: 999px;
      font-size: 0.85rem;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      margin-top: 0.6rem;
    }
    .status-success  { background: #d1fae5; color: #065f46; }
    .status-partial  { background: #fef3c7; color: #92400e; }
    .status-failed   { background: #fee2e2; color: #991b1b; }
    .status-running  { background: #dbeafe; color: #1e40af; }
    .status-pending  { background: #f3f4f6; color: #374151; }

    .card {
      background: #fff;
      border-radius: 12px;
      box-shadow: 0 1px 4px rgba(0,0,0,.08);
      padding: 1.25rem 1.5rem;
      width: 100%;
      max-width: 640px;
      margin-bottom: 1rem;
    }
    .card h2 { font-size: 1rem; color: #555; margin-bottom: 1rem; }

    table { width: 100%; border-collapse: collapse; }
    th {
      text-align: left;
      font-size: 0.78rem;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: #888;
      padding-bottom: 0.5rem;
      border-bottom: 1px solid #eee;
    }
    td {
      padding: 0.65rem 0;
      border-bottom: 1px solid #f0f0f0;
      font-size: 0.95rem;
      vertical-align: middle;
    }
    td:last-child { text-align: right; }
    tr:last-child td { border-bottom: none; }

    .pill {
      display: inline-block;
      padding: 0.2rem 0.6rem;
      border-radius: 999px;
      font-size: 0.8rem;
      font-weight: 600;
    }
    .pill-added   { background: #d1fae5; color: #065f46; }
    .pill-missed  { background: #fee2e2; color: #991b1b; }

    .action-bar {
      width: 100%;
      max-width: 640px;
      display: flex;
      gap: 0.75rem;
      flex-wrap: wrap;
    }
    .btn {
      flex: 1;
      min-width: 200px;
      padding: 0.85rem 1.25rem;
      border: none;
      border-radius: 8px;
      font-size: 1rem;
      font-weight: 600;
      cursor: pointer;
      text-decoration: none;
      text-align: center;
      transition: opacity .15s;
    }
    .btn:hover { opacity: 0.88; }
    .btn-primary   { background: #1a5c38; color: #fff; }
    .btn-secondary { background: #e5e7eb; color: #374151; }

    .spinner {
      display: inline-block;
      width: 1em; height: 1em;
      border: 2px solid currentColor;
      border-right-color: transparent;
      border-radius: 50%;
      animation: spin 0.7s linear infinite;
      vertical-align: middle;
      margin-right: 0.4em;
    }
    @keyframes spin { to { transform: rotate(360deg); } }

    .refresh-note {
      font-size: 0.82rem;
      color: #888;
      margin-top: 0.5rem;
      text-align: center;
    }
  </style>
  {% if job.status in ('pending', 'running') %}
  <meta http-equiv="refresh" content="5" />
  {% endif %}
</head>
<body>

<header>
  <h1>Wegmans Cart Review</h1>
  <p>
    {% if job.status in ('pending', 'running') %}
      <span class="spinner"></span> Filling your cart&hellip;
    {% elif job.status == 'success' %}
      All done! Your cart is ready to review.
    {% elif job.status == 'partial' %}
      Cart partially filled &mdash; some items couldn&rsquo;t be found.
    {% else %}
      Something went wrong while filling your cart.
    {% endif %}
  </p>
  <span class="status-badge status-{{ job.status or 'pending' }}">{{ job.status or 'pending' }}</span>
</header>

{% if job.results %}
<div class="card">
  <h2>Items ({{ job.filled_items }} / {{ job.total_items }} added)</h2>
  <table>
    <thead>
      <tr>
        <th>You asked for</th>
        <th>Product found</th>
        <th>Status</th>
      </tr>
    </thead>
    <tbody>
    {% for r in job.results %}
      <tr>
        <td>{{ r.item_query }}</td>
        <td>{{ r.product_name or '—' }}</td>
        <td>
          {% if r.added %}
            <span class="pill pill-added">Added</span>
          {% else %}
            <span class="pill pill-missed">Not found</span>
          {% endif %}
        </td>
      </tr>
    {% endfor %}
    </tbody>
  </table>
</div>
{% elif job.status in ('pending', 'running') %}
<div class="card">
  <p style="color:#555;text-align:center;padding:1rem 0">
    <span class="spinner"></span> Searching Wegmans for your items&hellip;
  </p>
</div>
{% endif %}

<div class="action-bar">
  {% if job.status not in ('pending', 'running') %}
  <a class="btn btn-primary"
     href="https://www.wegmans.com/cart"
     target="_blank"
     rel="noopener">
    Open Wegmans Cart &rarr;
  </a>
  {% endif %}
  <a class="btn btn-secondary"
     href="{{ request.url }}"
     >&#8635; Refresh</a>
</div>

{% if job.status in ('pending', 'running') %}
<p class="refresh-note">This page auto-refreshes every 5 seconds.</p>
{% endif %}

</body>
</html>
"""


@cart_review_bp.route("/cart-review/<job_id>")
def cart_review(job_id: str):
    """
    Browser-facing page showing what was added to the Wegmans cart.
    Links directly to https://www.wegmans.com/cart for final checkout.
    Auto-refreshes every 5 s while the job is still running.
    """
    from flask import request as flask_request

    settings = current_app.config["SETTINGS"]
    from app.gcp.firestore import get_client
    db = get_client()

    doc = db.collection("cart_jobs").document(job_id).get()
    if not doc.exists:
        abort(404)

    job = doc.to_dict()

    return render_template_string(
        _TEMPLATE,
        job=job,
        request=flask_request,
    )
