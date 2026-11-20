@echo off
rem Run once as Administrator. Lets the phone server receive SIP and audio.
netsh advfirewall firewall add rule name="Exhibit SIP" dir=in action=allow protocol=UDP localport=5060 profile=any
netsh advfirewall firewall add rule name="Exhibit RTP" dir=in action=allow protocol=UDP localport=10000-10100 profile=any
echo Done.
pause
