# Verification

Local checks used Windows, Node.js 26.13.1 and isolated Python 3.11.18.
No external-service credentials, cloud databases or blockchain transactions
were used.

| Check | Result |
| --- | --- |
| Dashboard clean workspace install | Passed |
| Dashboard production build | Passed; large-bundle and optional Expo config warnings remain |
| Focused backend configuration tests | 6 passed; one Pydantic deprecation warning |
| Python syntax | 93 sources parsed |
| Package/config parsing | 7 package manifests and changed Node configs passed |
| Documentation/source guard | Passed: 7 documents, 0 failures |

The initial configuration-test environment lacked SQLAlchemy. After installing
the local database dependencies and the documented Pydantic version, all six
tests passed. External sockets are blocked by the test fixtures.

## Reproduce

```sh
npm ci --workspace dashboard --include-workspace-root=false --ignore-scripts
npm run dashboard:build
cd backend
python -m pytest tests/test_local_config.py -q
```

Install `backend/requirements-local.txt` in an isolated Python 3.11 environment
before running backend checks. Configuration tests do not validate issue
processing, authentication end to end, images, payments or chain integration.

Mobile-web, Expo, Flutter, Next.js landing and contract builds were not verified.
No backend integration suite, external AI inference, municipal deployment or
dependency-security audit was performed. See [limitations](limitations.md).
