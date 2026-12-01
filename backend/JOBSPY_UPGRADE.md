# JobSpy v1.5.0 upgrade: change list and implementation notes

## Required changes

1. Upgrade the backend runtime dependency from the repository's vendored JobSpy 1.2.0 to upstream `python-jobspy==1.5.0`.
2. Isolate that dependency from the root `jobspy/` source tree. The repository deliberately preserves `jobspy/`; normal Python import resolution would otherwise load that local 1.2.0 package instead of the installed distribution.
3. Run the backend in a container that copies only `backend/` and installs the pinned upstream distribution. Keep the public static site and vendored source unchanged.
4. Review the adapter for JobSpy 1.5.0 API/return changes: location is a formatted string, job/company keys follow the `JobPost` schema, country selection is represented by `country_indeed`, scraper-level failures are available in `DataFrame.attrs["errors"]`, and SEEK is a new supported board.
5. Keep `jobspy/`, root `pyproject.toml`, and root `poetry.lock` intact. They describe the preserved legacy/vendored package and are not the runtime dependency source for the isolated backend container.
6. Build and run the backend tests inside the container before deploying; the repo's Pages deployment is not a backend test.

## Implementation

`backend/requirements.txt` and `backend/pyproject.toml` pin upstream JobSpy 1.5.0. `backend/Dockerfile` copies only the backend application and requirements, so the repository-root `jobspy/` cannot shadow the installed package. The scraper adapter understands 1.5.0's result fields and reports its per-board error metadata.

## Build and verify

From the repository root:

```sh
docker build -f backend/Dockerfile -t jobsearch-backend:jobspy-1.5.0 .
docker run --rm jobsearch-backend:jobspy-1.5.0 python -c 'import jobspy; from importlib.metadata import version; print(version("python-jobspy"), jobspy.__file__)'
docker run --rm jobsearch-backend:jobspy-1.5.0 pytest -q
```

The `jobspy.__file__` path should be under the container's installed site-packages, not a copied repository `jobspy/` directory. Actual scraping should be smoke-tested only in an authorized deployment and may be affected by board rate limits or blocks.
