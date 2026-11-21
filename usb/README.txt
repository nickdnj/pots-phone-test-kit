POTS EXHIBIT PHONE - USB INSTALL STICK
=======================================

Lift the handset of a vintage phone -> dial tone, dialing, then Nick's story with
modem sounds. Everything on this stick works with NO internet.

How it is wired
---------------
  [vintage phone] --phone cord--> [HT801 "PHONE" jack]
  [HT801 "INTERNET" jack] --network cable--> [PC network port]   (that cable only, no router)
  PC port = 192.168.10.1      HT801 = 192.168.10.2

The PC plays nothing through its own speakers or sound card: the sound goes down the
network cable and the HT801 turns it into the phone line.

1. INSTALL ON THE PC (once)
---------------------------
  a. Copy this whole folder to the PC (or run it straight from the stick).
  b. Right-click INSTALL.bat -> "Run as administrator".
  c. When it lists network ports, type the name of the port cabled to the HT801
     (usually "Ethernet" or "Ethernet 2"), or just press Enter for the suggestion.
     Do NOT pick the PC's normal internet/Wi-Fi connection.
  d. It copies everything to C:\exhibit, opens the firewall for the phone box only,
     gives that port the address 192.168.10.1 and makes the exhibit start every time
     the PC is switched on (no login needed), and stops the PC going to sleep.

2. SET UP THE HT801 (once)
--------------------------
  The HT801 needs a fixed address so it can find the PC with no router.
  Easiest: do this while the HT801 is still on a normal network where you can reach
  its web page, then move the cable to the PC.
    Port Settings > FXS PORT > General Settings
       Primary SIP Server 192.168.10.1 ............ Save and Apply
    Network Settings > Ethernet Settings
       IPv4 Address Type: Statically configured
       IP Address 192.168.10.2   Subnet Mask 255.255.255.0
       Default Router 192.168.10.1   DNS Server 1 192.168.10.1
       Save and Apply, then OK to "Reboot now?"
    (already set from bench testing: Off-hook Auto-Dial 100, PCMU codec first, silence suppression off,
     fax mode Pass-Through, Re-INVITE after fax tone off, SIP registration on)
  Then move the HT801's INTERNET cable to the PC. Its page is now http://192.168.10.2,
  reachable from the exhibit PC only. Verified 2026-11-21 on a Windows 10 laptop.

  If the HT801 gets lost: hold its RESET button 7 seconds = factory reset (back to DHCP,
  admin password back to the one on its label). Then redo step 2 from a normal network.
  Note: a rotary phone cannot use the HT801's *** voice menu (no star key); bring a
  touch-tone phone if you need that menu.

3. TEST
-------
  Double-click C:\exhibit\test-call.bat  -> should say PASS (tests the PC alone).
  Double-click C:\exhibit\show-log.bat   -> live log. Lift the handset; you should see
     INVITE for '100' ... playing dial-tone ... playing pickup ... BYE.
  Within a minute of power-up you should also see "REGISTER from ('192.168.10.2', ...)".

Trouble
-------
  No REGISTER in the log ... cable not in the right port, HT801 not on 192.168.10.2,
                             or Primary SIP Server wrong. On the PC: ping 192.168.10.2
  test-call.bat FAILS ...... exhibit not running: reboot the PC, or run C:\exhibit\start-exhibit.bat
  Silence on the handset ... check the log says "received N from phone" with N > 0
  Remove everything ........ right-click UNINSTALL.bat -> Run as administrator

What is on this stick
---------------------
  INSTALL.bat / install.ps1 ...... the installer
  UNINSTALL.bat / uninstall.ps1 .. removes it again
  exhibit\ ....................... the exhibit (copied to C:\exhibit)
  python\amd64, python\win32 ..... Python 3.8.10, no install needed (64- and 32-bit Windows)
  extras\python-3.12.10*.exe ..... full Python installers, spare, only if ever needed
  extras\docs\ ................... Grandstream HT801 V2 admin and user guides (PDF)
  extras\source\ ................. the full project source, to change things on site
  MANIFEST.txt ................... version and file checksums
