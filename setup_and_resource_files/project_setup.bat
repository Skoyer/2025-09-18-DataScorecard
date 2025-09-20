@echo off
REM ===========================================
REM Project Setup Script for Data Quality Scorecard (XML version)
REM Creates project skeleton folders and starter files
REM ===========================================

SET PROJECT_NAME=data_quality_scorecard
mkdir %PROJECT_NAME%
cd %PROJECT_NAME%

REM Main app + config
echo from flask import Flask >> app.py
echo app = Flask(__name__) >> app.py
echo ^@app.route("/") >> app.py
echo def home(): >> app.py
echo.    return "Data Quality Scorecard PoC - XML Version" >> app.py
echo if __name__ == "__main__": >> app.py
echo.    app.run(debug=True) >> app.py

type nul > config.yml

REM Directories
mkdir models
mkdir controllers
mkdir views
mkdir services
mkdir outputs
mkdir views\templates

REM Stub files
type nul > models\data_ingest.py
type nul > models\profiler.py
type nul > controllers\analyzer.py
type nul > services\llm_client.py
type nul > outputs\analysis.xml
type nul > views\templates\upload.html
type nul > views\templates\report.html

REM README
echo # Data Quality Scorecard (Proof of Concept) > README.md
echo. >> README.md
echo ## Overview >> README.md
echo This project is a Proof of Concept (PoC) for a **Data Quality Scorecard** tool. >> README.md
echo Users can upload CSV or Excel files through a minimal Flask web interface. >> README.md
echo The system analyzes datasets, evaluates basic data quality dimensions (completeness, uniqueness), >> README.md
echo and produces a machine-readable **XML configuration/output file** plus a human-readable summary view. >> README.md
echo. >> README.md
echo ## Requirements >> README.md
echo - Python 3.10+ >> README.md
echo - Flask >> README.md
echo - Pandas >> README.md
echo - openpyxl (for Excel support) >> README.md
echo - requests (if using Ollama/OAI integration) >> README.md
echo. >> README.md
echo ## Project Design >> README.md
echo The project follows a **Model-View-Controller (MVC)** pattern: >> README.md
echo - **Models/**: Ingestion and profiling (completeness, uniqueness). >> README.md
echo - **Controllers/**: Orchestration and data-to-XML pipeline. >> README.md
echo - **Views/**: Flask templates for file upload and reports. >> README.md
echo - **Services/**: Integration with Language Models (OpenAI/Ollama FastAPI). >> README.md
echo - **Outputs/**: Generated XML scorecards and recommendations. >> README.md
echo. >> README.md
echo ## LLM Integration >> README.md
echo The system supports pluggable LLM backends configurable via `config.yml`: >> README.md
echo - **OpenAI** (requires API key) >> README.md
echo - **Ollama FastAPI** (local, keyless, auto-selects best available model) >> README.md
echo. >> README.md
echo ## Iterative Workflow >> README.md
echo 1. User uploads dataset. >> README.md
echo 2. Tool creates initial XML recommendations (critical vs. relevant vs. nonessential columns). >> README.md
echo 3. User edits XML with business context (e.g., mark column as primary key). >> README.md
echo 4. Rerun tool with dataset+XML to refine score and rules. >> README.md
echo. >> README.md
echo ## Future Enhancements >> README.md
echo - Rule enforcement and scoring history (XML-based). >> README.md
echo - Alerts for sudden data quality drops. >> README.md
echo - Gamification of data quality scoring. >> README.md
echo - Voice-to-XML update loop via LLM. >> README.md

echo.
echo ✅ Project skeleton created successfully.