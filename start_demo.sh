#!/bin/sh
set -e
cd "$(dirname "$0")"
printf "%s\n" "Demo im Browser: http://localhost:8000/?demo=1"
python3 -m http.server 8000 --directory docs
