#!/bin/bash
set -Eeuo pipefail
exec 9>/run/lock/hfo-update.lock
flock -n 9 || { echo "Another HFO update is running"; exit 0; }
base=/var/www/worldmonitor/hfo
stamp=$(date -u +%Y%m%dT%H%M%SZ)
rollback=/var/lib/hfo-update/rollback-$stamp
log=/var/log/hfo-update.log
mkdir -p "$rollback" /var/lib/hfo-update
exec >>"$log" 2>&1
echo "[$stamp] update start"
targets=(raw_data/climate/cckp_cmip6_hd35.json raw_data/observed/water_food_observed.json raw_data/observed/human_systems.json)
for item in "${targets[@]}"; do mkdir -p "$rollback/$(dirname "$item")"; cp -a "$base/$item" "$rollback/$item"; done
restore() {
  echo "[$stamp] validation failed; restoring previous artifacts"
  for item in "${targets[@]}"; do cp -a "$rollback/$item" "$base/$item"; done
}
trap restore ERR
python3 "$base/fetch_heat_cmip6.py"
python3 "$base/fetch_water_food_observed.py"
python3 "$base/fetch_human_systems.py"
python3 /usr/local/lib/hfo/validate_release.py
chown www-data:www-data "${targets[@]/#/$base/}"
trap - ERR
find /var/lib/hfo-update -mindepth 1 -maxdepth 1 -type d -mtime +35 -exec rm -rf -- {} +
echo "[$stamp] update complete"
