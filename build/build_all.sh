#!/bin/sh
# Full rebuild of the site from the files in this folder.
#   Tokyo Seika calendar -> merge 大田市場 monthly statistics -> other-market rows + cmp.json -> readings -> index.html
# Run from anywhere: sh build/build_all.sh
set -e
export PYTHONHASHSEED=0   # same output on every run
cd "$(dirname "$0")"
python build_data.py >/dev/null
python build_tokyo.py >b_tokyo.log; head -1 b_tokyo.log
python build_cmp.py >b_cmp.log; sed -n 2p b_cmp.log
python build_origin.py
python romaji.py >/dev/null
python make_index.py
node --check t.js
python audit.py >audit.log; grep -E "覆蓋率|完全冇對應組" audit.log
