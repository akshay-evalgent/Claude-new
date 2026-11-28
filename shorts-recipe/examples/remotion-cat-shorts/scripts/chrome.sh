#!/bin/sh
# Chromium headless shell with software WebGL allowed (SwiftShader): Remotion launches this as its browser.
# Point CHROME at a chrome-headless-shell binary, e.g. one installed by `npx playwright install chromium-headless-shell`.
exec "${CHROME:?set CHROME to a chrome-headless-shell binary}" --enable-unsafe-swiftshader --ignore-gpu-blocklist "$@"
