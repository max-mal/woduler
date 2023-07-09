#!/bin/bash

trap 'kill $(jobs -p)' EXIT

source ../.venv/bin/activate

python3 manage.py periodic &
python3 manage.py runserver
