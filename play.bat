@echo off
REM Launch the current Catacomb Abyss build straight into a level (the menu /
REM New Game flow isn't wired up yet). Override the map by passing your own,
REM e.g.:  play.bat +map map05     (map01..map23 exist; map01 = Towne Cemetery)
cd /d "%~dp0"
REM freelook off: the original is a flat raycaster with no vertical aim, so the
REM mouse only turns (yaw), matching ControlMovement.
"engine\uzdoom\uzdoom.exe" -iwad "dist\catacomb.ipk3" -config "dist\playtest.ini" +map map01 +screenblocks 11 +freelook 0 %*
