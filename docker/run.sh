#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
compose=(docker compose -f docker-compose.yml)
action=${1:-shell}
if (( $# )); then shift; fi

# Create empty mount points with host ownership on a new checkout.
mkdir -p ../{build,install,log}
case "$action" in
    compile|test)
        exec "${compose[@]}" run --rm --no-deps --pull never -T offline "$action" "$@" ;;
    shell)
        if [[ $(docker inspect -f '{{.State.Running}}' scout-ros2 2>/dev/null) == true ]]; then
            options=(-i)
            if [[ -t 0 && -t 1 ]]; then options+=(-t); fi
            exec docker exec "${options[@]}" scout-ros2 scout-entrypoint bash "$@"
        fi
        exec "${compose[@]}" run --rm --no-deps --pull never --name scout-ros2 scout bash "$@" ;;
    check)
        exec "${compose[@]}" run --rm --no-deps --pull never -T scout check "$@" ;;
    launch)
        exec "${compose[@]}" run --rm --no-deps --pull never --name scout-ros2 scout launch "$@" ;;
    *)
        echo "Usage: $0 [compile | test | shell | check [can0] | launch [port_name:=can0 ...]]" >&2
        exit 2 ;;
esac
