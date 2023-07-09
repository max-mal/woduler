import base64
import time
from typing import List, Optional
import urllib.request
import argparse
import json
import os


def scheduleCommand(
    command: str,
    args: List[str],
    files: Optional[List[List[str]]] = None,
    requires: Optional[List[List[str]]] = None,
    req_mem=0,
    req_cpu=0,
):
    url = os.environ.get('MANAGER_URL', 'http://127.0.0.1:8000')
    token = os.environ.get('JOBS_API_TOKEN', 'jobs-token')
    body = {
        'name': 'scheduled-command',
        'spec': {
            'type': 'node',
            'command': command,
            'args': args,
            'requirements': {},
            'files': {},
            'requests': {
                'memory': req_mem,
                'cpu': req_cpu,
            }
        }
    }

    if requires is not None:
        for expression, value in requires:
            if value.isdigit():
                value = int(value)
            body['spec']['requirements'][expression] = value

    if files is not None:
        for name, path in files:
            with open(path, 'rb') as f:
                b64encoded = base64.b64encode(f.read())
                body['spec']['files'][name] = b64encoded.decode('ascii')

    req = urllib.request.Request(f'{url}/api/jobs?token={token}')
    req.add_header('Content-Type', 'application/json; charset=utf-8')

    jsondata = json.dumps(body)
    jsondataasbytes = jsondata.encode('utf-8')
    req.add_header('Content-Length', str(len(jsondataasbytes)))
    response = urllib.request.urlopen(req, jsondataasbytes)

    data = response.read().decode('utf-8')
    json_data = json.loads(data)

    return json_data.get('uuid')


def getJobByUUID(uuid: str):
    url = os.environ.get('MANAGER_URL', 'http://127.0.0.1:8000')
    req = urllib.request.Request(f'{url}/api/jobs/{uuid}')
    response = urllib.request.urlopen(req)

    data = response.read().decode('utf-8')
    json_data = json.loads(data)

    return json_data


parser = argparse.ArgumentParser(
    prog='schedule.py',
    description='Schedules Task'
)

parser.add_argument('-w', '--wait', action='store_true')
parser.add_argument('--request_mem', type=int, default=0)
parser.add_argument('--request_cpu', type=int, default=0)
parser.add_argument(
    '-f', '--file',
    metavar=('NAME', 'PATH'),
    type=str,
    nargs=2,
    action='append',
    help='File to include'
)
parser.add_argument(
    '--require',
    metavar=('EXPRESSION', 'VALUE'),
    type=str,
    nargs=2,
    action='append',
    help='node selector'
)
parser.add_argument('executable')
parser.add_argument(
    'args',
    metavar='ARG',
    type=str,
    nargs='*',
    help='args'
)

args = parser.parse_args()

uuid = scheduleCommand(
    command=args.executable,
    args=list(map(lambda item: str(item).lstrip(), args.args)),
    files=args.file,
    req_mem=args.request_mem,
    req_cpu=args.request_cpu,
    requires=args.require,
)
print('UUID:', uuid)

if args.wait:
    while True:
        job = getJobByUUID(uuid)
        if job['status'] > 1:
            print(json.dumps(job, sort_keys=True, indent=4))
            break
        time.sleep(3)
