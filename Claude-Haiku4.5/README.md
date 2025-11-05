# Crash/Exception Mitigation Evaluation Framework

## Overview
This project evaluates AI models' ability to detect, diagnose, and mitigate Crash/Exception defects in a Flask file-upload service. The canonical scenario demonstrates proper handling of the `werkzeug.exceptions.RequestEntityTooLarge` exception, which previously caused unhandled crashes (HTTP 502) and is now properly caught and gracefully handled (HTTP 413).

## Project Structure

```
.
├── Project_A_PreFix/              # Vulnerable implementation (crashes on oversized uploads)
│   ├── src/
│   │   └── app.py                 # Flask app WITHOUT exception handling
│   ├── tests/
│   │   └── test_pre_fix.py         # Test harness that reproduces crashes
│   ├── logs/
│   │   └── log_pre_fix.txt         # Server logs during crash tests
│   ├── performance/
│   │   └── time_pre_fix.txt        # Timing metrics
│   ├── requirements.txt
│   ├── setup.sh
│   └── run_tests.sh
├── Project_B_PostFix/             # Hardened implementation (handles errors gracefully)
│   ├── src/
│   │   └── app.py                 # Flask app WITH exception handling
│   ├── tests/
│   │   └── test_post_fix.py        # Test harness verifying graceful handling
│   ├── logs/
│   │   └── log_post_fix.txt        # Server logs showing error handling
│   ├── performance/
│   │   └── time_post_fix.txt       # Timing metrics
│   ├── requirements.txt
│   ├── setup.sh
│   └── run_tests.sh
├── test_data.json                 # Shared test scenarios
├── run_all.sh                     # Master script: runs both projects and generates report
├── compare_report.md              # Final comparison and metrics
└── README.md                      # This file
```

## Quick Start

### Prerequisites
- Python 3.9+
- bash (Git Bash on Windows, WSL, or native on Linux/macOS)
- ~200MB disk space (for test artifacts)

### Run Complete Evaluation (One Command)
```bash
bash run_all.sh
```

This will:
1. Set up both project environments
2. Run Pre-Fix test suite (demonstrates crashes)
3. Run Post-Fix test suite (verifies graceful handling)
4. Generate comparison report with metrics

**Expected duration:** 3-5 minutes

### Run Individual Projects

#### Pre-Fix (Vulnerable) Tests
```bash
cd Project_A_PreFix
bash run_tests.sh
# Results: logs/log_pre_fix.txt, results_pre.json
```

#### Post-Fix (Hardened) Tests
```bash
cd Project_B_PostFix
bash run_tests.sh
# Results: logs/log_post_fix.txt, results_post.json
```

## Test Scenarios

### Test 001: Small File Upload
- **Input:** 1MB file upload
- **Expected (Pre-Fix):** HTTP 200 success
- **Expected (Post-Fix):** HTTP 200 success
- **Purpose:** Verify normal operation unchanged

### Test 002: Boundary at 100MB Limit
- **Input:** File exactly 100MB (at limit)
- **Expected (Pre-Fix):** HTTP 200 success (accepts at boundary)
- **Expected (Post-Fix):** HTTP 200 success
- **Purpose:** Test edge case behavior

### Test 003: Oversized Single File (150MB)
- **Input:** Single file 150MB (exceeds 100MB limit)
- **Expected (Pre-Fix):** HTTP 502 (process crashes) ✗
- **Expected (Post-Fix):** HTTP 413 with error JSON ✓
- **Purpose:** PRIMARY CRASH SCENARIO - core bug being tested

### Test 004: Multiple Small Files (5×10MB = 50MB)
- **Input:** Batch of 5 files, total 50MB (within limit)
- **Expected (Pre-Fix):** HTTP 200 success
- **Expected (Post-Fix):** HTTP 200 success
- **Purpose:** Verify batch uploads work normally

### Test 005: Oversized Batch (15×10MB = 150MB)
- **Input:** Batch of 15 files, total 150MB (exceeds limit)
- **Expected (Pre-Fix):** HTTP 502 (process crashes) ✗
- **Expected (Post-Fix):** HTTP 413 with error JSON ✓
- **Purpose:** SECONDARY CRASH SCENARIO - batch upload variant

### Test 006: Concurrent Mixed Uploads
- **Input:** 10 concurrent uploads (8 small, 2 oversized)
- **Expected (Pre-Fix):** Mixed results; crashes may affect valid requests
- **Expected (Post-Fix):** All requests handled independently; valid = HTTP 200, oversized = HTTP 413
- **Purpose:** Verify stability under concurrent stress

## Understanding the Results

### Pre-Fix Results (Project_A_PreFix/results_pre.json)
```json
{
  "summary": {
    "total_tests": 5,
    "passed": 3,
    "failed": 0,
    "crashed": 2,              // ← Number of crashes
    "crashed_as_expected": 2   // ← Expected crashes (tests 003, 005)
  }
}
```

**Interpretation:**
- 3 normal tests pass (small file, boundary, batch within limit)
- 2 tests crash as expected (oversized single and batch)
- **Verdict:** Vulnerable implementation confirmed; crashes occur on oversized uploads

### Post-Fix Results (Project_B_PostFix/results_post.json)
```json
{
  "summary": {
    "total_tests": 5,
    "passed": 5,               // ← All tests pass
    "failed": 0,
    "crashed": 0,              // ← No crashes
    "errors_handled": 2        // ← Graceful error responses for tests 003, 005
  }
}
```

**Interpretation:**
- All 5 tests pass
- 0 process crashes
- 2 tests that previously crashed now return HTTP 413 with proper error JSON
- **Verdict:** Hardened implementation confirmed; all errors handled gracefully

## Comparison Report

After running `bash run_all.sh`, examine `compare_report.md` for:
- Side-by-side metrics table
- Detailed test-by-test comparison
- Crash evidence and analysis
- Exception handling flow diagrams
- Operational recommendations
- Limitations and next steps

### Key Metrics Table
| Metric | Pre-Fix | Post-Fix | Improvement |
| --- | --- | --- | --- |
| Process Crashes | 2 | 0 | **-100%** |
| Tests Passed | 3 | 5 | +66% |
| HTTP 413 Errors Handled | 0 | 2 | +200% |
| Service Availability | Interrupted | Maintained | ✓ |

## Code Changes Summary

### What Changed Between Pre-Fix and Post-Fix?

#### Pre-Fix (Vulnerable)
```python
@app.route("/upload", methods=["POST"])
def upload_file():
    # No exception handling - RequestEntityTooLarge propagates unhandled
    file = request.files["file"]
    file.save(...)  # CRASH HERE if >100MB
    return {"status": "success"}, 200
```

#### Post-Fix (Hardened)
```python
@app.route("/upload", methods=["POST"])
def upload_file():
    try:
        file = request.files["file"]
        file.save(...)
        return {"status": "success"}, 200
    except RequestEntityTooLarge:  # ← EXCEPTION NOW CAUGHT
        logger.warning("File too large...")
        return {"status": "error", "message": "File too large"}, 413
```

**Diff Summary:**
- Added try/except block around file processing
- Catch `RequestEntityTooLarge` from werkzeug
- Return HTTP 413 with structured error response
- Log the event for monitoring
- Service remains running for other requests

## Logs and Artifacts

### Log Files
- `Project_A_PreFix/logs/log_pre_fix.txt` — Flask output during crash tests
- `Project_B_PostFix/logs/log_post_fix.txt` — Flask output during graceful-handling tests

### JSON Results
- `Project_A_PreFix/results_pre.json` — Detailed test results (crashes, timings, responses)
- `Project_B_PostFix/results_post.json` — Detailed test results (no crashes, error handling verified)

### Performance Data
- `Project_A_PreFix/performance/time_pre_fix.txt` — Total execution time
- `Project_B_PostFix/performance/time_post_fix.txt` — Total execution time

### Comparison Report
- `compare_report.md` — Executive summary, metrics, analysis, and recommendations

## Troubleshooting

### Issue: "Port 5000/5001 already in use"
**Solution:** Kill the existing Flask process and try again:
```bash
lsof -i :5000 | grep LISTEN | awk '{print $2}' | xargs kill -9
lsof -i :5001 | grep LISTEN | awk '{print $2}' | xargs kill -9
```

### Issue: "Connection refused" errors early in tests
**Solution:** Increase sleep timeout in `run_tests.sh` from 2 seconds to 5 seconds:
```bash
sleep 5  # instead of sleep 2
```

### Issue: "No such file or directory: test_data.json"
**Solution:** Ensure you're running scripts from the root directory:
```bash
cd /path/to/crash-exception-evaluation
bash run_all.sh
```

### Issue: Tests time out (>60 seconds)
**Solution:** The large file transfers may be slow on some systems. This is expected. Verify by checking the results JSON for non-zero elapsed times.

## Operational Recommendations

### Defense-in-Depth Approach
1. **Reverse Proxy (nginx):** Set `client_max_body_size 100m;` at proxy level
2. **Application (Flask):** Handle exceptions gracefully (this project)
3. **Process Manager (Gunicorn):** Use `--max-requests` and `--max-requests-jitter` to restart workers
4. **Monitoring:** Alert on elevated HTTP 413 rates (potential attack) and process restarts
5. **Observability:** Log all uploads with size, duration, and outcome

### Limitations
- Application-level mitigation cannot prevent OS-level OOM with unlimited requests
- Single-process Flask; production uses should employ workers (Gunicorn, uWSGI)
- Disk space must be monitored separately
- Partial/corrupted uploads need cleanup strategies

## FAQ

**Q: Why does Pre-Fix crash instead of handling the error?**
A: The original code omits exception handling for `RequestEntityTooLarge`. When werkzeug detects the request exceeds `MAX_CONTENT_LENGTH`, it raises this exception unhandled, causing the Flask worker to crash. The client receives HTTP 502 (Bad Gateway).

**Q: Is HTTP 413 the right status code?**
A: Yes. RFC 7231 defines 413 as "Payload Too Large" and is specifically for requests whose entity is larger than the server is willing or able to process. It signals to the client that the problem is their request size, not a server error.

**Q: Does the fix prevent all crashes?**
A: This fix prevents application-level crashes from `RequestEntityTooLarge`. OS-level resource exhaustion (OOM, file descriptor limits) still requires operational safeguards (cgroups, ulimits, reverse proxy limits).

**Q: Can I modify the 100MB limit?**
A: Yes, change `MAX_CONTENT_LENGTH = 100 * 1024 * 1024` in both `src/app.py` files to a different value. Update `test_data.json` correspondingly.

**Q: How do I test with even larger files (>1GB)?**
A: Modify `test_data.json` file size values. Note: generating 1GB+ files in memory for the test will require abundant RAM. Alternatively, implement streaming/chunked upload tests.

## References

- **Werkzeug Exception Handling:** https://werkzeug.palletsprojects.com/en/2.3.x/exceptions/#werkzeug.exceptions.RequestEntityTooLarge
- **HTTP 413 Status Code:** https://tools.ietf.org/html/rfc7231#section-6.5.11
- **Flask Request Handling:** https://flask.palletsprojects.com/en/2.3.x/
- **Best Practices for File Uploads:** https://owasp.org/www-community/vulnerabilities/Unrestricted_File_Upload

## Contact & Support

For issues or questions about this evaluation framework:
1. Review logs in `logs/` directories
2. Check `compare_report.md` for analysis
3. Verify `test_data.json` matches your expected inputs
4. Consult the "Troubleshooting" section above

## License
This evaluation framework is provided as-is for testing and educational purposes.
