#!/bin/bash
# Backup de protecao do projeto HypeCut.
#
# Duas camadas independentes, pra nao depender de uma so:
#   1) Snapshot local comprimido (.tar.gz) — recuperacao instantanea, sem
#      precisar de rede nem do git estar num estado "limpo".
#   2) Snapshot no GitHub numa branch dedicada (backup/auto-<timestamp>) —
#      protege contra perda do disco local inteiro. Nunca mexe na branch
#      atual nem descarta nada do working tree: comita, empurra pro GitHub
#      e desfaz o commit local na hora (git reset --soft), deixando tudo
#      exatamente como estava antes de rodar o script.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKUP_DIR="$HOME/HypeCut-Backups"
TIMESTAMP="$(date +%Y-%m-%d_%H%M%S)"
KEEP=20

mkdir -p "$BACKUP_DIR"

# --- 1) Snapshot local comprimido ---
ARCHIVE="$BACKUP_DIR/hypecut-backup-$TIMESTAMP.tar.gz"
tar -czf "$ARCHIVE" \
  --exclude=".venv" --exclude="venv" --exclude="__pycache__" \
  --exclude=".pytest_cache" --exclude="HypeCut.app" --exclude="*.pyc" \
  --exclude=".DS_Store" \
  -C "$(dirname "$REPO_ROOT")" "$(basename "$REPO_ROOT")"
echo "[$(date '+%H:%M:%S')] Backup local criado: $ARCHIVE"

# Mantem so os $KEEP backups locais mais recentes, pra nao lotar o disco.
ls -1t "$BACKUP_DIR"/hypecut-backup-*.tar.gz 2>/dev/null | tail -n +$((KEEP + 1)) | xargs -r rm --

# --- 2) Snapshot no GitHub, sem alterar a branch/arquivos atuais ---
cd "$REPO_ROOT"
if [ -n "$(git status --porcelain)" ]; then
  BACKUP_BRANCH="backup/auto-$TIMESTAMP"
  if git add -A && git commit -m "Backup automatico $TIMESTAMP" --quiet; then
    if git push origin "HEAD:refs/heads/$BACKUP_BRANCH" --quiet 2>/dev/null; then
      echo "[$(date '+%H:%M:%S')] Backup enviado pro GitHub na branch $BACKUP_BRANCH"
    else
      echo "[$(date '+%H:%M:%S')] AVISO: nao consegui enviar pro GitHub agora (sem rede?) — o backup local ja esta protegido"
    fi
    git reset --soft HEAD~1
  fi
else
  echo "[$(date '+%H:%M:%S')] Nada novo pra commitar — working tree ja limpa"
fi
