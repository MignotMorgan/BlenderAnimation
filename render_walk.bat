@echo off
rem Rend la marche de l'homme et de la femme avec toutes leurs couches
rem (ombre, corps, pièces d'équipement présentes dans characters\*.blend).
rem Pour un autre emplacement de Blender, définir la variable BLENDER avant de lancer.
rem Le journal complet est écrit dans output\render_walk.log.
setlocal enabledelayedexpansion
if "%BLENDER%"=="" set "BLENDER=C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
set "ROOT=%~dp0"
set "LOG=%ROOT%output\render_walk.log"

if not exist "%BLENDER%" (
    echo Blender introuvable : "%BLENDER%"
    pause
    exit /b 1
)
if not exist "%ROOT%output" mkdir "%ROOT%output"
echo Debut %DATE% %TIME% > "%LOG%"

for %%C in (femme homme) do (
    if not exist "%ROOT%characters\%%C.blend" (
        echo Personnage introuvable : characters\%%C.blend
        echo Personnage introuvable : %%C >> "%LOG%"
    ) else (
        echo Rendu de %%C en cours, cela peut prendre plusieurs minutes...
        echo ==== %%C debut !TIME! >> "%LOG%"
        "%BLENDER%" --background --python "%ROOT%render_sprites.py" -- --source "%ROOT%characters\%%C.blend" --animation Walk_Loop --character %%C --device GPU --samples 32 --license "CC0 1.0" >> "%LOG%" 2>&1
        echo ==== %%C fin, code !ERRORLEVEL! >> "%LOG%"
    )
)

echo Fin %DATE% %TIME% >> "%LOG%"
echo.
echo Termine. Apercus : output\femme\Walk_Loop\preview.html et output\homme\Walk_Loop\preview.html
pause
