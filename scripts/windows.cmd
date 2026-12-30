@echo off
setlocal
pushd "%~dp0.." || exit /b 1
set "PY=.venv-rc41\Scripts\python.exe"
if /i "%~1"=="setup" goto setup
if not exist "%PY%" goto usage
if /i "%~1"=="backup" goto backup
if /i "%~1"=="upgrade" goto upgrade
if /i "%~1"=="start" goto start
if /i "%~1"=="test" goto test
:usage
echo Run scripts\windows.cmd setup, test, backup, upgrade or start.
popd
exit /b 1
:setup
if not exist "%PY%" (
  py -3.12 -m venv .venv-rc41 || goto fail
)
"%PY%" -m pip install -r requirements.txt || goto fail
"%PY%" -m pip check || goto fail
:test
set "PYTHONPATH=%CD%"
"%PY%" -m unittest discover -s tests || goto fail
"%PY%" tests\smoke_sprint4.py || goto fail
"%PY%" tests\routes41.py || goto fail
goto done
:backup
"%PY%" scripts\release.py backup || goto fail
goto done
:upgrade
"%PY%" scripts\release.py upgrade || goto fail
goto done
:start
"%PY%" -m streamlit run app.py --server.address 127.0.0.1 || goto fail
:done
popd
exit /b 0
:fail
echo Operation failed. Check the preceding output.
popd
exit /b 1
