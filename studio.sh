#!/bin/sh
# Use this bundle only, irrespective of the current directory and active venv.
set -eu
base=$(CDPATH= cd -P "$(dirname "$0")" && pwd)
if [ "$(uname -s)" != Darwin ]; then
    echo "请在 macOS 13 或更高版本运行这个安装包。" >&2
    exit 1
fi
cpu=x64
if [ "$(/usr/sbin/sysctl -n hw.optional.arm64 2>/dev/null || true)" = 1 ]; then
    cpu=arm64
fi
if [ "$(cat "$base/TARGET")" != "macos-$cpu" ]; then
    echo "此 Mac 需要 macos-$cpu 安装包。请重新选择对应架构。" >&2
    exit 1
fi
if [ "$(/usr/bin/sw_vers -productVersion | cut -d. -f1)" -lt 13 ]; then
    echo "需要 macOS 13 或更高版本。" >&2
    exit 1
fi
python="$base/runtime/bin/python3.13"
if [ ! -x "$python" ]; then
    echo "找不到可运行的内置 Python。请用 macOS 归档实用工具完整解压对应 ZIP。" >&2
    exit 1
fi
entry=studio
if [ "${1-}" = "--manage" ]; then
    entry=installer
    shift
fi
exec "$python" -I -B -X utf8 "$base/engine/$entry.py" "$@"
