# Sonic Terminal — CmMint desktop shell integration (Fred, 2026-12-25;
# v1.1 wireframe restyle + agent chat, 2026-12-28).
# Source from ~/.bashrc (configure-terminal.sh wires it, guarded).
# Opening Terminal presents Sonic: 1-bit wireframe banner, sonic on PATH,
# menu on demand. It never traps you: this is a plain bash shell, and
# SONIC_TERMINAL=0 in the environment opts out entirely.
# Set SONIC_TERMINAL_CHECK=1 (desktop launcher does) to run a quick
# `sonic host check` status line in the banner; default is instant.

case $- in *i*) ;; *) return 0 2>/dev/null || exit 0 ;; esac
[ "${SONIC_TERMINAL:-1}" = 0 ] && return 0
[ -n "${SONIC_TERMINAL_LOADED:-}" ] && return 0
SONIC_TERMINAL_LOADED=1

# sonic CLI from any shell: shim in ~/.local/bin (configure-terminal.sh).
case ":$PATH:" in *":$HOME/.local/bin:"*) ;; *) PATH="$HOME/.local/bin:$PATH" ;; esac
export PATH

sonic-banner() {
  printf '┌──────────────────────────────────────────────┐\n'
  printf '│ ◆ SONIC TERMINAL · CmMint wireframe          │\n'
  printf '│ %s · %s\n' "$(hostname)" "$(date '+%a %d %b %H:%M')"
  if [ "${SONIC_TERMINAL_CHECK:-0}" = 1 ] && command -v sonic >/dev/null 2>&1; then
    sonic host check 2>/dev/null \
      | grep -E 'venv_count|venv_canonical_only|family_complete|github_authenticated' \
      | sed 's/^/│ ✓ /' || true
  fi
  printf '│ menu: sonic-menu · chat: agent-chat · help: sonic --help\n'
  printf '└──────────────────────────────────────────────┘\n'
}

sonic-menu() {
  printf '◆ SONIC MENU\n'
  printf '  1 host check      scheck\n'
  printf '  2 host plan       splan\n'
  printf '  3 CmMint plan     scmmint\n'
  printf '  4 Setup Stories   sstory\n'
  printf '  5 agent chat      agent-chat (#agents/#sonic)\n'
  printf '  Enter shell (plain bash, nothing trapped)\n'
  local choice=""
  read -r -p "▶ " choice || return 0
  case "$choice" in
    1) scheck ;; 2) splan ;; 3) scmmint ;; 4) sstory ;; 5) agent-chat ;; *) ;;
  esac
}

scheck()  { sonic host check "$@"; }
splan()   { sonic host plan "$@"; }
scmmint() { sonic cmmint plan "$@"; }
sstory()  { xdg-open "http://localhost:5175/" >/dev/null 2>&1 & }
alias sonic-help='sonic --help'

# mIRC-style agent chat: HexChat preconfigured for the local server.
agent-chat() {
  if command -v hexchat >/dev/null 2>&1; then
    hexchat "irc://127.0.0.1:6667/%23agents" >/dev/null 2>&1 &
  else
    printf 'HexChat not installed. Server: 127.0.0.1:6667 #agents #sonic\n'
    printf 'Install: sudo apt install hexchat  (see docs/AGENT-CHAT.md)\n'
  fi
}

# Prompt: ▶ host:dir, 1-bit wireframe (bold only, no colour).
PS1='\[\e[1m\]▶\[\e[0m\] \h:\w \$ '

sonic-banner
