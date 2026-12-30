@echo off
setlocal
cd /d "%~dp0"
set MODE=%1
if "%MODE%"=="" set MODE=install
adb shell rm -rf /data/local/tmp/x2cheats
adb push payload /data/local/tmp/x2cheats && adb shell sh /data/local/tmp/x2cheats/apply.sh %MODE%
adb shell rm -rf /data/local/tmp/x2cheats
pause
