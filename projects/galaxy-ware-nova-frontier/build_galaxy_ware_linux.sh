#!/usr/bin/env bash
set -Eeuo pipefail
APP_NAME="GalaxyWare"
APP_TITLE="GALAXY WARE: NOVA FRONTIER"
PROJECT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
SOURCE_FILE="${PROJECT_DIR}/main.py"
BUILD_DIR="${PROJECT_DIR}/linux_package"
VENV_DIR="${BUILD_DIR}/.venv"
if [[ ! -f "$SOURCE_FILE" ]]; then
  echo "ERROR: main.py not found in $PROJECT_DIR" >&2
  exit 1
fi
mkdir -p "$BUILD_DIR"
python3 -m venv "$VENV_DIR"
"$VENV_DIR/bin/python" -m pip install --upgrade pip wheel
"$VENV_DIR/bin/python" -m pip install pygame pyinstaller
cd "$BUILD_DIR"
"$VENV_DIR/bin/pyinstaller" --noconfirm --clean --onefile --windowed --name "$APP_NAME" --distpath "$BUILD_DIR/dist" --workpath "$BUILD_DIR/build" --specpath "$BUILD_DIR" "$SOURCE_FILE"
mkdir -p "$HOME/.local/bin" "$HOME/.local/share/applications"
install -m 755 "$BUILD_DIR/dist/$APP_NAME" "$HOME/.local/bin/$APP_NAME"
cat > "$HOME/.local/share/applications/galaxy-ware.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=$APP_TITLE
Comment=Arcade space shooter
Exec=$HOME/.local/bin/$APP_NAME
Terminal=false
Categories=Game;ArcadeGame;
EOF
chmod 644 "$HOME/.local/share/applications/galaxy-ware.desktop"
echo "Build complete: $HOME/.local/bin/$APP_NAME"
