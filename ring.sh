#!/bin/sh
# Make the HT801 ring; on pickup the "pickup experience" (extension 100) plays.
# Usage: ./ring.sh [extension]   (default 100)
docker exec pots-phone-asterisk asterisk -rx "channel originate PJSIP/ht801 extension ${1:-100}@exhibit"
