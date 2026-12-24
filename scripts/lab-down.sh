#!/usr/bin/env bash
# Usage: LAB_NAME=vault-lab-fresh [CONFIRM=yes] [REMOVE_IMAGE=yes] scripts/lab-down.sh      (repository root)
# Deletes the lab cluster and its temporary files. Deleting the primary lab (vault-lab) needs CONFIRM=yes.
set -uo pipefail
LAB_NAME=${LAB_NAME:?set LAB_NAME}
case "$LAB_NAME" in vault-lab|vault-lab-[a-z0-9]*) ;; *) echo "LAB_NAME must be vault-lab or vault-lab-<suffix>"; exit 2 ;; esac
if [ "$LAB_NAME" = vault-lab ] && [ "${CONFIRM:-}" != yes ]; then echo "deleting the primary lab needs CONFIRM=yes"; exit 2; fi
if kind get clusters 2>/dev/null | grep -qx "$LAB_NAME"; then kind delete cluster --name "$LAB_NAME"; else echo "no cluster named $LAB_NAME"; fi
rm -f /tmp/dec-labup-"$LAB_NAME"-*.out
if [ "${REMOVE_IMAGE:-}" = yes ] && [ -f secrets/lab.env ]; then
  . secrets/lab.env; docker rmi "$LAB_IMAGE" >/dev/null 2>&1 && echo "removed local image $LAB_IMAGE"
fi
left=$(docker ps -aq --filter "label=io.x-k8s.kind.cluster=${LAB_NAME}" | wc -l)
echo "kind clusters now: $(kind get clusters 2>/dev/null | tr '\n' ' ')"
echo "leftover containers for ${LAB_NAME}: ${left}"
[ "$left" -eq 0 ]
