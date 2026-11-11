@echo off
setlocal
chcp 65001 >nul 2>&1
title Atualização do sistema-assistido

rem  Troca a FERRAMENTA sem encostar no CONTEÚDO. A fronteira entre as duas está em
rem  sistema\ferramenta.json. A versão nova vem do remoto git "upstream", se existir, ou do zip
rem  da branch principal no GitHub. Backup datado em local\backup-ferramenta\ antes de trocar.
rem
rem  Uso:  duplo clique, ou  atualizar.cmd [--simular] [--de PASTA] [--zip ARQUIVO]
rem
rem  Todo o resto mora num bloco entre parênteses de propósito. O cmd lê um .cmd linha a linha
rem  enquanto executa, e este arquivo é trocado no meio da atualização; um bloco é lido inteiro
rem  antes de rodar, então a troca não embaralha o que vem depois.

set "RAIZ=%~dp0"
cd /d "%RAIZ%"

(
  echo.
  echo  ============================================================
  echo    sistema-assistido - atualização da ferramenta
  echo  ============================================================
  echo.
  echo   O que pode ser substituído é a ferramenta: skills, agentes,
  echo   hooks, scripts e os .cmd, listados em sistema\ferramenta.json.
  echo.
  echo   O que NÃO é tocado é o seu trabalho: demandas, diario,
  echo   conhecimento, gerencial, contexto, local e espelho.
  echo.
  echo   CLAUDE.md, README.md e sistema\config.json ficam como estão,
  echo   com a versão nova guardada ao lado como .novo para comparar.
  echo.
  echo   Antes de aplicar, o plano aparece na tela e você confirma.
  echo.
  python -c "import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)" >nul 2>&1
  if errorlevel 1 (
    echo   FALTA o Python 3.8 ou mais novo. Rode o instalar.cmd antes.
  ) else (
    python -B "%RAIZ%.claude\scripts\manutencao\atualizar.py" %*
    if errorlevel 1 (
      echo.
      echo   A atualização não terminou. Se não souber o que fazer, abra o
      echo   Claude Code nesta pasta e diga: "o atualizar.cmd falhou",
      echo   colando a mensagem acima.
    )
  )
  echo.
  pause
  endlocal
  exit /b
)
