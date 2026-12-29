#!/usr/bin/env bash
# Copy the entire diagnostic suite before the first long render. Leave all the saved
# geometry, the audited metadata, images and the HTML report in the working tree.
set -euo pipefail
cd "$(dirname "$0")/.."
v=${1:?version required}
mkdir -p scratch
stage=$(mktemp -d "$PWD/scratch/check-$v-XXXXXX")
cp -r scripts "$stage/"
for d in data assets audio output renders scenes references docs .geo; do
    if [[ -d $d ]]; then ln -s "$PWD/$d" "$stage/$d"; fi
done
mkdir -p "$stage/scratch"
if [[ -f "scratch/$v.npz" ]]; then ln -s "$PWD/scratch/$v.npz" "$stage/scratch/$v.npz"; fi
for k in assets east west gallery;do
    : >"scratch/$v-$k.log"
    ln -s "$PWD/scratch/$v-$k.log" "$stage/scratch/$v-$k.log"
done
echo "Running diagnostic copy in $stage"
cd "$stage"
scripts/qa.sh "$v"
