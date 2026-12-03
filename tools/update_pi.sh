#!/usr/bin/env bash
# Invoked by proactive-update.service as the normal ProActive account.
set -euo pipefail
umask 077
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."

if [[ "$(git branch --show-current)" != main || -n "$(git status --porcelain)" ]]; then
  printf 'The web updater requires a clean Git checkout on main.\n' >&2
  exit 1
fi
export GIT_TERMINAL_PROMPT=0
before="$(git rev-parse HEAD)"
git fetch --no-tags https://github.com/mtuckeraz/ProActive.git refs/heads/main
next="$(git rev-parse FETCH_HEAD)"
git merge-base --is-ancestor "$before" "$next" || {
  printf 'The GitHub branch cannot be applied as a fast-forward.\n' >&2
  exit 1
}
if [[ "$before" == "$next" ]]; then
  printf 'ProActive is already current.\n'
  exit
fi

if git diff --quiet "$before" "$next" -- requirements.txt; then
  git merge --ff-only "$next"
  exit
fi

# Resolve and check dependencies in isolation before changing the live checkout.
mkdir -p .local/update-envs
staged="$(mktemp -d "$PWD/.local/update-envs/$(git rev-parse --short "$next").XXXXXX")"
merged=false
previous="$staged/previous-env"
finish() {
  local result=$?
  if (( result != 0 )); then
    if [[ -e "$previous" || -L "$previous" ]]; then
      mv -Tf -- "$previous" .venv
    fi
    if "$merged"; then
      git reset --keep "$before"
    fi
    rm -rf -- "$staged"
  fi
}
trap finish EXIT
git show "$next:requirements.txt" > "$staged/requirements.txt"
python3 -m venv "$staged/env"
"$staged/env/bin/python" -m pip install --disable-pip-version-check -r "$staged/requirements.txt"
"$staged/env/bin/python" -m pip check
"$staged/env/bin/python" -c 'import bleak, serial; import bleak.backends.bluezdbus.client'
ln -s "$staged/env" "$staged/activate"
git merge --ff-only "$next"
merged=true
mv -T -- .venv "$previous"
mv -T -- "$staged/activate" .venv
