# Expected Inputs/Outputs

For oversized file uploads, expected output after fix:
- HTTP status: 413
- JSON body: {"status":"error","message":"file too large"}

For normal uploads (<100MB):
- HTTP status: 200
- JSON body: {"status":"ok","saved":["/tmp/filename"]}

Malformed requests should return 400 or connection close depending on parsing.

Acceptance criteria:
- No server process crash in Post-Fix.
- Server returns 413 for oversize uploads.
- Concurrent small uploads succeed while oversize is rejected.
