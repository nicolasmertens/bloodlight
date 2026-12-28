#!/bin/sh
set -eu
cd "$(dirname "$0")"
blood --version | grep -F 'blood 0.0.23 '
blood check
blood lint
blood test
mkdir -p build
blood build light.main --release -o build/light
python3 tests/reference.py build/light
python3 tests/suggestions.py build/light
python3 tests/client.py build/light
