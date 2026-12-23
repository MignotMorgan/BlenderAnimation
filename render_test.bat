@echo off
rem Banc d'essai : rend la marche du mannequin Quaternius en 8 directions.
rem Pour un autre emplacement de Blender, définir la variable BLENDER avant de lancer.
setlocal
if "%BLENDER%"=="" set "BLENDER=C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
set "SOURCE=%~dp0sources\quaternius\Universal Animation Library[Standard]\Unreal-Godot\UAL1_Standard.glb"

if not exist "%BLENDER%" (
    echo Blender introuvable : "%BLENDER%"
    pause
    exit /b 1
)
if not exist "%SOURCE%" (
    echo Fichier source introuvable : "%SOURCE%"
    echo Decompresser l'archive Quaternius dans sources\quaternius.
    pause
    exit /b 1
)

"%BLENDER%" --background --python-exit-code 1 --python "%~dp0render_sprites.py" -- --source "%SOURCE%" --animation Walk_Loop --character mannequin --device GPU --license "CC0 1.0"
echo.
echo Apercu : output\mannequin\Walk_Loop\preview.html
pause
