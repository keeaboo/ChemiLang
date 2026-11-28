# KemiLang — Python backend + HTML/JavaScript frontend

This starter **connects the group's uploaded HTML interface directly to Louise's uploaded Python Lexer**. The browser does not run a duplicate JavaScript lexer. Original uploads were not changed.

## Files
- `app.py` — Flask server; serves the interface and provides `POST /api/analyze`.
- `kemilang_lexer.py` — copy of Louise's supplied Python lexer; logic preserved.
- `templates/index.html` — adapted original UI. Only sends code and displays Python token results.
- `requirements.txt` — Flask dependency.

## Windows setup (PowerShell, inside this directory)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

If PowerShell doesn't permit activation, you can skip it and run:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Open **http://127.0.0.1:5000/** in a browser. Do not double-click `templates/index.html` as a standalone file: the frontend needs the Python server.

## What happens when Analyze is clicked?
1. JS sends `{ "source": "mass sample = 9 g;" }` to `/api/analyze`.
2. Flask creates `Lexer(source)` and calls `.tokenize()`.
3. Flask sends `{ "tokens": [...], "errors": [...] }` as JSON.
4. JS displays the token list and errors in the original UI.

## Limitations / follow-up work
- This integration does **not** implement execution, a parser, or expression evaluation.
- The original Python lexer still contains `++` and `--` in its operator table. Your group planned to remove them; they are intentionally unchanged in this wiring-only starter.
- The Python CLI's missing `--hide-comments` option is still in the original lexer, but does not affect the Flask route.
- The HTML logo was an unprovided PNG. The web page uses a text heading instead.
- Run on `127.0.0.1` for classroom demonstration; do not expose the Flask development server publicly.
