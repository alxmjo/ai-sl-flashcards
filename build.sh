#!/usr/bin/env bash
# Builds every topic into dist/IB_Math_AI_SL.apkg.
# Never change a topic's --ref once students have the deck (the subdeck ID comes from it).
set -euo pipefail
mkdir -p dist

python3 build_math_deck.py --out dist/IB_Math_AI_SL.apkg \
  --csv csv/1_number_algebra.csv          --ref 1 --name "Number and Algebra" \
  --csv csv/2_functions.csv               --ref 2 --name "Functions" \
  --csv csv/3_geometry_trig.csv           --ref 3 --name "Geometry and Trigonometry" \
  --csv csv/4_statistics_probability.csv  --ref 4 --name "Statistics and Probability" \
  --csv csv/5_calculus.csv                --ref 5 --name "Calculus"
