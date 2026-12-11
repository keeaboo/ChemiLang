
"""KemiLang Flask application with lexical and syntax analysis."""

from flask import Flask, jsonify, render_template, request

from syntax.runner import analyze as analyze_source
from syntax.derivations import derive


app = Flask(__name__)

MAX_SOURCE_LENGTH = 100_000
MAX_DERIVATION_SOURCE_LENGTH = 2_000
MAX_DERIVATION_TOKENS = 180
MAX_DERIVATION_STEPS = 3_000



def _derivation_rows(tree, direction):
    """Prepare derivation rows with source lines and step details."""

    rows = [{
        "line": "—",
        "step": None,
        "text": f"{direction.upper()} DERIVATION",
        "direction": direction,
        "is_heading": True,
    }]

    for step in derive(
        tree,
        direction=direction,
        max_steps=MAX_DERIVATION_STEPS,
    ):
        if step.source_line is None:
            source_span = "—"
        elif step.source_line == step.source_end_line:
            source_span = str(step.source_line)
        else:
            source_span = (
                f"{step.source_line}–{step.source_end_line}"
            )

        if step.number == 0:
            compact_text = "<program>"
            description = "<program>"
        else:
            replacement = (
                " ".join(step.replacement)
                if step.replacement
                else "ε"
            )

            sentential_form = (
                " ".join(step.sentential_form)
                if step.sentential_form
                else "ε"
            )

            compact_text = (
                f"[{step.rule}] "
                f"{step.expanded} → {replacement}"
            )

            description = (
                f"{compact_text} ⇒ {sentential_form}"
            )

        rows.append({
            "step": step.number,
            "line": source_span,
            "source_span": source_span,
            "source_line": step.source_line,
            "source_end_line": step.source_end_line,
            "direction": direction,
            "rule": step.rule,
            "text": description,
            "compact_text": compact_text,
            "sentential_form": list(step.sentential_form),
        })

    return rows

def _frontend_errors(errors):
    """Use the column names expected by the HTML interface."""

    result = []

    for error in errors:
        item = dict(error)
        item["col"] = error.get("column", 1)

        # Let the user distinguish lexical from syntax errors.
        item["message"] = (
            f"[{error['phase'].capitalize()}] "
            f"{error['message']}"
        )

        result.append(item)

    return result


@app.get("/")
def home():
    return render_template("index.html")


@app.post("/api/analyze")
def analyze():
    payload = request.get_json(silent=True)

    if not isinstance(payload, dict):
        return jsonify({
            "error": "Send a JSON object containing 'source'."
        }), 400

    source = payload.get("source")

    if not isinstance(source, str):
        return jsonify({
            "error": "'source' must be a string."
        }), 400

    if len(source) > MAX_SOURCE_LENGTH:
        return jsonify({
            "error": (
                "Source code is too long "
                "(maximum 100,000 characters)."
            )
        }), 413

    filename = payload.get("filename", "untitled.kemi")

    if (
        not isinstance(filename, str)
        or not filename.strip()
        or len(filename) > 255
    ):
        return jsonify({
            "error": "'filename' must be a valid short string."
        }), 400

    # Run both lexical and syntax analysis.
    result = analyze_source(
        source,
        filename=filename,
        include_derivations=False,
    )

    data = result.to_dict()

    # Adapt diagnostics to the frontend's existing structure.
    data["syntax"] = {
        "ok": result.ok,
        "stage": result.stage,
        "errors": _frontend_errors(result.errors),
    }

    # Preserve the detailed diagnostics separately.
    data["diagnostics"] = result.errors

    # The current HTML expects a flat derivation row list.
    data["derivations"] = []
    data["derivation_note"] = ""

    if not result.ok:
        data["derivation_note"] = (
            "Formal derivations are available only "
            "when the program has no lexical or syntax errors."
        )

    elif (
        len(source) > MAX_DERIVATION_SOURCE_LENGTH
        or len(result.tokens) > MAX_DERIVATION_TOKENS
    ):
        data["derivation_note"] = (
            "Syntax analysis completed successfully. "
            "Use a smaller program to display complete "
            "leftmost and rightmost derivations."
        )

    else:
        try:
            leftmost = _derivation_rows(
                result.parse_tree,
                "leftmost",
            )

            rightmost = _derivation_rows(
                result.parse_tree,
                "rightmost",
            )

            data["derivations"] = leftmost + rightmost

        except ValueError:
            data["derivation_note"] = (
                "Syntax analysis completed successfully, "
                "but the derivation exceeded the display limit. "
                "Try a smaller program."
            )

    return jsonify(data)


if __name__ == "__main__":
    # Local classroom demonstration only.
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False,
    )