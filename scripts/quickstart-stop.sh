#!/usr/bin/env bash
set +x
set -euo pipefail

ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
PROJECT_DIR="$ROOT/quickstart"
WORKSHOP=swift-mcp-quickstart
client=$WORKSHOP/copilot

fail() {
    printf '%s\n' "$1" >&2
    exit 1
}

# Swift and GitHub credentials stay out of the Workshop CLI's environment.
workshop_cmd() (
    unset "${!OS_@}" "${!ST_@}" "${!SWIFT_MCP_@}" "${!SWIFTCLIENT_@}"
    unset GH_TOKEN GITHUB_TOKEN COPILOT_GITHUB_TOKEN
    exec workshop -p "$PROJECT_DIR" "$@"
)

# The wizard holds this lock for its whole run and cleans up on exit.
exec {quickstart_lock}<"$PROJECT_DIR" || fail 'Could not lock the quickstart Workshop.'
flock -n "$quickstart_lock" || fail 'A guided quickstart is running; exit Copilot to let it clean up.'

result=0
connections=$(workshop_cmd connections --no-headers) || fail 'Could not inspect Workshop connections.'
for plug in github-token swift-mcp; do
    if grep -Fq "$client:$plug " <<< "$connections"; then
        workshop_cmd disconnect "$client:$plug" || result=1
    fi
done

listing=$(workshop_cmd list --no-headers) || fail 'Could not inspect the quickstart Workshop.'
status=$(awk -v name="$WORKSHOP" '$1 == name { print $2 }' <<< "$listing")
case $status in
    '' | Off | Stopped) ;;
    *) workshop_cmd stop "$WORKSHOP" || result=1 ;;
esac

if (( result )); then
    fail "Cleanup incomplete. Inspect workshop -p quickstart changes and tasks."
fi
printf 'The quickstart Workshop is stopped and its token and tunnel are disconnected.\n'
