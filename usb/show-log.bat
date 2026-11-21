@echo off
title POTS exhibit phone - live log (close this window any time; the exhibit keeps running)
powershell -NoProfile -Command "Get-Content C:\exhibit\exhibit.log -Tail 30 -Wait"
