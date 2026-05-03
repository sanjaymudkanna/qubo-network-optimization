from flask import Flask, jsonify, request

app = Flask(__name__)
latest_decision = {"source": None, "sink": None, "path": [], "selected_edges": [], "cost": None}


@app.route("/routing/decision", methods=["POST"])
def update_routing_decision():
    payload = request.get_json(force=True)
    if not payload:
        return jsonify({"error": "Empty payload"}), 400

    latest_decision.update(
        {
            "source": payload.get("source"),
            "sink": payload.get("sink"),
            "path": payload.get("path", []),
            "selected_edges": payload.get("selected_edges", []),
            "cost": payload.get("cost"),
        }
    )
    return jsonify({"status": "accepted", "decision": latest_decision}), 202


@app.route("/routing/latest", methods=["GET"])
def get_latest_decision():
    return jsonify({"latest_decision": latest_decision}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)
