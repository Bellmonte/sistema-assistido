@echo off
setlocal
chcp 65001 >nul 2>&1
title Conferência do sistema-assistido

rem  Só lê. Confere o que o caderno precisa nesta máquina e devolve OK, FALTA ou AVISO, com o
rem  comando de correção ao lado. O Python é conferido aqui; o resto é do verificar.py, que
rem  também roda direto em qualquer sistema:
rem    python .claude/scripts/manutencao/verificar.py

set "RAIZ=%~dp0"

echo.
echo  ============================================================
echo    sistema-assistido - conferência
echo  ============================================================
echo.
echo  Isto não muda nada. Só olha e conta o que está de pé.

echo.
echo   [1] Python
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)" >nul 2>&1
if errorlevel 1 goto :sem_python
for /f "tokens=2" %%v in ('python --version 2^>^&1') do echo       OK, versão %%v
python -B "%RAIZ%.claude\scripts\manutencao\verificar.py" --do-cmd
goto :fim

:sem_python
echo       FALTA. Sem o Python 3.8 ou mais novo os hooks não rodam e
echo       o resto da conferência não tem como continuar.
echo         Instale com:  winget install --id Python.Python.3.12 --exact --source winget
echo         ou rode o instalar.cmd desta pasta, que oferece fazer isso.
echo.
echo   Se não souber o que fazer, abra o Claude Code nesta pasta e diga:
echo   "roda o verificar e me explica o que falta".

:fim
echo.
if not "%~1"=="--interno" pause
endlocal
