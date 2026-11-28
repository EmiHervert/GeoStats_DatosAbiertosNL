@echo off
rem ============================================================================
rem  Pipeline completo (Windows): captura -> dashboard_data.json -> dashboard_final.html
rem
rem  Uso (desde CMD, en la carpeta raiz del proyecto):
rem    actualizar_dashboard.bat [contrasena] [--solo-dashboard] [opciones del scraper]
rem
rem  Ejemplos:
rem    actualizar_dashboard.bat
rem    actualizar_dashboard.bat MiContrasena
rem    actualizar_dashboard.bat MiContrasena --max-archivos 10
rem    actualizar_dashboard.bat MiContrasena --grupo "Salud"
rem    actualizar_dashboard.bat MiContrasena --solo-dashboard
rem
rem  - Si no das contrasena, se usa "geostats2025".
rem  - --solo-dashboard salta la captura y usa los CSV que ya estan en la carpeta.
rem  - Cualquier otra opcion se pasa tal cual a actualizar_datos.py.
rem ============================================================================
setlocal enabledelayedexpansion
cd /d "%~dp0"

set "PASSWORD=%~1"
if "%PASSWORD%"=="" set "PASSWORD=geostats2025"
set "EXTRA="
set "SKIP=0"
if not "%~1"=="" shift

:loop
if "%~1"=="" goto endloop
if /I "%~1"=="--solo-dashboard" (
    set "SKIP=1"
) else (
    set "EXTRA=!EXTRA! %1"
)
shift
goto loop
:endloop

if "%SKIP%"=="1" (
    echo == 1/3: se omite la captura, se usan los CSV existentes ==
) else (
    echo == 1/3: capturando catalogo y diccionarios del portal ==
    python actualizar_datos.py !EXTRA!
    if errorlevel 1 (
        echo.
        echo ERROR: fallo la captura. Revisa tu conexion a internet y que Python este instalado.
        exit /b 1
    )
)

echo.
echo == 2/3: armando dashboard_data.json ==
cd dash
python generar_dashboard_data.py --catalogo ..\catalogo_datos.csv --variables ..\tabla_variables.csv --salida dashboard_data.json
if errorlevel 1 (
    echo.
    echo ERROR: no se pudo generar dashboard_data.json. Verifica que existan catalogo_datos.csv y tabla_variables.csv.
    exit /b 1
)

echo.
echo == 3/3: armando dashboard_final.html ==
if not exist node_modules (
    echo Instalando dependencias de Node por primera vez...
    call npm install
    if errorlevel 1 (
        echo.
        echo ERROR: npm install fallo. Verifica que Node.js este instalado.
        exit /b 1
    )
)
node build.js "%PASSWORD%"
if errorlevel 1 (
    echo.
    echo ERROR: no se pudo armar dashboard_final.html.
    exit /b 1
)

echo.
echo Listo: %CD%\dashboard_final.html
endlocal
