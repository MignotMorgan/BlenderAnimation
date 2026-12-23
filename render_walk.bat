@echo off
rem Rend la marche et les deux animations d'epee de l'homme et de la femme, avec
rem toutes leurs couches (ombre, corps, pieces d'equipement de characters\*.blend).
rem Pendant la marche les objets tenus sont ranges ; ils sont en main pour l'epee.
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
        for %%A in (Walk_Loop Sword_Idle Sword_Attack) do (
            echo Rendu de %%C, %%A en cours, cela peut prendre plusieurs minutes...
            echo ==== %%C %%A debut !TIME! >> "%LOG%"
            "%BLENDER%" --background --python-exit-code 1 --python "%ROOT%render_sprites.py" -- --source "%ROOT%characters\%%C.blend" --animation %%A --character %%C --device GPU --samples 32 --license "CC0 1.0" >> "%LOG%" 2>&1
            set "CODE=!ERRORLEVEL!"
            echo ==== %%C %%A fin, code !CODE! >> "%LOG%"
            if not "!CODE!"=="0" echo ECHEC de %%C, %%A : voir output\render_walk.log
        )
    )
)

echo Fin %DATE% %TIME% >> "%LOG%"
echo.
echo Termine. Apercus : output\femme\ et output\homme\, un dossier par animation, fichier preview.html
pause
