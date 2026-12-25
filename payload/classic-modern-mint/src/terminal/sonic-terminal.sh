# Sonic Terminal — CmMint desktop shell integration (Fred, 2026-12-25).
# Source from ~/.bashrc (configure-terminal.sh wires it, guarded).
# GridCore glyphs + Bootstrap 5 palette; banner, prompt, Sonic menu
# and aliases on shell start. Non-interactive shells skip everything.
# Set SONIC_TERMINAL_CHECK=1 (desktop launcher does) to run a quick
# `sonic host check` status line in the banner; default is instant.

case $- in *i*) ;; *) return 0 2>/dev/null || exit 0 ;; esac
[ -n "${SONIC_TERMINAL_LOADED:-}" ] && return 0
SONIC_TERMINAL_LOADED=1

# Bootstrap 5 palette as truecolor ANSI
_sonic_c() { printf '\033[38;2;%s;%s;%sm' "$1" "$2" "$3"; }
SONIC_PRIMARY="$(_sonic_c 13 110 253)"    # #0d6efd
SONIC_SUCCESS="$(_sonic_c 25 135 84)"     # #198754
SONIC_INFO="$(_sonic_c 13 202 240)"       # #0dcaf0
SONIC_WARNING="$(_sonic_c 255 193 7)"     # #ffc107
SONIC_DANGER="$(_sonic_c 220 53 69)"      # #dc3545
SONIC_LIGHT="$(_sonic_c 248 249 250)"     # #f8f9fa
SONIC_SECONDARY="$(_sonic_c 108 117 125)" # #6c757d
SONIC_RESET="$(printf '\033[0m')"

sonic-banner() {
  printf '%s★ SONIC TERMINAL%s %s◊ CmMint · GridCore · uCode%s\n' \
    "$SONIC_WARNING" "$SONIC_RESET" "$SONIC_INFO" "$SONIC_RESET"
  printf '%s▶ %s%s %s%s%s\n' "$SONIC_PRIMARY" "$(hostname)" "$SONIC_RESET" \
    "$SONIC_SECONDARY" "$(date '+%a %d %b %H:%M')" "$SONIC_RESET"
  if [ "${SONIC_TERMINAL_CHECK:-0}" = 1 ] && command -v sonic >/dev/null 2>&1; then
    sonic host check 2>/dev/null \
      | grep -E 'venv_count|venv_canonical_only|family_complete|github_authenticated' \
      | sed "s/^/${SONIC_SUCCESS}✓${SONIC_RESET} /" || true
  fi
  printf '%smenu:%s sonic-menu · scheck · splan · scmmint · sstory\n' \
    "$SONIC_SECONDARY" "$SONIC_RESET"
}

sonic-menu() {
  printf '%s★ SONIC MENU%s\n' "$SONIC_WARNING" "$SONIC_RESET"
  printf '  %s1%s host check      %sscheck%s\n'  "$SONIC_INFO" "$SONIC_RESET" "$SONIC_SECONDARY" "$SONIC_RESET"
  printf '  %s2%s host plan       %ssplan%s\n'   "$SONIC_INFO" "$SONIC_RESET" "$SONIC_SECONDARY" "$SONIC_RESET"
  printf '  %s3%s CmMint plan     %sscmmint%s\n' "$SONIC_INFO" "$SONIC_RESET" "$SONIC_SECONDARY" "$SONIC_RESET"
  printf '  %s4%s Setup Stories   %ssstory%s\n'  "$SONIC_INFO" "$SONIC_RESET" "$SONIC_SECONDARY" "$SONIC_RESET"
  printf '  %sEnter%s shell\n' "$SONIC_INFO" "$SONIC_RESET"
  local choice=""
  read -r -p "▶ " choice || return 0
  case "$choice" in
    1) scheck ;; 2) splan ;; 3) scmmint ;; 4) sstory ;; *) ;;
  esac
}

scheck()  { sonic host check "$@"; }
splan()   { sonic host plan "$@"; }
scmmint() { sonic cmmint plan "$@"; }
sstory()  { xdg-open "http://localhost:5175/" >/dev/null 2>&1 & }
alias sonic-help='sonic --help'

# Prompt: ▶ host:dir in Bootstrap primary/info, warning when root.
if [ "$(id -u)" = 0 ]; then _sonic_pc="$SONIC_DANGER"; else _sonic_pc="$SONIC_PRIMARY"; fi
PS1="\[${_sonic_pc}\]▶\[${SONIC_RESET}\] \[${SONIC_INFO}\]\h\[${SONIC_RESET}\]:\[${SONIC_LIGHT}\]\w\[${SONIC_RESET}\] \$ "

sonic-banner
