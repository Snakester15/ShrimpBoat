#!/bin/sh
set -e
cd /root/sbc
git pull origin main
rc-service sbcbot restart