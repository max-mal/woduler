# Woduler

A distributed job scheduler with a Django-based manager and worker nodes that execute shell commands.

## Overview

Woduler consists of two components:

- **Manager**: Django application that handles job scheduling, worker registration, and job lifecycle management
- **Worker**: Python process that registers with the manager and executes shell jobs

Jobs are scheduled via REST API or CLI, and workers automatically pull assigned jobs based on node fit (resources, tags, and annotations).

## Installation

### Manager

```bash
cd /path/to/woduler
./setup-manager.sh
```

This will:
- Create a Python virtual environment and install dependencies
- Run database migrations
- Generate security tokens (`SECRET_KEY`, `NODE_REGISTER_TOKEN`, `JOBS_API_TOKEN`)
- Configure Supervisor to run the manager

The manager runs on port 8000 by default.

### Worker

```bash
cd /path/to/woduler
./setup-worker.sh
```

During setup, you'll be prompted for:
- `WORKER_MANAGER_URL`: Manager API URL (e.g., `http://127.0.0.1:8000/api`)
- `NODE_REGISTER_TOKEN`: Token from manager setup

The worker will:
- Create a virtual environment and install dependencies
- Register with the manager and start processing jobs

## Worker Registration

Workers automatically register with the manager on startup. They report:

- **Tags**: System (Linux), machine architecture (x86_64), plus custom `WORKER_TAGS` env var
- **Annotations**: Hostname, CPU count, memory (total/available), disk usage, shell concurrency, plus custom `WORKER_ANNOTATION_*` env vars

Workers send periodic pings to stay active. Nodes inactive for >120 seconds are marked inactive.

## Job Creation

### Via API

```bash
curl -X POST "http://127.0.0.1:8000/api/jobs?token=JOBS_API_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "my-job",
    "spec": {
      "type": "node",
      "command": "/bin/echo",
      "args": ["hello", "world"],
      "requirements": {},
      "requests": {"memory": 100, "cpu": 1},
      "files": {},
      "env": {}
    },
    "max_attempts": 3,
    "retry_wait_seconds": 60
  }'
```

Job spec fields:
- `type`: Job type (currently only `node` for shell execution)
- `command`: Executable path
- `args`: Command arguments
- `requirements`: Node selector (e.g., `["eq", "os", "linux"]`)
- `requests`: Resource requests (cpu, memory in MB)
- `files`: Base64-encoded files to include in workdir
- `env`: Environment variables
- `workdir`: Custom working directory

### Via CLI

```bash
bin/schedule.py /bin/echo hello world
```

Options:
- `-w, --wait`: Wait for job completion
- `--request_mem`: Memory request (MB)
- `--request_cpu`: CPU request (cores)
- `-f, --file`: Add file to job (name + path)
- `--require`: Node selector (expression + value)

Example with options:
```bash
bin/schedule.py --request_mem 256 --request_cpu 2 --require os linux --wait my-script.sh arg1 arg2
```

## Key Features

- **Automatic scheduling**: Jobs are automatically assigned to workers based on resource fit
- **Retry logic**: Failed jobs can be retried with configurable wait between attempts
- **Job cancellation**: Running jobs can be cancelled
- **Resource tracking**: Workers report CPU, memory, disk usage; manager tracks available resources
- **Node selectors**: Jobs can specify requirements (e.g., specific OS, architecture)
- **Resource requests**: Jobs can request specific CPU/memory; scheduler respects these
- **Concurrency control**: Workers limit concurrent jobs via `WORKER_SHELL_CONCURRENCY`
- **File injection**: Base64-encoded files are placed in job working directory
- **Log streaming**: Job logs are periodically sent back to manager
- **Health monitoring**: Workers ping manager; inactive nodes are marked offline

## PHP Examples

The `examples/php/` directory contains PHP examples demonstrating job creation:

- **downloader.php** - Download files using aria2c (requires workers with `share` and `aria2c` tags)
- **yt_downloader.php** - Download YouTube videos using yt-dlp
- **site_downloader.php** - Download websites using wget

Each example includes a corresponding `.html` file for the web interface.

To use: configure `$api_token` and `$api_url` in `_common.php` to point to your manager instance.
