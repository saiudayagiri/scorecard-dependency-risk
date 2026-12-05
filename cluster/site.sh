#!/bin/sh
# Copy the explorer page to the cluster and (re)start the web server.
# Run from the repository root after `python3 site/build.py 10000 pypi npm`.
set -e
HOST=nst-rn1
K="sudo -n k3s kubectl -n depstudy"

ssh $HOST 'mkdir -p ~/depstudy/site'
scp -q site/index.html site/data.json $HOST:~/depstudy/site/
scp -q cluster/site.yaml $HOST:~/depstudy/
ssh $HOST "$K exec reader -- mkdir -p /out/site &&
  $K cp ~/depstudy/site/index.html reader:/out/site/index.html &&
  $K cp ~/depstudy/site/data.json reader:/out/site/data.json &&
  $K apply -f ~/depstudy/site.yaml &&
  $K rollout status deploy/site --timeout=120s"
