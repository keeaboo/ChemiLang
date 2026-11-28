"""KemiLang local web application: HTML/JS frontend, Python lexer backend."""
from flask import Flask, jsonify, render_template, request
from kemilang_lexer import Lexer

app = Flask(__name__)


@app.get("/")
def home():
    return render_template("index.html")


@app.post("/api/analyze")
def analyze():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or not isinstance(payload.get("source"), str):
        return jsonify({"error": "Send JSON with a text field named 'source'."}), 400

    source = payload["source"]
    if len(source) > 100_000:
        return jsonify({"error": "Source code is too long (maximum 100,000 characters)."}), 413

    lexer = Lexer(source)
    lexer.tokenize()

    # Keep the source lexeme and original line/column/position metadata.
    return jsonify({
        "tokens": [token.to_dict() for token in lexer.tokens if token.type != "EOF"],
        "errors": [error.to_dict() for error in lexer.errors],
    })


if __name__ == "__main__":
    # Local classroom/demo use only. Keep the development server on localhost.
    app.run(host="127.0.0.1", port=5000, debug=False)
