# AI-F26-Project-194-161-002

AI Course Recommendation & Skill Gap Agent for university students.

## Team Members
- Muhammad Waqas (`24014119-194`) — Branch: `muhammad-194`
- Member(`24814119-002`) — Branch: `ahmad-002`
- Member(`24014119-161`) — Branch: `muhammad-161`

## Setup & Run (Windows PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python generate_catalog.py
streamlit run src/app.py

## How to Run

**Important:** all required libraries must be downloaded and installed before running the project.

Run these commands in PowerShell, inside the project folder:

```powershell
# 1. Create a virtual environment
python -m venv .venv

# 2. Activate it
.\.venv\Scripts\Activate.ps1

# 3. Install all required libraries (needs internet)
pip install -r requirements.txt

# 4. Generate the catalog
python generate_catalog.py

# 5. Start the app
streamlit run src/app.py
```
