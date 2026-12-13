#! /bin/bash

# set -e: exit on first error   set -x: print each command
set -ex

PORT=1146
BASE="http://localhost:$PORT"

# flake8 catches syntax errors / undefined names before we hit the routes
flake8 --ignore=E501,F401 services/web

# -f makes curl FAIL on any HTTP >= 400, so a 500 in a route fails the test
# (plain curl returns 0 even on a 500, which would hide a broken route)
CURL="curl -fsS"

# every route must respond without a server error
$CURL "$BASE/"
$CURL "$BASE/login"
$CURL "$BASE/logout"
$CURL "$BASE/create_account"
$CURL "$BASE/create_message"
$CURL "$BASE/search"

# search with queries (? and & are glob chars -> quote the whole URL)
$CURL "$BASE/search?q=test"
$CURL "$BASE/search?q=hello%20world"
$CURL "$BASE/search?q=the&page=2"

echo "ALL ROUTES OK"
