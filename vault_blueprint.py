"""Lab diagnostics endpoint for the Vault integration. Returns metadata only, never secret values."""
from flask import Blueprint, jsonify


def make_vault_blueprint(vault, secret_path):
    bp = Blueprint("vault_diagnostics", __name__)

    @bp.route("/vault/status", methods=["GET"])
    def vault_status():
        status = vault.status(secret_path)
        response = jsonify(status)
        response.status_code = 200 if status.get("ok") else 503
        response.headers["Cache-Control"] = "no-store"
        return response

    return bp
