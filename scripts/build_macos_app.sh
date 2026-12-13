#!/bin/bash
# Build the HypeCut.app launcher bundle for this machine's checkout of the repo.
#
# The bundle isn't committed to git (it's gitignored) because its launcher
# script hardcodes this machine's repo path — run this script again after
# cloning the repo elsewhere, or after moving this checkout.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APP_DIR="$REPO_ROOT/HypeCut.app"

rm -rf "$APP_DIR"
mkdir -p "$APP_DIR/Contents/MacOS" "$APP_DIR/Contents/Resources"

# Apps launched by double-click (LaunchServices) get a minimal PATH that
# often resolves `python3` to Xcode's Command Line Tools interpreter, not
# whichever python3 actually has this project's dependencies installed —
# the app would then exit instantly and silently. Bake in the exact
# interpreter this build used, and log any failure instead of failing
# silently.
PYTHON_BIN="$(command -v python3)"
LOG_PATH="$REPO_ROOT/HypeCut.app.log"

# Apps launched by double-click can end up running under Rosetta (x86_64)
# even on Apple Silicon, while the installed dependencies (numpy/opencv/
# mediapipe) are compiled natively (arm64) — that mismatch fails silently
# with no window and no visible error. `arch -arm64` pins native execution
# regardless of how LaunchServices decided to start the process; it's a
# no-op on Intel Macs.
NATIVE_ARCH="$(uname -m)"

# DaVinci Resolve's `DaVinciResolveScript` module only imports when these
# three point at the Studio install — Resolve sets them itself for scripts
# run from its own Workspace > Scripts menu, but a standalone double-clicked
# app has no such environment, so `import DaVinciResolveScript` fails
# silently and HypeCut never connects (dropdown stays on the generic
# placeholder, Analyze stays disabled). Bake in the standard macOS paths.
RESOLVE_SCRIPT_API_PATH="/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting"
RESOLVE_SCRIPT_LIB_PATH="/Applications/DaVinci Resolve/DaVinci Resolve.app/Contents/Libraries/Fusion/fusionscript.so"

cat > "$APP_DIR/Contents/MacOS/HypeCut" <<EOF
#!/bin/bash
cd "$REPO_ROOT" || exit 1
export RESOLVE_SCRIPT_API="$RESOLVE_SCRIPT_API_PATH"
export RESOLVE_SCRIPT_LIB="$RESOLVE_SCRIPT_LIB_PATH"
export PYTHONPATH="\$PYTHONPATH:\$RESOLVE_SCRIPT_API/Modules/"
exec arch -$NATIVE_ARCH "$PYTHON_BIN" -m hypecut.gui.app >"$LOG_PATH" 2>&1
EOF
chmod +x "$APP_DIR/Contents/MacOS/HypeCut"

cat > "$APP_DIR/Contents/Info.plist" <<'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleName</key>
    <string>HypeCut</string>
    <key>CFBundleDisplayName</key>
    <string>HypeCut</string>
    <key>CFBundleIdentifier</key>
    <string>com.higobodas.hypecut</string>
    <key>CFBundleVersion</key>
    <string>0.1.0</string>
    <key>CFBundleShortVersionString</key>
    <string>0.1.0</string>
    <key>CFBundlePackageType</key>
    <string>APPL</string>
    <key>CFBundleExecutable</key>
    <string>HypeCut</string>
    <key>CFBundleIconFile</key>
    <string>AppIcon.icns</string>
    <key>LSMinimumSystemVersion</key>
    <string>11.0</string>
    <key>NSHighResolutionCapable</key>
    <true/>
    <key>LSUIElement</key>
    <false/>
</dict>
</plist>
EOF

python3 "$REPO_ROOT/scripts/generate_app_icon.py"

echo "Built $APP_DIR"
echo "Copy it to /Applications to install: cp -R \"$APP_DIR\" /Applications/"
