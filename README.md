# Pizza AI - ordering assistant for pizzerias

Answers menu questions (RAG over 3 restaurants) and takes orders in French, English and darja (arabizi / Arabic script), with a validated JSON ticket and a total computed by Python code. Evaluation of RAG vs Full-Menu prompting: [docs/EVALUATION.md](docs/EVALUATION.md).

**Requirements:** Python, Internet connection and a Google Gemini API key.

Run the following four commands from the project root directory using Windows PowerShell:

**1. Create a virtual environment**
```powershell
python -m venv .venv
```

**2. Install dependencies**
```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

**3. Set your Gemini API key**
```powershell
$env:GOOGLE_API_KEY="YOUR_API_KEY"
```

**4. Launch the application**
```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

To launch the RAG vs Full-Menu comparison interface, replace `app.py` with `app_rag_vs_fullmenu.py` in command 4.

**Security:** Never upload your API key to GitHub.

## Tests and experiments

```powershell
.\.venv\Scripts\python.exe -m pytest tests -q            # 33 offline tests, no API needed
.\.venv\Scripts\python.exe evaluation.py --run           # 49 questions + 15 orders, RAG vs Full-Menu (resumable)
.\.venv\Scripts\python.exe cross_eval.py --run           # questions across the 3 restaurants, 3 repeats
```

Test sets: `tests/eval_dataset.json` (questions), `tests/order_tests.json` (15 order conversations), `tests/cross_tests.json` (cross-restaurant questions). Manual demo scripts: `tests/manual/`. Full methodology and results: [docs/EVALUATION.md](docs/EVALUATION.md).

## AI assistance declaration

AI assistants were used in this project, as allowed by the course rules: **Claude** (Anthropic) and **ChatGPT** (OpenAI), both to write code and to review it. In particular, Claude helped write or review `src/full_menu.py`, `src/price_check.py`, `evaluation.py`, `cross_eval.py` and `app_rag_vs_fullmenu.py`.

The team reviewed and ran the code and is responsible for the submitted work. All reported numbers are produced by running the code; none were written by hand.
