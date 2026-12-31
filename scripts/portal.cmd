@echo off
setlocal
pushd "%~dp0.." || exit /b 1
set "PY=.venv-s5\Scripts\python.exe"
if /i "%~1"=="setup" goto setup
if not exist "%PY%" goto usage
if /i "%~1"=="initialize" goto initialize
if /i "%~1"=="api" goto api
if /i "%~1"=="web" goto web
:usage
echo Run scripts\portal.cmd setup, initialize, api or web.
goto fail
:setup
if not exist "%PY%" (
  py -3.12 -m venv .venv-s5 || goto fail
)
"%PY%" -m pip install -r requirements-api.txt || goto fail
"%PY%" -m pip check || goto fail
call npm --prefix portal ci || goto fail
call npm --prefix portal run build || goto fail
goto done
:initialize
"%PY%" scripts\release.py backup || goto fail
"%PY%" -m api.schema || goto fail
goto done
:api
"%PY%" -m uvicorn api.main:app --host 127.0.0.1 --port 8000 || goto fail
goto done
:web
call npm --prefix portal start || goto fail
:done
popd
exit /b 0
:fail
popd
exit /b 1
