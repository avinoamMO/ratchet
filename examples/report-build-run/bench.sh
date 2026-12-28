#!/bin/sh
# usage: bench.sh <runs> <input> <output>; prints one "real" time per run, then the median
n=$1; in=$2; out=$3; : > /tmp/gl-bench.$$
for i in $(seq $n); do /usr/bin/time -p python3 build.py "$in" "$out" 2>&1 | awk '/^real/{print $2}' | tee -a /tmp/gl-bench.$$; done
sort -n /tmp/gl-bench.$$ | awk '{a[NR]=$1} END{print "median", a[int((NR+1)/2)], "min", a[1], "max", a[NR]}'; rm /tmp/gl-bench.$$
