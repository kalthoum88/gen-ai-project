# Integration Guide - adding my work WITHOUT changing my friends' files

Legend: **EXISTING** = teammates' code, never edited · **NEW** = file I created, copied as-is.

> **Golden rule: my work only ADDS files. It modifies ZERO existing files.**
> Not edited: `app.py`, `README.md`, `src/rag.py`, `src/assistant.py`, `src/engine.py`, `src/ticket.py`, `data/restaurants.json`, `styles.css`, `pizzeria_assistant.ipynb`, the 17 root `test_*.py` scripts.
> If a file name below already exists in the repo, **stop and ask** - do not overwrite it.

## The 19 files to add (and exact location)

| Task | NEW file | Folder |
|---|---|---|
| 1 | `full_menu.py` | `src/` |
| 2 | `price_check.py` | `src/` |
| 2, 3 | `evaluation.py` | project root |
| 2 | `menu_tests.json`, `order_tests.json`, `eval_dataset.json` | `tests/` |
| 1, 2 | `conftest.py`, `test_full_menu.py`, `test_price_check.py`, `test_evaluation.py` | `tests/` |
| 3 | `failure_analysis.md` | project root |
| 4 | `app_rag_vs_fullmenu.py` | project root |
| 5 | `README_MY_WORK.md`, `requirements.txt`, `make_report.py` | project root |
| 5 | `INTEGRATION_GUIDE.md`, `results_report.pdf` | `docs/` |
| main | `My_Assigned_Tasks_RAG_vs_FullMenu.ipynb` | project root |
| - | `.gitkeep` | `results/` |

## Step by step

**Step 1 - get the team's latest code (VS Code terminal)**
```powershell
git clone https://github.com/kalthoum88/gen-ai-project.git
cd gen-ai-project
git pull
git checkout -b feature/rag-vs-fullmenu       # your own branch: main stays safe
```

**Step 2 - copy the files.** Unzip `my_files_only.zip` **into the project root** (the folder that contains `app.py`). It contains only the 19 files above, already in the right sub-folders. When Windows asks "replace existing files?" the answer must never appear - none of these names exist in the repo. If it does appear, click **Cancel**.

**Step 3 - check that nothing of theirs changed**
```powershell
git status
```
You must see only **untracked** (new) files, and **no** line starting with `modified:`. If something shows as modified, undo it: `git checkout -- <that file>`.

**Step 4 - commit and push**
```powershell
git add src/full_menu.py src/price_check.py evaluation.py make_report.py requirements.txt
git add failure_analysis.md README_MY_WORK.md app_rag_vs_fullmenu.py
git add tests docs results My_Assigned_Tasks_RAG_vs_FullMenu.ipynb
git commit -m "Add RAG vs Full-Menu experiment (new files only)"
git push -u origin feature/rag-vs-fullmenu
```
Then open GitHub → **Compare & pull request** → ask a teammate to review. If `git push` is refused you have no write access: ask the owner to add you as a collaborator, or fork the repo and open the Pull Request from your fork.

## How to run (project root, PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:GOOGLE_API_KEY = "paste-your-key"          # never write the key in a file
pytest tests -q                                  # 28 passed (offline, no key)
python evaluation.py --run --limit 3 --sleep 5   # smoke test
python evaluation.py --run                       # full experiment: 186 Gemini calls, resumable
python make_report.py                            # PDF with your real numbers
streamlit run app_rag_vs_fullmenu.py             # my demo (the team's app: streamlit run app.py)
jupyter lab                                      # open the notebook -> Restart & Run All
```
Use `pytest tests -q`, never a bare `pytest` (the old root `test_*.py` are print scripts that would be executed).
After the run, commit the new `results/` files, `failure_analysis.md`, `README_MY_WORK.md` and `docs/results_report.pdf` as a second commit on the same branch.

## What each task adds and how it connects to existing code

| Task | EXISTING code it uses (not modified) | What I add |
|---|---|---|
| 1 Full-Menu | `src/rag.py`: `load_restaurants`, `normalize_restaurant_id`, `generate_text` | `src/full_menu.py`: `build_full_menu_context`, `build_full_menu_prompt`, `ask_restaurant_full_menu`. Same data, model, retry logic and answer rules as RAG. |
| 2 Metrics | `src/rag.py`: `normalize_question`, `retrieve_documents`, `build_rag_prompt`, `generate_text`; `data/restaurants.json`; the team's order tests (cells 5-6 of `pizzeria_assistant.ipynb`) | `evaluation.py`, `src/price_check.py`, `tests/*.json` |
| 3 Failures | results of your own run | `failure_analysis.md` written by `evaluation.py` |
| 4 Interface | `src/assistant.py` `PizzaAssistant` (`ask`, `process_order_message`, `show_recap`, `confirm`, `get_ticket`) | separate `app_rag_vs_fullmenu.py` with a price guard, Full-Menu and comparison modes |
| 5 Docs | - | `README_MY_WORK.md`, `requirements.txt`, `make_report.py`, PDF |

Verify each: Task 1 `pytest tests/test_full_menu.py -q` · Task 2 `pytest tests/test_evaluation.py tests/test_price_check.py -q` then check `results/results.csv` after a run · Task 3 `failure_analysis.md` shows real cases · Task 4 launch the demo, ask a price question in the 3 question modes, order "two large Margherita", confirm, see the JSON ticket · Task 5 the PDF shows numbers, not "PENDING".

## Final project tree

```
gen-ai-project/
├── app.py  README.md  styles.css  pizzeria_assistant.ipynb  test_*.py   EXISTING (untouched)
├── data/restaurants.json                                                EXISTING
├── src/ rag.py assistant.py engine.py ticket.py                         EXISTING
│       full_menu.py  price_check.py                                     NEW
├── My_Assigned_Tasks_RAG_vs_FullMenu.ipynb                              NEW
├── evaluation.py  make_report.py  app_rag_vs_fullmenu.py                NEW
├── failure_analysis.md  README_MY_WORK.md  requirements.txt             NEW
├── tests/ menu_tests.json order_tests.json eval_dataset.json
│          conftest.py test_full_menu.py test_price_check.py test_evaluation.py   NEW
├── docs/ INTEGRATION_GUIDE.md  results_report.pdf                      NEW
└── results/ (.gitkeep; filled by the experiment: results.csv, summary.json, fig_*.png, ...)   NEW
```

Heads-up for the team: `.gitignore` contains two PowerShell leftovers (first line `@'`, last line `'@ | Set-Content .gitignore`). Harmless; I did not change it.
