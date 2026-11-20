@echo off
rem Starts the exhibit phone server and restarts it if it ever stops.
rem Edit HOSTIP if the PC's address on the private cable is not 192.168.10.1.
set HOSTIP=192.168.10.1
cd /d "%~dp0\..\.."
:loop
python native\sipplay.py --host-ip %HOSTIP%
timeout /t 3 >nul
goto loop
