from flask import Flask, request, jsonify

app = Flask(__name__)


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "ticket-generator"})


@app.route("/api/generate-ticket", methods=["POST"])
def generate_ticket():
    data = request.get_json(silent=True) or {}
    service_code = str(data.get("service_code", "A")).strip().upper() or "A"
    sequence = int(data.get("sequence", 1))
    if sequence < 1:
        sequence = 1
    ticket_number = f"{service_code}-{sequence:03d}"
    return jsonify(
        {
            "ticket_number": ticket_number,
            "service_code": service_code,
            "sequence": sequence,
        }
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)
