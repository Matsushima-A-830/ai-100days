#!/bin/bash
# n-cpu-moe sweep: for each value, record peak VRAM (minus idle baseline) and llama-bench pp512/tg128
M=${MODEL:-model/UD-IQ1_S/Qwen4-35B-A3B-UD-IQ1_S-00001-of-00002.gguf}  # run from experiments/day-070
B=${LLAMA_BENCH:-llama.cpp/build-cuda/bin/llama-bench}  # path to llama-bench (CUDA build)
for n in 0 10 20 30 41; do
  base=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits)
  nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -lms 200 > vram-$n.log &
  SMI=$!
  $B -m $M -ngl 99 -ncmoe $n -p 512 -n 128 -r 3 -t 8 -o csv > bench-$n.csv 2> bench-$n.err
  rc=$?
  kill $SMI
  peak=$(sort -n vram-$n.log | tail -1)
  echo "ncmoe=$n rc=$rc baseline=${base}MiB peak=${peak}MiB delta=$((peak-base))MiB"
done
