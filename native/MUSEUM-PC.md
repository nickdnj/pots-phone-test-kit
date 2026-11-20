# Museum PC deployment (private cable, no router)

Plan from Nick, 2026-11-20: an old PC stands next to the phone. Its spare network
card is cabled straight to the HT801. The PC runs `sipplay.py`; nothing touches
the museum network.

```
 [rotary phone] --RJ11-- [HT801 FXS]      [HT801 ethernet] ==cable== [PC network card]
                                           192.168.10.2                 192.168.10.1
```

## Why fixed addresses
There is no router, so nothing hands out addresses. Both ends get fixed ones:
PC 192.168.10.1 (mask 255.255.255.0, no gateway), HT801 192.168.10.2. A straight
patch cable is fine (the HT801 and any NIC from the last 20 years auto-cross).

## Steps (in this order, so you never lose access to the device)
1. **Test on the home network first.** Copy `native/` and `audio/` to the PC, run
   `python3 native/sipplay.py --host-ip <PC's address on the LAN>`. On the HT801
   (FXS Port > General) set Primary SIP Server to that address, save and apply.
   Lift the handset: you should hear the full sequence. Same test as the Mac.
2. **Prepare the PC.** Give its NIC the fixed address 192.168.10.1/24 (see below).
   Make `sipplay.py` start at boot (see below). Reboot once to prove it.
3. **Switch the HT801.** While it is still on the home LAN, on its web page set
   Network Settings to a static IP: 192.168.10.2, mask 255.255.255.0, gateway
   192.168.10.1, DNS 192.168.10.1, and set Primary SIP Server 192.168.10.1.
   (UNVERIFIED: the exact field names on the HT801V2 page; check before saving.)
   Save and apply. It drops off the home LAN at this point: expected.
4. **Cable it.** Unplug the PC from the home network, run the patch cable PC to
   HT801, power-cycle the HT801, lift the handset.
5. **If it is silent:** plug a laptop into the same cable set to 192.168.10.50,
   open http://192.168.10.2 to fix the device, or look at the server window.

## PC network address
- Windows: Settings > Network > Ethernet (the card) > IP assignment: Manual.
  IPv4 192.168.10.1, subnet 255.255.255.0, leave gateway and DNS empty.
  Allow Python through the Windows firewall for UDP (ports 5060 and 10000-10100)
  on the Private network profile; set the private link's profile to Private.
- Linux (NetworkManager): `nmcli con mod "<wired connection>" ipv4.method manual ipv4.addresses 192.168.10.1/24 ipv4.gateway "" && nmcli con up "<wired connection>"`
- Mac: System Settings > Network > Ethernet > Details > TCP/IP > Manually.

## Start at boot
- Windows: Task Scheduler > Create Task > Trigger "At startup", Action
  `python.exe C:\exhibit\native\sipplay.py --host-ip 192.168.10.1`, run whether
  the user is logged in or not.
- Linux: systemd unit `/etc/systemd/system/exhibit.service`:
  ```
  [Unit]
  After=network-online.target
  [Service]
  ExecStart=/usr/bin/python3 /opt/exhibit/native/sipplay.py --host-ip 192.168.10.1
  Restart=always
  [Install]
  WantedBy=multi-user.target
  ```
  then `systemctl enable --now exhibit`.

## Limits of this server (bench-grade)
No authentication (fine on a private two-device cable), no ringing, plays the
sequence once per pickup and hangs up. It needs only Python (written for 3.8+, tested on 3.12 only) and no other packages.
