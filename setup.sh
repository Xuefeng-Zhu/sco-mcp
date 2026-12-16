#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
docker compose version
data_dir=.runtime/external
if [[ $# == 1 && $1 == --live ]]; then
  export COMPOSE_FILE=compose.yaml:compose.live.yaml
  data_dir=.runtime/external-live
elif [[ $# != 0 ]]; then
  echo "Usage: ./setup.sh [--live]" >&2
  exit 2
fi
mkdir -p "$data_dir"
if [[ $(uname) == Linux ]]; then
  if [[ $EUID == 0 ]]; then chown 51773:51773 "$data_dir"
  else sudo chown 51773:51773 "$data_dir"; fi
fi
fetch() {
  local dir=.runtime/$1
  if [[ ! -d $dir/.git ]]; then
    git clone -q "https://github.com/$2.git" "$dir"
  fi
  git -C "$dir" checkout -q --detach "$3"
}
fetch data isc-chlangle/sc-developer-contest-setup 90f15b90705043aab2cd79092db925acc3604a62
fetch ce intersystems-community/sco-community-setup-example 6e0119435e209739f59cb325ce68c5f5433b1f76
conf=.runtime/ce/webgateway/CSP.conf
if ! grep -q 'realm="CrunchCo"' "$conf"; then
  cat >> "$conf" <<'APACHE'

<IfModule !headers_module>
    LoadModule headers_module /usr/lib/apache2/modules/mod_headers.so
</IfModule>
<Location /rush/>
    Header always set WWW-Authenticate 'Basic realm="CrunchCo"' "expr=%{REQUEST_STATUS} == 401"
</Location>
APACHE
fi
if [[ ! -f .runtime/zpm.xml ]]; then
  curl -fsSL --retry 3 https://pm.community.intersystems.com/packages/zpm/0.10.11/installer -o .runtime/zpm.xml
fi
echo 'dd992e92e0958c5cbcb304d7cb73abece561a1b35e76bf1e83746e5fdc070908  .runtime/zpm.xml' | if command -v sha256sum >/dev/null; then sha256sum -c -; else shasum -a 256 -c -; fi
docker compose up -d weather sco gateway
session() { docker compose exec -T sco iris session IRIS -U "$1"; }
echo "Waiting for SC production"
for ((i=0;i<180;i++)); do
  if session SC <<< 'write ##class(Ens.Director).IsProductionRunning()_"ready" halt' 2>/dev/null | grep '1ready'; then break; fi
  sleep 2
done
[[ $i -lt 180 ]] || { docker compose logs --tail 40 sco; exit 1; }
docker compose cp .runtime/zpm.xml sco:/tmp/zpm.xml
echo "Installing IPM (details in .runtime/ipm.log)"
session %SYS <<'IRIS' > .runtime/ipm.log
do ##class(Security.Users).UnExpireUserPasswords("*")
if '##class(%RoutineMgr).UserType("test.ZPM") do $system.OBJ.Load("/tmp/zpm.xml","ck")
halt
IRIS
# Enable DeepSee only for the local password-protected SC application.
session %SYS <<'IRIS' | tee .runtime/install.log
zpm "enable -map -ns SC"
set sc=##class(Security.Applications).Get("/csp/sc",.app) if 'sc do $system.Status.DisplayError(sc) halt
if app("AutheEnabled")'=32 write "Expected password authentication for /csp/sc" halt
set opt("DeepSeeEnabled")=1
set sc=##class(Security.Applications).Modify("/csp/sc",.opt) if 'sc do $system.Status.DisplayError(sc) halt
zn "SC"
zpm "load /rush"
halt
IRIS
grep -q 'Activate SUCCESS' .runtime/install.log || { tail .runtime/ipm.log; exit 1; }
echo "Loading snapshot, building cubes and waiting for the next weather poll"
session SC <<'IRIS' | tee .runtime/data.log
set sc=##class(Rush.Install).Run() do $system.Status.DisplayError(sc) if sc write "RUSH READY"
halt
IRIS
grep -q 'RUSH READY' .runtime/data.log
docker compose up --build -d mcp
for ((i=0;i<50;i++)); do
  if curl -fsS -u "superuser:${SCO_PASSWORD:-SYS}" http://127.0.0.1:52773/rush/api/humidity_risk | grep -q '"humidity"' &&
    curl -s -o /dev/null http://127.0.0.1:8000/mcp; then
    echo "Dashboard http://localhost:52773/rush/  MCP http://localhost:8000/mcp"
    exit 0
  fi
  sleep 2
done
docker compose logs --tail 15
exit 1
