@echo off
rem Runs the exhibit forever; restarts it 3 s after any crash. Started at boot by the
rem "POTS Exhibit Phone" scheduled task (as SYSTEM, no window). Output: C:\exhibit\exhibit.log
cd /d C:\exhibit
:loop
if exist exhibit.log for %%A in (exhibit.log) do if %%~zA GTR 2000000 move /y exhibit.log exhibit-old.log >nul
echo %date% %time% starting exhibit >> exhibit.log
"C:\exhibit\python\python.exe" -u native\sipplay.py --host-ip 192.168.10.1 --audio audio >> exhibit.log 2>&1
echo %date% %time% exhibit stopped, restarting in 3 s >> exhibit.log
ping -n 4 127.0.0.1 >nul
goto loop
