#!/bin/bash

python3 -m venv .venv
source .venv/bin/activate

pip3 install -r requirements.txt

cd app
python3 manage.py migrate

NODE_REGISTER_TOKEN=$(openssl rand -hex 20)
JOBS_API_TOKEN=$(openssl rand -hex 20)

echo "export NODE_REGISTER_TOKEN='$NODE_REGISTER_TOKEN'" > .env
echo "export JOBS_API_TOKEN='$JOBS_API_TOKEN'" >> .env

cp ../manager.supervisor.conf /etc/supervisor/conf.d/
supervisorctl update

echo "NODE_REGISTER_TOKEN = $NODE_REGISTER_TOKEN"
echo "JOBS_API_TOKEN = $JOBS_API_TOKEN"
