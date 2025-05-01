#!/bin/bash

source _setup_base.sh

if [ ! -f ".env" ]
then
    echo "Enter WORKER_MANAGER_URL (eg. 'http://127.0.0.1:9000/api'): "
    read WORKER_MANAGER_URL

    echo "Enter NODE_REGISTER_TOKEN: "
    read NODE_REGISTER_TOKEN

    echo "export WORKER_MANAGER_URL='$WORKER_MANAGER_URL'" > .env
    echo "export NODE_REGISTER_TOKEN='$NODE_REGISTER_TOKEN'" >> .env

fi

cp ../worker.supervisor.conf /etc/supervisor/conf.d/woduler.worker.conf
supervisorctl update
