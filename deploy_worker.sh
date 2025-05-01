#!/bin/bash

REMOTE_HOST=$1

rsync -avP --exclude=".venv" --exclude="app/db.sqlite3" ./ $REMOTE_HOST:/srv/woduler/

ssh $REMOTE_HOST "apt-get install -y supervisor python3-venv && systemctl enable supervisor"
ssh $REMOTE_HOST "cd /srv/woduler && ./setup-worker.sh"
