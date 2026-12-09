TRUTHCHECK AI - QUICK START

1. Install Python 3.10+.
2. Open this folder in VS Code.
3. Open Terminal in VS Code.
4. Run: python -m venv .venv
5. Activate:
   Windows PowerShell: .venv\Scripts\Activate.ps1
   Windows CMD: .venv\Scripts\activate.bat
6. Run: pip install -r requirements.txt
7. Run: python app.py
8. Open http://127.0.0.1:5000 in your browser.

IMPORTANT DEMO LIMITATION:
This MVP uses GDELT to discover related news articles. It intentionally labels results
UNVERIFIED because related coverage alone does not prove a claim true or false.
For stronger verdicts, integrate a fact-check database/API and assess original evidence.
Internet access is required for evidence search. Do not present the prototype as a
fully automated truth detector.
