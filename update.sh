#!/bin/sh
set -e

main() {
    cd /root/sbc

    # Read current installed version (fallback to 0.0.0 if VERSION doesn't exist yet)
    if [ -f VERSION ]; then
        CURRENT_VER=$(tr -d ' \r\n' < VERSION)
    else
        CURRENT_VER="0.0.0"
    fi

    echo "Current version: v$CURRENT_VER"
    echo "Checking GitHub for new releases..."
    git fetch --tags --force origin

    # Find the newest version tag starting with 'v' (e.g. v1.3.4)
    LATEST_TAG=$(git tag --list 'v*' --sort=-v:refname | head -n 1)

    if [ -z "$LATEST_TAG" ]; then
        echo "No release tags (like v1.3.4) found on GitHub yet. Nothing to update."
        exit 0
    fi

    LATEST_VER="${LATEST_TAG#v}"
    echo "Latest release:  $LATEST_TAG"

    # Compare version numbers using your venv's Python (Alpine BusyBox sort lacks -V)
    IS_NEWER=$(/root/sbc/venv/bin/python -c "
import sys
def parse(v):
    return tuple(int(x) for x in v.split('.'))
sys.stdout.write('yes' if parse(sys.argv[1]) > parse(sys.argv[2]) else 'no')
" "$LATEST_VER" "$CURRENT_VER")

    if [ "$IS_NEWER" != "yes" ]; then
        echo "Already up to date (v$CURRENT_VER). No restart needed."
        exit 0
    fi

    echo "Updating from v$CURRENT_VER to $LATEST_TAG..."
    git checkout --quiet "$LATEST_TAG"
    chmod +x /root/sbc/update.sh

    # Automatically install any new packages once you add a requirements.txt later
    if [ -f requirements.txt ]; then
        echo "Checking Python dependencies..."
        /root/sbc/venv/bin/pip install -q -r requirements.txt
    fi

    echo "Restarting sbcbot..."
    rc-service sbcbot restart
    echo "Update to $LATEST_TAG complete!"
}

main "$@"