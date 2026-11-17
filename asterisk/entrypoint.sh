#!/bin/sh
set -eu
: "${HOST_IP:?set HOST_IP in .env to this computer's LAN address}"
: "${SIP_PASSWORD:?set SIP_PASSWORD in .env}"
envsubst '${HOST_IP} ${SIP_PASSWORD}' < /etc/asterisk/pjsip.conf.template > /etc/asterisk/pjsip.conf
chown asterisk:asterisk /etc/asterisk/pjsip.conf
chmod 640 /etc/asterisk/pjsip.conf
mkdir -p /var/run/asterisk /var/log/asterisk /var/spool/asterisk
chown -R asterisk:asterisk /var/run/asterisk /var/log/asterisk /var/spool/asterisk
exec asterisk -f -vvv -U asterisk -G asterisk
