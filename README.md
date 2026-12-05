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
