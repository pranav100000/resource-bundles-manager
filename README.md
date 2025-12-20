# Resource Bundles Manager

Content-addressable storage for resource bundles. Files are stored by SHA-256 hash, so identical files are only stored once.

## Setup

Requires Python 3.13+ and uv.

```bash
uv sync
```

## Usage

Start the server:

```bash
make server
# or: uv run uvicorn resource_bundles.server.main:app --reload --port 8000
```

CLI commands:

```bash
uv run bundle create ./my-files/           # upload files and create a bundle
uv run bundle list                          # list all bundles
uv run bundle info <bundle-id>              # show bundle details
uv run bundle download <bundle-id> -o ./    # download as tar.gz
```

## How it works

The CLI hashes files locally, asks the server which ones it already has, uploads only the missing ones, then creates a bundle referencing those blobs.

```
CLI                              Server
 |                                  |
 |-- hash files locally             |
 |-- POST /blobs/check ------------>|  "which of these do you have?"
 |<-- missing hashes ---------------|
 |-- POST /blobs/{hash} ----------->|  upload missing files
 |-- POST /bundles ---------------->|  create bundle manifest
 |<-- bundle ID --------------------|
```

### Storage layout

Blobs use directory sharding (first 2 chars of hash) so we don't hit filesystem limits (not important for this version but would be necessary to productionize):

```
storage/
├── blobs/
│   ├── ab/
│   │   └── cdef1234...    # full hash: abcdef1234...
│   └── ff/
│       └── 012abc...
└── bundles/
    └── a1b2c3d4e5f6.json
```

## API

| Endpoint | Description |
|----------|-------------|
| `POST /blobs/check` | Check which hashes exist |
| `POST /blobs/{hash}` | Upload blob (server verifies hash) |
| `POST /bundles` | Create bundle from file list |
| `GET /bundles` | List bundles |
| `GET /bundles/{id}` | Get bundle manifest |
| `GET /bundles/{id}/download` | Download as .tar.gz |

## Dev

```bash
make test      # run tests
make lint      # pylint
make fmt       # format with ruff
```

## Config

- `STORAGE_PATH` - where to store blobs/bundles (default: `./storage`)
- `BUNDLE_SERVER_URL` - server URL for CLI (default: `http://localhost:8000`)
