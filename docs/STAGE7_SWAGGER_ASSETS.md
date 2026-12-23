# Stage 7 local Swagger UI assets

D-113 pins the browser assets used by `/docs` to the official
`swagger-ui-dist` **5.36.0** npm release. The user approved downloading the
JavaScript, CSS and license notices so the local Swagger page makes no
external asset requests. These four extracted files are committed under
`python/static/swagger_ui/`; the release metadata and complete tarball are
kept only in ignored `local_assets/`. No npm package is installed at runtime.
`.gitattributes` disables line-ending conversion for these upstream files so
their recorded hashes remain valid after a Windows checkout.

## Provenance and verification

- Metadata: `https://registry.npmjs.org/swagger-ui-dist/5.36.0`
- Tarball: `https://registry.npmjs.org/swagger-ui-dist/-/swagger-ui-dist-5.36.0.tgz`
- Registry SHA-512 integrity: `sha512-Lt6/Kb0gXmLdiabLhvso4VdJP9V7qJWB0zh0gzeXUV3+CMOTzMmvpJRSXN7EAjfwixwmoi9ezDbLHiexC7lA9A==`
- Downloaded tarball: 3,561,877 bytes; SHA-256 `685a2b38b5d6eab2dbc096a8596db11cc7409cdb671d2e3bec8f9b017d0d566b`. Its computed SHA-512 exactly matched the registry integrity value before extraction.

| Extracted tarball member | Bytes | SHA-256 |
|---|---:|---|
| `package/swagger-ui-bundle.js` | 1,806,268 | `b164c5a22535e40dae08c00271674a67e437ec195098c55fcedf8ffac7ac3c88` |
| `package/swagger-ui.css` | 205,828 | `7eb9f5a125e4bc9b3f0b71869b66d1a3d7c501f972f53d44ef91c2ae6c5bda5e` |
| `package/LICENSE` | 11,358 | `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30` |
| `package/swagger-ui-bundle.js.LICENSE.txt` | 4,606 | `37eb6e7e59aed57b2c1acf076574b818ea07b74265717e0bd67b59e0baf9abbb` |

`python.api.create_app()` disables FastAPI's CDN-backed default docs and
ReDoc routes, mounts only the pinned local files at `/docs-assets`, and serves
custom Swagger HTML at `/docs` with a `data:` favicon. OpenAPI remains at
`/openapi.json`; the API remains bound by `python.run_api` to `127.0.0.1`.
The Swagger UI online validator is disabled for this local-only interface.

The API-05 synthetic tests assert that the HTML has no HTTP(S) asset reference,
both JS/CSS URLs serve byte-identical files, and ReDoc's CDN route is disabled.
An opt-in one-off headless Chrome smoke on the frozen local gallery blocked all
external page requests: `/docs` loaded; Swagger's file picker and **Execute**
sent a real accepted validation JPEG; search returned HTTP 200, `UNVERIFIED`
and five candidates; a returned photo URL served HTTP 200 JPEG. The browser
reported zero failed requests and zero external request attempts. The probe
script lives only under ignored `tests/bin/`; `docs/RUN_LOCAL_API.md` gives
the repeatable manual browser procedure.
