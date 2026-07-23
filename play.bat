@echo off
REM Launch Catacomb Abyss normally: title screen -> main menu -> New Game ->
REM the Novice/Warrior challenge. To jump straight to a level for testing,
REM pass a map, e.g.:  play.bat +map map05   (map01..map23; map01 = Towne Cemetery)
cd /d "%~dp0"
"engine\uzdoom\uzdoom.exe" -iwad "dist\catacomb.ipk3" -config "dist\playtest.ini" %*
