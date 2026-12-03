#!/usr/bin/env bash
# Run as your normal Pi user: bash install-pi.sh [--service]
set -euo pipefail

service=false
case "${1:-}" in
  '') ;;
  --service) service=true ;;
  -h|--help)
    printf 'Usage: bash install-pi.sh [--service]\nInstalls Python and Bluetooth dependencies. --service also starts ProActive at boot.\n'
    exit 0 ;;
  *) printf 'Unknown option: %s\n' "$1" >&2; exit 2 ;;
esac
[[ $# -le 1 ]] || { printf 'Too many arguments.\n' >&2; exit 2; }
[[ "$(uname -s)" == Linux && -f /etc/debian_version ]] || {
  printf 'Use Raspberry Pi OS Bookworm or newer (Debian-based Linux).\n' >&2; exit 1;
}
[[ $EUID -ne 0 ]] || {
  printf 'Run as your normal user, without sudo. The installer requests sudo for system setup only.\n' >&2; exit 1;
}
command -v sudo >/dev/null || { printf 'sudo is required for system package installation.\n' >&2; exit 1; }
project_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
cd -- "$project_dir"
if [[ -d .venv && ! -x .venv/bin/python ]]; then
  printf 'The existing .venv is not a Linux environment. Extract a clean release on the Pi; do not copy a Windows .venv.\n' >&2
  exit 1
fi

printf 'Installing Python, BlueZ, D-Bus, Bluetooth tools, and CA certificates...\n'
sudo apt-get update
sudo apt-get install -y python3 python3-venv python3-pip bluez bluetooth dbus rfkill ca-certificates avahi-daemon
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else "Python 3.11+ is required. Use Raspberry Pi OS Bookworm or newer.")'
python3 - "$(bluetoothctl --version)" <<'PY'
import re
import sys
match = re.search(r'(\d+)\.(\d+)', sys.argv[1])
if not match or tuple(map(int, match.groups())) < (5, 55):
    sys.exit('BlueZ 5.55+ is required. Upgrade Raspberry Pi OS before installing.')
PY
sudo usermod -aG bluetooth,dialout "$(id -un)"
sudo systemctl enable --now bluetooth.service
sudo systemctl enable --now avahi-daemon.service
sudo rfkill unblock bluetooth
if ! bluetoothctl power on; then
  printf 'Bluetooth is not on yet. Use the web interface to turn it on after the service starts.\n' >&2
fi

# A venv avoids changing Raspberry Pi OS's managed Python environment.
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip check
.venv/bin/python -c 'import bleak, serial; import bleak.backends.bluezdbus.client'
chmod +x Start-ProActive.sh install-pi.sh

if "$service"; then
  sudo apt-get install -y git polkitd
  unit_dir="$(mktemp -d)"
  unit_file="$unit_dir/proactive.service"
  update_unit="$unit_dir/proactive-update.service"
  rule_file="$unit_dir/50-proactive-maintenance.rules"
  trap 'rm -f -- "$unit_file" "$update_unit" "$rule_file"; rmdir -- "$unit_dir"' EXIT
  .venv/bin/python tools/render_service.py "$project_dir" "$(id -un)" "$(id -gn)" > "$unit_file"
  .venv/bin/python tools/render_service.py "$project_dir" "$(id -un)" "$(id -gn)" update > "$update_unit"
  .venv/bin/python tools/render_service.py "$project_dir" "$(id -un)" "$(id -gn)" policy > "$rule_file"
  # Verify the actual generated unit before replacing an existing service.
  sudo systemd-analyze verify "$unit_file" "$update_unit"
  sudo install -m 0644 "$unit_file" /etc/systemd/system/proactive.service
  sudo install -m 0644 "$update_unit" /etc/systemd/system/proactive-update.service
  sudo install -m 0644 "$rule_file" /etc/polkit-1/rules.d/50-proactive-maintenance.rules
  # On upgrade, the previous unit from this checkout must release port 8787.
  legacy_unit=obdwhiz.service
  if [[ "$(systemctl show -p WorkingDirectory --value "$legacy_unit" 2>/dev/null || true)" == "$project_dir" ]]; then
    sudo systemctl disable --now "$legacy_unit"
  fi
  sudo systemctl daemon-reload
  sudo systemctl enable proactive.service
  sudo systemctl restart proactive.service
  sudo systemctl --no-pager --full status proactive.service
fi

if ! .venv/bin/python tools/check_bluetooth.py; then
  printf '\nInstallation finished, but Bluetooth needs attention; see the check above.\n' >&2
fi
printf '\nProActive installed.\n'
if "$service"; then
  printf 'The boot service is running with the new groups. Open http://%s.local:8787 from your phone or laptop.\n' "$(hostname -s)"
else
  printf 'Log out/in before using the manual launcher so device groups take effect.\n'
  printf 'Then run: bash Start-ProActive.sh --lan\n'
fi
printf '\nOpen the URL for user mode. Use Sign in for an administrator or named account. New accounts change their initial password at first sign-in.\n'
printf 'Bluetooth scan check: .venv/bin/python tools/check_bluetooth.py --scan\n'
printf 'After installation, Bluetooth power, discovery, pairing and PIN entry are available in the web interface.\n'
