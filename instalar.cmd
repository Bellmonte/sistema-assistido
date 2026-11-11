@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul 2>&1
title Instalação do sistema-assistido

rem  Instalação por duplo clique, para Windows. Confere e prepara o que o caderno precisa nesta
rem  máquina, sem mexer no seu conteúdo. Pode rodar quantas vezes quiser: o que já está pronto
rem  é pulado. No Linux e no Mac o caminho é o manual do README.

set "RAIZ=%~dp0"
cd /d "%RAIZ%"

echo.
echo  ============================================================
echo    sistema-assistido - instalação
echo  ============================================================
echo.
echo  Isto prepara o caderno nesta máquina, em seis passos. Nada do
echo  seu trabalho é tocado, e o que já estiver pronto é pulado.
echo.
pause

echo.
echo  ------------------------------------------------------------
echo   1 de 6 - Procurando o Python
echo  ------------------------------------------------------------
rem  "where python" acha também o atalho da loja, que não é Python de verdade. Por isso a
rem  conferência é rodar o Python e pedir a versão mínima.
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)" >nul 2>&1
if errorlevel 1 goto :sem_python
for /f "tokens=2" %%v in ('python --version 2^>^&1') do set "PYVER=%%v"
echo   Python %PYVER% encontrado.
goto :passo_git

:sem_python
echo.
echo   O Python não está instalado, está numa versão antiga demais
echo   (antes da 3.8), ou está instalado sem o atalho no PATH.
echo   Os hooks do caderno são scripts Python, então ele é necessário.
echo.
where winget >nul 2>&1
if errorlevel 1 goto :python_na_mao
echo   Este Windows tem o instalador automático. Posso instalar o
echo   Python 3.12 agora, sem você precisar abrir o site.
echo.
echo   Aperte uma tecla para instalar, ou feche esta janela para
echo   fazer na mão.
echo.
pause
echo.
echo   Instalando o Python 3.12. Pode demorar alguns minutos...
echo.
winget install --id Python.Python.3.12 --exact --source winget --accept-package-agreements --accept-source-agreements
if errorlevel 1 (
  echo.
  echo   A instalação automática não deu certo.
  goto :python_na_mao
)
echo.
echo   Python instalado.
echo.
echo   AGORA FECHE ESTA JANELA E RODE O instalar.cmd DE NOVO.
echo.
echo   O Windows só enxerga um programa recém-instalado numa janela
echo   nova. Nada deu errado.
echo.
pause
exit /b 0

:python_na_mao
echo.
echo   O que fazer na mão:
echo.
echo     1. Abra o site  python.org/downloads  e baixe o Python 3.12.
echo.
echo     2. Na PRIMEIRA tela do instalador, marque a caixa
echo        "Add Python to PATH" antes de clicar em instalar.
echo        Sem essa caixa marcada, os hooks não rodam.
echo.
echo     3. Feche esta janela, abra de novo e rode este arquivo
echo        outra vez.
echo.
echo   Se travar, abra o Claude Code nesta pasta e diga:
echo   "o instalar.cmd falhou no passo 1".
echo.
pause
exit /b 1

:passo_git
echo.
echo  ------------------------------------------------------------
echo   2 de 6 - Procurando o Git
echo  ------------------------------------------------------------
git --version >nul 2>&1
if not errorlevel 1 (
  for /f "tokens=3" %%v in ('git --version') do echo   Git %%v encontrado.
  goto :passo_claude
)
echo   O Git não está instalado. O caderno funciona sem ele, mas
echo   perde o histórico, a sincronização entre máquinas e a trava
echo   que barra segredo no commit.
echo.
where winget >nul 2>&1
if errorlevel 1 (
  echo   Instale pelo site  git-scm.com  e rode este arquivo de novo.
  set "SEM_GIT=1"
  goto :passo_claude
)
echo   Aperte uma tecla para instalar o Git agora, ou feche esta
echo   janela para seguir sem ele.
echo.
pause
winget install --id Git.Git --exact --source winget --accept-package-agreements --accept-source-agreements
if errorlevel 1 (
  echo.
  echo   A instalação automática não deu certo. Instale pelo site
  echo   git-scm.com e rode este arquivo de novo. Se travar, abra o
  echo   Claude Code nesta pasta e diga: "o instalar.cmd falhou no passo 2".
  set "SEM_GIT=1"
  goto :passo_claude
)
echo.
echo   Git instalado. Feche esta janela e rode o instalar.cmd de novo,
echo   para o Windows enxergar o Git numa janela nova.
echo.
pause
exit /b 0

:passo_claude
echo.
echo  ------------------------------------------------------------
echo   3 de 6 - Procurando o Claude Code
echo  ------------------------------------------------------------
where claude >nul 2>&1
if errorlevel 1 (
  echo   Não achei o comando claude. Se você usa o aplicativo do
  echo   Claude Code, está tudo bem e pode seguir.
  echo.
  echo   Para instalar pelo terminal, abra o PowerShell e rode:
  echo     irm https://claude.ai/install.ps1 ^| iex
) else (
  echo   Claude Code encontrado.
)

echo.
echo  ------------------------------------------------------------
echo   4 de 6 - Ligando a trava de segredo no commit
echo  ------------------------------------------------------------
if defined SEM_GIT (
  echo   Pulei, porque o Git não está instalado.
  goto :passo_config
)
if not exist "%RAIZ%.git" (
  echo   Esta pasta ainda não é um repositório git. O caderno funciona
  echo   assim, sem histórico e sem a trava. Para ligar, abra um
  echo   terminal nesta pasta, rode  git init  e depois este arquivo
  echo   de novo.
  goto :passo_config
)
git -C "%RAIZ%." config core.hooksPath .githooks
if errorlevel 1 (
  echo   Não consegui ligar. Abra o Claude Code nesta pasta e diga:
  echo   "o instalar.cmd falhou no passo 4".
) else (
  echo   Trava ligada: o commit com cara de segredo é barrado.
)

:passo_config
echo.
echo  ------------------------------------------------------------
echo   5 de 6 - Configuração desta máquina
echo  ------------------------------------------------------------
if exist "%RAIZ%sistema\config.local.json" (
  echo   sistema\config.local.json já existe. Mantido como está.
) else (
  copy /Y "%RAIZ%sistema\config.local.exemplo.json" "%RAIZ%sistema\config.local.json" >nul
  if errorlevel 1 (
    echo   Não consegui criar o sistema\config.local.json. Abra o
    echo   Claude Code nesta pasta e diga: "o instalar.cmd falhou no passo 5".
  ) else (
    echo   Criei o sistema\config.local.json, fora do git. É nele que
    echo   vai o que muda de uma máquina para outra.
  )
)
if exist "%USERPROFILE%\.claude\CLAUDE.md" (
  echo   A persona global ~\.claude\CLAUDE.md já existe. Mantida.
) else (
  if not exist "%USERPROFILE%\.claude" mkdir "%USERPROFILE%\.claude"
  copy /Y "%RAIZ%conhecimento\modelos\CLAUDE-global.md" "%USERPROFILE%\.claude\CLAUDE.md" >nul
  if errorlevel 1 (
    echo   Não consegui copiar a persona global. Copie na mão
    echo   conhecimento\modelos\CLAUDE-global.md para ~\.claude\CLAUDE.md.
  ) else (
    echo   Copiei a persona global para ~\.claude\CLAUDE.md. Troque os
    echo   campos entre ^<^> pelo seu nome e jeito de trabalhar.
  )
)

echo.
echo  ------------------------------------------------------------
echo   6 de 6 - Conferindo
echo  ------------------------------------------------------------
call "%RAIZ%verificar.cmd" --interno

echo.
echo  ============================================================
echo    Instalação terminada.
echo  ============================================================
echo.
echo  O próximo passo é abrir o Claude Code nesta pasta e pedir
echo  /abrir-demanda colando o texto de um chamado. O GUIA.md diz o
echo  que fazer em cada situação, em uma página.
echo.
echo  Se algum passo acima falhou, abra o Claude Code nesta pasta e
echo  diga em que passo foi, por exemplo: "o instalar.cmd falhou no
echo  passo 4". Ele lê este arquivo e resolve com você.
echo.
pause
endlocal
