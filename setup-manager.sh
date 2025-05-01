#!/bin/bash

source _setup_base.sh
python3 manage.py migrate

SECRET_KEY=$(openssl rand -hex 25)
NODE_REGISTER_TOKEN=$(openssl rand -hex 20)
JOBS_API_TOKEN=$(openssl rand -hex 20)

echo "export SECRET_KEY='$SECRET_KEY'" > .env
echo "export NODE_REGISTER_TOKEN='$NODE_REGISTER_TOKEN'" >> .env
echo "export JOBS_API_TOKEN='$JOBS_API_TOKEN'" >> .env

cp ../manager.supervisor.conf /etc/supervisor/conf.d/woduler.manager.conf
supervisorctl update

echo "NODE_REGISTER_TOKEN = $NODE_REGISTER_TOKEN"
echo "JOBS_API_TOKEN = $JOBS_API_TOKEN"
