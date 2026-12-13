#!/bin/bash
# Snapshot settimanale pubblico di tutti i dati dell'Osservatorio (decisione di Fabio, 13/12/2026; ticket #12).
# Stesso strumento di visibilita-pa (tools/release/snapshot.py): prepara pubblicazione/ (bundle git + sito
# costruito), build, verifica (sha256 e IP di casa), tiene 3 settimane, aggiorna SNAPSHOTS.md su GitHub
# dopo i test. Gira sul clone del bot, non sulla copia di lavoro.
# Cron (domenica 04:10): 10 4 * * 0 ~/.local/share/osservatorio-bot/repo/tools/release/weekly_snapshot.sh >> ~/.local/share/osservatorio-bot/log/snapshot.log 2>&1
set -u
cd "$(dirname "$0")/../.." || exit 1
DATA="${OSSERVATORIO_BOT_DATA:-$HOME/.local/share/osservatorio-bot}"
PY="$DATA/venv/bin/python"
export PATH="/usr/local/bin:/usr/bin:/bin:$HOME/.local/bin"
exec 9>"$DATA/snapshot.lock"
flock -n 9 || { echo "$(date -u +%FT%TZ) snapshot già in corso"; exit 0; }
STORE=$(python3 -c 'import json;print(json.load(open("pipeline/snapshot.json"))["store"])')
MIN_FREE_GB=${MIN_FREE_GB:-25}
free_gb=$(df -BG --output=avail "$STORE" | tail -1 | tr -dc 0-9)
if [ "$free_gb" -lt "$MIN_FREE_GB" ]; then
  echo "$(date -u +%FT%TZ) spazio libero ${free_gb} GB < ${MIN_FREE_GB} GB: snapshot non fatto"; exit 2
fi
git pull -q --rebase || exit 1
rm -rf pubblicazione && mkdir -p pubblicazione/git pubblicazione/sito
git bundle create -q pubblicazione/git/osservatorio.bundle --all || exit 1
hugo --quiet --gc --destination pubblicazione/sito || exit 1
nice -n 15 ionice -c3 $PY tools/release/snapshot.py build || exit 1
nice -n 15 ionice -c3 $PY tools/release/snapshot.py verify || exit 1
$PY tools/release/snapshot.py gc --keep "${KEEP_WEEKS:-3}"
$PY tools/release/snapshot.py index --out SNAPSHOTS.md || exit 1
rm -rf pubblicazione
if ! git diff --quiet -- SNAPSHOTS.md || [ -n "$(git ls-files --others -- SNAPSHOTS.md)" ]; then
  if $PY -m pytest -q -x tests/test_snapshot.py > "$DATA/log/snapshot-pytest.log" 2>&1; then
    git add SNAPSHOTS.md && git commit -q -m "SNAPSHOTS: snapshot settimanale $(python3 -c 'import json;print(json.load(open("'$STORE'/latest.json"))["week"])') (#12)" \
      -m "Generato da tools/release/weekly_snapshot.sh (decisione di Fabio, 13/12/2026)." && git push -q
  else
    echo "$(date -u +%FT%TZ) test falliti: SNAPSHOTS.md non pubblicato ($DATA/log/snapshot-pytest.log)"; exit 1
  fi
fi
echo "$(date -u +%FT%TZ) snapshot settimanale fatto"
