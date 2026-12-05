#!/usr/bin/env bash
# Rebuilds and re-verifies everything that does not need AnyLogic, from the project root:
#   compile kernel (Java 11+), unit tests, dataset + parameter tables, 30 paired replications,
#   sensitivity sweep, pick logs, statistical analysis, ALP generation and stub compilation.
# Usage: bash scripts/run_all.sh        (needs a JDK 11+ and Python 3 with numpy, pandas, scipy, matplotlib)
set -euo pipefail
cd "$(dirname "$0")/.."
B=build/classes
mkdir -p "$B"
javac --release 11 -d "$B" model/java/*.java tools/Snapshot.java
java -cp "$B" CoreTests
java -cp "$B" RunExperiments dataset 2026 data/synthetic_items_500.csv
python3 scripts/generate_dataset.py --seed 2026 --out build/py_dataset.csv
cmp build/py_dataset.csv data/synthetic_items_500.csv && echo "Python and Java dataset generators agree (seed 2026)"
java -cp "$B" RunExperiments params data
java -cp "$B" RunExperiments replicate 30 1 1000 results
java -cp "$B" RunExperiments sensitivity 10 1001 1000 results/sensitivity_results.csv
java -cp "$B" RunExperiments picklog 1 1000 results/run_logs
(cd scripts && python3 analyze_results.py --in ../results --out ../results --params ../data/detection_parameters.csv --figures)
python3 tools/build_alp.py
if [ -d build/Alpyne ]; then python3 tools/check_alp_schema.py model/RoboticBinPicking.alp build/Alpyne/examples/*/*.alp; else echo "(optional) git clone --depth 1 https://github.com/the-anylogic-company/Alpyne build/Alpyne  to enable the ALP format check"; fi
mkdir -p build/stubcheck/out
javac --release 11 -d build/stubcheck/out build/stubcheck/Main.java
(cd build/stubcheck && java -cp out Main ../../data/synthetic_items_500.csv)
rm -rf build/results
echo "All steps completed."
