#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
node scene/check.cjs
node scene/clip_test.cjs
node core/vision_test.cjs
cc -std=c11 -pedantic -Wall -Wextra -Werror sdk/example.c -o "$tmp/policy-c"
c++ -x c++ -std=c++17 -pedantic -Wall -Wextra -Werror sdk/example.c -o "$tmp/policy-cpp"
node sdk/tests.cjs "$tmp/policy-c" "$tmp/policy-cpp"
