#!/bin/sh
base=$(CDPATH= cd -P "$(dirname "$0")" && pwd) || exit 1
/bin/sh "$base/studio.sh" --manage remove
status=$?
if [ -t 0 ] && [ "$#" -eq 0 ]; then
    printf '\n按回车键结束。'
    read -r _answer
fi
exit "$status"
