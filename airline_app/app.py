import os

import joblib
import pandas as pd
from flask import Flask, jsonify, request

import json

from datetime import timedelta

from flask_jwt_extended import JWTManager, create_access_token, jwt_required
from werkzeug.security import check_password_hash, generate_password_hash


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "airline_model.joblib")

app = Flask(__name__)


app.config["JWT_SECRET_KEY"] = os.environ.get("JWT_SECRET_KEY", "byt-ut-mig-mot-en-lang-hemlig-nyckel")
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=1)
jwt = JWTManager(app)


USERS = {
    "Sara": generate_password_hash("hemligt123"),
    "larare": generate_password_hash("test456"),
}


model = joblib.load(MODEL_PATH)


INFO_PATH = os.path.join(BASE_DIR, "model_info.json")
with open(INFO_PATH) as f:
    MODEL_INFO = json.load(f)


FEATURES = list(model.feature_names_in_)


CAT_VALUES = {
    "Customer Type": ["Loyal Customer", "disloyal Customer"],
    "Type of Travel": ["Business travel", "Personal Travel"],
    "Class": ["Business", "Eco", "Eco Plus"],
}
NUM_COLS = [c for c in FEATURES if c not in CAT_VALUES]


@app.route("/")
def home():
    return jsonify({"message": "Airline Satisfaction API fungerar!"})

def validate_row(data):
    
    if not isinstance(data, dict):
        return None, "each passenger must be a JSON object"

    missing = [c for c in FEATURES if c not in data]
    if missing:
        return None, f"missing fields: {missing}"

    row = {}
    for col in NUM_COLS:
        try:
            row[col] = float(data[col])
        except (TypeError, ValueError):
            return None, f"'{col}' must be a number"

    for col, allowed in CAT_VALUES.items():
        if data[col] not in allowed:
            return None, f"'{col}' must be one of {allowed}"
        row[col] = data[col]

    return row, None


def make_predictions(rows):
    """Gör förutsägelser för en lista med kontrollerade rader."""
    df = pd.DataFrame(rows, columns=FEATURES)
    predictions = model.predict(df)
    probabilities = model.predict_proba(df)

    results = []
    for pred, proba in zip(predictions, probabilities):
        results.append({
            "prediction": str(pred),
            "probabilities": {
                str(klass): round(float(p), 3)
                for klass, p in zip(model.classes_, proba)
            },
        })
    return results


@app.route("/predict", methods=["POST"])
@jwt_required()
def predict():
    data = request.get_json(silent=True)

    # En passagerare
    if isinstance(data, dict):
        row, error = validate_row(data)
        if error:
            return jsonify({"error": error}), 400
        return jsonify(make_predictions([row])[0])

    # Flera passagerare
    if isinstance(data, list):
        if len(data) == 0:
            return jsonify({"error": "the list is empty"}), 400

        rows = []
        for i, item in enumerate(data):
            row, error = validate_row(item)
            if error:
                return jsonify({"error": f"row {i}: {error}"}), 400
            rows.append(row)

        return jsonify({"predictions": make_predictions(rows)})

    return jsonify({"error": "send a JSON object or a list of objects"}), 400



@app.route("/health")
def health():
    return jsonify({"status": "ok", "model_loaded": model is not None})


@app.route("/model-info")
def model_info():
    return jsonify({
        "model_type": type(model.named_steps["model"]).__name__,
        "features": FEATURES,
        "categorical_values": CAT_VALUES,
        "classes": [str(c) for c in model.classes_],
        "test_results": MODEL_INFO,
    })


@app.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True)

    if not isinstance(data, dict) or "username" not in data or "password" not in data:
        return jsonify({"error": "send username and password"}), 400

    username = data["username"]
    password = data["password"]

    if username not in USERS or not check_password_hash(USERS[username], password):
        return jsonify({"error": "wrong username or password"}), 401

    token = create_access_token(identity=username)
    return jsonify({"access_token": token})

if __name__ == "__main__":
    app.run(debug=True)

