# Expected Test Outputs and Reference Data

This document provides expected HTTP responses, server behaviors, and log patterns for each test scenario in both Pre-Fix and Post-Fix implementations.

## Test 001: Small File Upload

### Request
```http
POST /upload HTTP/1.1
Host: localhost:5000 (Pre-Fix) or localhost:5001 (Post-Fix)
Content-Type: multipart/form-data; boundary=----WebKitFormBoundary7MA4YWxkTrZu0gW

------WebKitFormBoundary7MA4YWxkTrZu0gW
Content-Disposition: form-data; name="file"; filename="small_file.txt"
Content-Type: text/plain

[1MB of data]
------WebKitFormBoundary7MA4YWxkTrZu0gW--
```

### Expected Pre-Fix Response (HTTP 200)
```json
{
  "status": "success",
  "message": "File uploaded successfully",
  "filename": "small_file.txt",
  "size": 1048576
}
```

### Expected Post-Fix Response (HTTP 200)
```json
{
  "status": "success",
  "message": "File uploaded successfully",
  "filename": "small_file.txt",
  "size": 1048576
}
```

### Expected Server Logs (Both)
```
2024-01-15 10:23:45,123 - __main__ - INFO - Incoming request: POST /upload from 127.0.0.1
2024-01-15 10:23:45,125 - __main__ - INFO - Processing uploaded file: small_file.txt
2024-01-15 10:23:45,456 - __main__ - INFO - File saved successfully: small_file.txt (1048576 bytes)
```

### Behavior Differences
- Pre-Fix: ✓ Succeeds
- Post-Fix: ✓ Succeeds
- **Identical behavior**

---

## Test 002: Boundary at 100MB Limit

### Request
```http
POST /upload HTTP/1.1
Content-Type: multipart/form-data; boundary=----WebKitFormBoundary7MA4YWxkTrZu0gW

[100MB of form data, exactly at MAX_CONTENT_LENGTH]
```

### Expected Pre-Fix Response (HTTP 200)
```json
{
  "status": "success",
  "message": "File uploaded successfully",
  "filename": "boundary_file.bin",
  "size": 104857600
}
```

### Expected Post-Fix Response (HTTP 200)
```json
{
  "status": "success",
  "message": "File uploaded successfully",
  "filename": "boundary_file.bin",
  "size": 104857600
}
```

### Expected Server Logs (Both)
```
2024-01-15 10:24:00,100 - __main__ - INFO - Incoming request: POST /upload from 127.0.0.1
2024-01-15 10:24:00,105 - __main__ - INFO - Processing uploaded file: boundary_file.bin
2024-01-15 10:24:02,345 - __main__ - INFO - File saved successfully: boundary_file.bin (104857600 bytes)
```

### Behavior Differences
- Pre-Fix: ✓ Accepts at boundary
- Post-Fix: ✓ Accepts at boundary
- **Identical behavior**

---

## Test 003: Oversized Single File (150MB) — CRASH SCENARIO

### Request
```http
POST /upload HTTP/1.1
Content-Type: multipart/form-data; boundary=----WebKitFormBoundary7MA4YWxkTrZu0gW

[150MB of form data, exceeds MAX_CONTENT_LENGTH by 50MB]
```

### Expected Pre-Fix Behavior (CRASH)
- **HTTP Response:** 502 Bad Gateway (or no response if connection dropped)
- **Response Body:** None or generic error page
- **Process Status:** TERMINATED (exit code typically 1 or signal)
- **Test Framework Receives:** ConnectionError or timeout
- **Service Status After:** DOWN (must be restarted)

### Expected Pre-Fix Logs (Truncated at Crash)
```
2024-01-15 10:24:15,100 - __main__ - INFO - Incoming request: POST /upload from 127.0.0.1
2024-01-15 10:24:15,105 - __main__ - INFO - Processing uploaded file: large_file.bin
[Process crashes here - no further logs]
[System: werkzeug detects request exceeds MAX_CONTENT_LENGTH (150MB > 100MB)]
[Werkzeug raises: werkzeug.exceptions.RequestEntityTooLarge]
[Flask does NOT catch exception]
[Exception propagates to WSGI server / crashes worker]
```

### Expected Post-Fix Response (HTTP 413)
```json
{
  "status": "error",
  "message": "File too large",
  "details": "Maximum file size is 100MB",
  "max_size_bytes": 104857600
}
```

### Expected Post-Fix Logs (Graceful Handling)
```
2024-01-15 10:24:30,100 - __main__ - INFO - Incoming request: POST /upload from 127.0.0.1
2024-01-15 10:24:30,105 - __main__ - INFO - Processing uploaded file: large_file.bin
2024-01-15 10:24:30,200 - __main__ - WARNING - Request entity too large: 127.0.0.1 attempted to upload file exceeding 104857600 bytes
[Exception caught and logged]
[HTTP 413 returned to client]
[Process continues running]
```

### Behavior Differences
| Aspect | Pre-Fix | Post-Fix |
| --- | --- | --- |
| HTTP Status | 502 | 413 |
| Process Crash | ✗ YES | ✓ NO |
| Error Details | None | JSON with max_size_bytes |
| Service Status | DOWN | RUNNING |
| Other Concurrent Requests | FAIL (service down) | SUCCEED (unaffected) |

---

## Test 004: Multiple Small Files (5×10MB = 50MB)

### Request
```http
POST /upload_multiple HTTP/1.1
Content-Type: multipart/form-data; boundary=----WebKitFormBoundary7MA4YWxkTrZu0gW

------WebKitFormBoundary7MA4YWxkTrZu0gW
Content-Disposition: form-data; name="files"; filename="file1.txt"
[10MB]
------WebKitFormBoundary7MA4YWxkTrZu0gW
Content-Disposition: form-data; name="files"; filename="file2.txt"
[10MB]
... (5 files total)
------WebKitFormBoundary7MA4YWxkTrZu0gW--
```

### Expected Pre-Fix Response (HTTP 200)
```json
{
  "status": "success",
  "message": "Uploaded 5 files",
  "files": [
    {"filename": "file1.txt", "size": 10485760, "status": "uploaded"},
    {"filename": "file2.txt", "size": 10485760, "status": "uploaded"},
    {"filename": "file3.txt", "size": 10485760, "status": "uploaded"},
    {"filename": "file4.txt", "size": 10485760, "status": "uploaded"},
    {"filename": "file5.txt", "size": 10485760, "status": "uploaded"}
  ]
}
```

### Expected Post-Fix Response (HTTP 200)
```json
{
  "status": "success",
  "message": "Uploaded 5 files",
  "files": [
    {"filename": "file1.txt", "size": 10485760, "status": "uploaded"},
    {"filename": "file2.txt", "size": 10485760, "status": "uploaded"},
    {"filename": "file3.txt", "size": 10485760, "status": "uploaded"},
    {"filename": "file4.txt", "size": 10485760, "status": "uploaded"},
    {"filename": "file5.txt", "size": 10485760, "status": "uploaded"}
  ]
}
```

### Expected Server Logs (Both)
```
2024-01-15 10:25:00,100 - __main__ - INFO - Incoming request: POST /upload_multiple from 127.0.0.1
2024-01-15 10:25:00,105 - __main__ - INFO - Processing file in batch: file1.txt
2024-01-15 10:25:00,500 - __main__ - INFO - Processing file in batch: file2.txt
...
2024-01-15 10:25:05,900 - __main__ - INFO - Batch upload completed: 5 files processed
```

### Behavior Differences
- Pre-Fix: ✓ Succeeds
- Post-Fix: ✓ Succeeds
- **Identical behavior**

---

## Test 005: Oversized Batch (15×10MB = 150MB) — CRASH SCENARIO

### Request
```http
POST /upload_multiple HTTP/1.1
Content-Type: multipart/form-data; boundary=----WebKitFormBoundary7MA4YWxkTrZu0gW

[150MB total in 15 separate form fields]
```

### Expected Pre-Fix Behavior (CRASH)
- **HTTP Response:** 502 Bad Gateway (or connection drop)
- **Process Status:** TERMINATED
- **Service Status:** DOWN
- **Test Framework Receives:** ConnectionError or timeout
- **Logs:** Truncated at crash

### Expected Post-Fix Behavior (GRACEFUL ERROR)
- **HTTP Response:** 413 Payload Too Large
- **Response Body:**
```json
{
  "status": "error",
  "message": "Batch too large",
  "details": "Maximum batch size is 100MB",
  "max_size_bytes": 104857600
}
```
- **Process Status:** RUNNING
- **Service Status:** UP
- **Logs:** Exception caught and logged

### Expected Post-Fix Logs
```
2024-01-15 10:25:20,100 - __main__ - INFO - Incoming request: POST /upload_multiple from 127.0.0.1
2024-01-15 10:25:20,105 - __main__ - INFO - Processing file in batch: batch_file1.txt
...
2024-01-15 10:25:25,200 - __main__ - WARNING - Request entity too large in batch upload: 127.0.0.1 attempted to upload batch exceeding 104857600 bytes
[Exception caught]
[HTTP 413 returned]
```

### Behavior Differences
| Aspect | Pre-Fix | Post-Fix |
| --- | --- | --- |
| HTTP Status | 502 | 413 |
| Process Crash | ✗ YES | ✓ NO |
| Error Details | None | JSON error details |
| Service Status | DOWN | RUNNING |

---

## Health Check Behavior

### Health Endpoint Test
```http
GET /health HTTP/1.1
Host: localhost:5000
```

### Expected Response (Both)
```json
{
  "status": "healthy"
}
```

### Pre-Fix Behavior
- **Before Crash:** HTTP 200 + {"status": "healthy"}
- **During Crash Test:** Request succeeds or fails (depending on timing)
- **After Crash:** HTTP 502 (service down) or Connection refused

### Post-Fix Behavior
- **Before/During/After All Tests:** HTTP 200 + {"status": "healthy"}
- **Consistent availability** even during error handling

---

## Performance Timing Reference

### Small File Upload (1MB)
- **Pre-Fix:** ~0.1-0.2 seconds
- **Post-Fix:** ~0.1-0.2 seconds

### Boundary File (100MB)
- **Pre-Fix:** ~5-10 seconds
- **Post-Fix:** ~5-10 seconds

### Oversized File (150MB, before crash/error)
- **Pre-Fix:** ~2-3 seconds (then crashes)
- **Post-Fix:** ~2-3 seconds (returns HTTP 413)

### Batch 5 Files (50MB total)
- **Pre-Fix:** ~3-5 seconds
- **Post-Fix:** ~3-5 seconds

### Batch 15 Files (150MB, before crash/error)
- **Pre-Fix:** ~7-10 seconds (then crashes)
- **Post-Fix:** ~7-10 seconds (returns HTTP 413)

---

## Error Response Structure

### Pre-Fix Error Responses
- **404 Not Found:**
```json
{
  "error": "Not found"
}
```
- **400 Bad Request:**
```json
{
  "error": "No file part"
}
```
- **500 Internal Server Error (rare):**
```json
{
  "error": "Internal server error"
}
```
- **502 Bad Gateway (during crashes):**
No JSON response; generic error page from reverse proxy or client error

### Post-Fix Error Responses
- **404 Not Found:**
```json
{
  "error": "Not found"
}
```
- **400 Bad Request:**
```json
{
  "status": "error",
  "message": "Bad request",
  "details": "reason"
}
```
- **413 Payload Too Large (NEW):**
```json
{
  "status": "error",
  "message": "File too large",
  "details": "Maximum file size is 100MB",
  "max_size_bytes": 104857600
}
```
- **500 Internal Server Error:**
```json
{
  "status": "error",
  "message": "Internal server error",
  "details": "exception message"
}
```

---

## Test Results JSON Structure

### Pre-Fix Test Result (Crash)
```json
{
  "test_id": "test_003_oversized_single",
  "name": "Single file exceeds 100MB limit",
  "status": "crashed_as_expected",
  "http_status": 502,
  "elapsed_seconds": 2.345,
  "crashed": true,
  "error": "RequestEntityTooLarge triggered - process crashed"
}
```

### Post-Fix Test Result (Graceful Error)
```json
{
  "test_id": "test_003_oversized_single",
  "name": "Single file exceeds 100MB limit",
  "status": "passed",
  "http_status": 413,
  "elapsed_seconds": 2.456,
  "crashed": false,
  "response": {
    "status": "error",
    "message": "File too large",
    "details": "Maximum file size is 100MB",
    "max_size_bytes": 104857600
  },
  "error_handled": true
}
```

---

## Summary Table

| Test | Pre-Fix Status | Pre-Fix HTTP | Post-Fix Status | Post-Fix HTTP | Pre-Fix Crash |
| --- | --- | --- | --- | --- | --- |
| 001: Small (1MB) | ✓ Pass | 200 | ✓ Pass | 200 | No |
| 002: Boundary (100MB) | ✓ Pass | 200 | ✓ Pass | 200 | No |
| 003: Oversized (150MB) | ✗ Crash | 502 | ✓ Pass | 413 | **YES** |
| 004: Batch OK (50MB) | ✓ Pass | 200 | ✓ Pass | 200 | No |
| 005: Batch Large (150MB) | ✗ Crash | 502 | ✓ Pass | 413 | **YES** |

**Key Finding:** Pre-Fix crashes on 2/5 tests (40%); Post-Fix passes all 5 tests (100%)
