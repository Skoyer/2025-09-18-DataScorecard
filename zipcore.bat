@echo off
setlocal

:: Zips the core components (including views) for LLM analysis

set ZIP_FILE=datascorecard_llm_analysis.zip

:: Core files to include
set "FILES_TO_ZIP=app.py config.yml requirements.txt README.md"

:: Core directories to include (added views, static, services)
set "DIRS_TO_ZIP=controllers models services views static"

echo Creating %ZIP_FILE%...

:: Prefer tar (present on modern Windows), fall back to PowerShell if missing
where tar >nul 2>&1
if %ERRORLEVEL%==0 (
  tar -acf "%ZIP_FILE%" %FILES_TO_ZIP% %DIRS_TO_ZIP%
) else (
  echo tar not found, using PowerShell Compress-Archive...
  powershell -NoProfile -Command "Compress-Archive -Path @('app.py','config.yml','requirements.txt','README.md','controllers','models','services','views','static') -DestinationPath '%CD%\\%ZIP_FILE%' -Force"
)

echo.
echo Successfully created %ZIP_FILE% with:
for %%F in (%FILES_TO_ZIP%) do echo - %%F
for %%D in (%DIRS_TO_ZIP%) do echo - %%D/
echo.
echo Done.

endlocal