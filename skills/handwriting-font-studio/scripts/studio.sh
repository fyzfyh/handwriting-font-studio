#!/bin/sh
set -eu
tool="$HOME/Library/Application Support/HandwritingFontStudio/studio.sh"
if [ ! -f "$tool" ]; then
    echo '{"ok":false,"error":"请先用对应的 macOS 离线包安装本地引擎。"}'
    exit 1
fi
exec /bin/sh "$tool" "$@"
