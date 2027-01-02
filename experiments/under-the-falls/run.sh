#!/bin/sh
cd "$(dirname "$0")" && exec uv run -q --with numpy --with pillow --with scipy python tools/test.py "$@"
