#!/usr/bin/env bash
# Install what `make` needs on a Mac: mise and uv (with Homebrew), then the Quarto version pinned
# in mise.toml (with mise), and the headless Chrome that Quarto uses for Mermaid diagrams in PDFs.
# Safe to run again: anything already installed is left alone.
#
#   ./tools/install-tools.sh
set -euo pipefail

say() { printf '\n==> %s\n' "$*"; }
die() { printf 'error: %s\n' "$*" >&2; exit 1; }

cd "$(dirname "${BASH_SOURCE[0]}")/.."
[ "$(uname -s)" = Darwin ] || die "this script is for macOS; see README.md for the requirements"

# Homebrew may be installed but not on this shell's PATH.
for b in /opt/homebrew/bin/brew /usr/local/bin/brew; do
  command -v brew >/dev/null || { [ -x "$b" ] && eval "$("$b" shellenv)"; } || true
done
command -v brew >/dev/null || die "install Homebrew first: https://brew.sh"

for tool in mise uv; do
  if command -v "$tool" >/dev/null; then
    say "$tool is already installed: $(command -v "$tool")"
  else
    say "Installing $tool"
    brew install "$tool"
  fi
done

say "Installing the Quarto version pinned in mise.toml"
mise trust --quiet mise.toml
mise install

if mise exec -- quarto list tools 2>&1 | grep -i 'chrome-headless-shell' | grep -qvi 'not installed'; then
  say "chrome-headless-shell is already installed"
else
  say "Installing chrome-headless-shell"
  mise exec -- quarto install chrome-headless-shell --no-prompt
fi

# mise puts quarto on the PATH only in shells where it is activated.
rc="${ZDOTDIR:-$HOME}/.zshrc"
if grep -qs '^[^#]*mise activate' "$rc"; then
  say "mise is already activated in $rc"
else
  say "Activating mise in $rc"
  printf '\n# mise: per-project tool versions\neval "$(mise activate zsh)"\n' >> "$rc"
fi

say "Checking"
printf 'mise    %s\n' "$(mise --version 2>/dev/null)"
printf 'uv      %s\n' "$(uv --version)"
printf 'quarto  %s\n' "$(mise exec -- quarto --version)"
mise exec -- make check

say "Done. Open a new terminal (or run: exec zsh), then run make in this folder."
