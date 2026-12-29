#!/usr/bin/env bash
# Deploy The Brag Letter to one Sprite.
#
# Needs, made in the Fly dashboard (keys never touch this script):
#   - an AgentMail connector whose key is limited to the Brag Letter's inbox,
#   - a Box connector, and an OpenRouter connector,
#   each limited to Sprites named brag-* with the label "brag".
#
#   ORG=my-org INBOX=bragletter@agentmail.to OWNER=me@example.com FAMILY="aunt@example.com gran@example.com" ./deploy/deploy.sh
set -euo pipefail
ORG=${ORG:?set ORG}
INBOX=${INBOX:?set INBOX}
OWNER=${OWNER:-}
FAMILY=${FAMILY:-}
SPRITE=${SPRITE:-brag-main}
HERE=$(cd "$(dirname "$0")/.." && pwd)

say() { printf '\n== %s\n' "$*"; }
ex() { fly sprites exec -o "$ORG" -s "$SPRITE" --timeout 590s "$@"; }

say "Sprite"
fly sprites list -o "$ORG" --json | jq -e --arg n "$SPRITE" '.sprites[]? | select(.name == $n)' >/dev/null ||
  fly sprites create -o "$ORG" "$SPRITE" --label brag --max-cpus 2 --max-ram-gb 2 --skip-console
fly sprites spend-limit set -o "$ORG" "$SPRITE" 2

say "Packages (the internet is open for this step only)"
fly sprites network-policy reset -o "$ORG" "$SPRITE" --yes >/dev/null 2>&1 || true
ex -- sh -c '
  set -e
  ls -d $HOME/chrome/chrome-headless-shell/*/chrome-headless-shell-linux64 >/dev/null 2>&1 ||
    npx -y @puppeteer/browsers install chrome-headless-shell@stable --path $HOME/chrome >/dev/null
  sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq libglib2.0-0t64 libnss3 libnspr4 libdbus-1-3 libatk1.0-0t64 \
    libatk-bridge2.0-0t64 libcups2t64 libdrm2 libxkbcommon0 libxcomposite1 libxdamage1 libxfixes3 libxrandr2 libgbm1 \
    libpango-1.0-0 libcairo2 libasound2t64 libxshmfence1 poppler-utils >/dev/null 2>&1
  python3 -m pip install --user --quiet --break-system-packages "pillow>=11" >/dev/null 2>&1 || true
  echo packages ok'

say "Code"
tarball=$(mktemp -t brag.XXXXXX).tgz
(cd "$HERE" && COPYFILE_DISABLE=1 tar czf "$tarball" src docs)
ex --file "$tarball:/tmp/brag.tgz" -- sh -c 'sudo chown sprite /tmp/brag.tgz; mkdir -p $HOME/brag $HOME/data && cd $HOME/brag && rm -rf src docs && tar xzf /tmp/brag.tgz 2>/dev/null && echo code ok'
rm -f "$tarball"

say "Config (on the Sprite only; never in the repo)"
cfg=$(jq -n --arg inbox "$INBOX" --arg owner "$OWNER" --arg family "$FAMILY" \
  '{inbox: $inbox, owner: $owner, family_list: ($family | split(" ") | map(select(length > 0))), volume: 1, year: 2026}')
printf '%s' "$cfg" | ex -- sh -c 'umask 077; cat > $HOME/data/config.json && echo config ok'

say "Services"
# register replaces a service of the same name, so re-running this is safe.
fly sprites services register -o "$ORG" "$SPRITE" agent --cwd /home/sprite/brag/src \
  --description "The Brag Letter's mail loop" --cmd "python3 -m bragletter.agent"
fly sprites services register -o "$ORG" "$SPRITE" web --port 8080 --cwd /home/sprite/brag/src \
  --description "The public page (GET only)" --cmd "python3 -m bragletter.web --port 8080"
for s in agent web; do fly sprites services restart -o "$ORG" "$SPRITE" "$s"; done

say "Network: only AgentMail's attachment host (for the owner's photos); the gateway stays reachable"
echo '{"rules":[{"domain":"cdn.agentmail.to","action":"allow","methods":["GET"],"paths":["/attachments/*"]},{"domain":"*","action":"deny"}]}' |
  fly sprites network-policy set -o "$ORG" "$SPRITE" --file - --yes
echo done
