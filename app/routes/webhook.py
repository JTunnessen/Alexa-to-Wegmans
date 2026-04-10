import logging

from flask import Blueprint, current_app, jsonify, request

logger = logging.getLogger(__name__)
webhook_bp = Blueprint("webhook", __name__)


@webhook_bp.route("/cart-status", methods=["POST"])
def cart_status():
    """
    Internal callback fired by CartService background thread when Playwright
    finishes filling the cart. Not called by Alexa — internal only.
    """
    settings = current_app.config["SETTINGS"]

    # Validate shared secret so this endpoint cannot be abused externally
    token = request.headers.get("X-Internal-Token", "")
    if token != settings.OPENCLAW_HOOK_TOKEN:
        return jsonify({"error": "forbidden"}), 403

    data = request.get_json(silent=True) or {}
    job_id = data.get("job_id")
    status = data.get("status")
    filled_count = data.get("filled_count", 0)
    total_count = data.get("total_count", 0)

    logger.info(
        "Cart job %s finished: status=%s filled=%d/%d",
        job_id, status, filled_count, total_count
    )

    return jsonify({"ok": True}), 200
