#!/bin/sh
# Installs ebook-processor from this copy of the repository, for macOS, Linux and WSL. It can be run again at any
# time: it then brings the installation up to date with this copy.
#
#   sh install.sh
#
# It finds a Python of 3.10 or later, makes its own environment in ~/.ebook-processor/venv (beside the tool's own
# records; removing that folder removes the installation, not your library), installs the tool there, and puts the
# command ebook-processor in ~/.local/bin.
set -eu

repo=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
home=${HOME:?"HOME is not set"}
venv="$home/.ebook-processor/venv"
bin="$home/.local/bin"

python=""
for candidate in python3.13 python3.12 python3.11 python3.10 python3; do
  if command -v "$candidate" >/dev/null 2>&1 \
      && "$candidate" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' >/dev/null 2>&1; then
    python=$candidate
    break
  fi
done
if [ -z "$python" ]; then
  echo "ebook-processor needs Python 3.10 or later, and none was found."
  echo "Install it: on a Mac from python.org or with Homebrew (brew install python@3.13), on Ubuntu with"
  echo "sudo apt install python3 python3-venv. Then run this script again."
  exit 1
fi

if [ ! -x "$venv/bin/python" ]; then
  echo "Making the environment $venv with $python ..."
  mkdir -p "$home/.ebook-processor"
  if ! "$python" -m venv "$venv"; then
    echo "The environment could not be made. On Ubuntu and WSL install python3-venv (sudo apt install python3-venv)"
    echo "and run this script again."
    exit 1
  fi
fi

echo "Installing ebook-processor from $repo ..."
"$venv/bin/python" -m pip install --quiet --disable-pip-version-check -e "$repo"

mkdir -p "$bin"
ln -sf "$venv/bin/ebook-processor" "$bin/ebook-processor"

case ":${PATH:-}:" in
  *":$bin:"*) ;;
  *)
    echo
    echo "The folder $bin is not on your PATH. Add this line to your shell's start file"
    echo "(~/.zshrc on a Mac, ~/.bashrc on Linux), then open a new terminal:"
    echo
    echo "  export PATH=\"\$HOME/.local/bin:\$PATH\""
    echo
    ;;
esac

"$bin/ebook-processor" --version
