#!/bin/bash
# Full rerun from stages.txt: "<stage> <log name> <script and arguments>". Jobs of one stage do not depend on each other.
# PY = python interpreter. Usage: bash run_all.sh 2 3 4
export OMP_NUM_THREADS=2 PYTHONUTF8=1 PYTHONIOENCODING=utf8 PY=${PY:-python}; mkdir -p log
run(){ s=$1; n=$2; shift 2; t=$SECONDS; if "$PY" "$@" > log/$n.log 2>&1; then echo "ok   $n"; else echo "FAIL $n"; fi; }; export -f run
for k in "$@"; do case $k in 1|2) j=5;; 3) j=1;; *) j=2;; esac; t=$SECONDS; tr -d '\r' < stages.txt | grep "^$k " | xargs -P $j -I{} bash -c 'run {}'; echo "stage $k done, $((SECONDS-t)) s"; done
