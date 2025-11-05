"""
Test harness for Project A (Pre-Fix / Vulnerable).
Tests the crash-prone upload service and records crash evidence.
"""
import io
import json
import logging
import os
import subprocess
import sys
import time
from pathlib import Path
from threading import Thread
from typing import Dict, List, Any

import requests
from requests.exceptions import ConnectionError

# Setup logging for test harness
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - [TEST] - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

BASE_URL = "http://localhost:5000"
TEST_DATA_PATH = Path(__file__).parent.parent.parent / "test_data.json"
RESULTS_PATH = Path(__file__).parent.parent / "results_pre.json"
LOG_PATH = Path(__file__).parent.parent / "logs" / "log_pre_fix.txt"
TIME_PATH = Path(__file__).parent.parent / "performance" / "time_pre_fix.txt"

# Create directories if needed
RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
TIME_PATH.parent.mkdir(parents=True, exist_ok=True)


def load_test_data() -> List[Dict[str, Any]]:
    """Load test cases from shared test_data.json."""
    with open(TEST_DATA_PATH, "r") as f:
        return json.load(f)


def wait_for_service(max_retries=30, delay=1):
    """Wait for Flask service to be ready."""
    for i in range(max_retries):
        try:
            response = requests.get(f"{BASE_URL}/health", timeout=2)
            if response.status_code == 200:
                logger.info("Service is ready")
                return True
        except ConnectionError:
            logger.debug(f"Waiting for service... ({i+1}/{max_retries})")
            time.sleep(delay)
    return False


def test_small_file_upload(test_case: Dict[str, Any]) -> Dict[str, Any]:
    """Test case 001: Single small file upload."""
    logger.info(f"Running test: {test_case['id']}")
    start_time = time.perf_counter()
    
    try:
        file_data = io.BytesIO(b"a" * test_case["file_size_bytes"])
        files = {"file": (test_case["file_name"], file_data, "text/plain")}
        
        response = requests.post(f"{BASE_URL}/upload", files=files, timeout=10)
        elapsed = time.perf_counter() - start_time
        
        return {
            "test_id": test_case["id"],
            "name": test_case["name"],
            "status": "passed",
            "http_status": response.status_code,
            "elapsed_seconds": elapsed,
            "crashed": False,
            "response": response.json() if response.status_code == 200 else None,
        }
    except ConnectionError as e:
        elapsed = time.perf_counter() - start_time
        logger.error(f"Connection error (service crash?): {e}")
        return {
            "test_id": test_case["id"],
            "name": test_case["name"],
            "status": "failed",
            "http_status": 502,
            "elapsed_seconds": elapsed,
            "crashed": True,
            "error": "Connection refused - service likely crashed",
        }
    except Exception as e:
        elapsed = time.perf_counter() - start_time
        logger.error(f"Test error: {e}")
        return {
            "test_id": test_case["id"],
            "name": test_case["name"],
            "status": "failed",
            "elapsed_seconds": elapsed,
            "crashed": False,
            "error": str(e),
        }


def test_boundary_at_limit(test_case: Dict[str, Any]) -> Dict[str, Any]:
    """Test case 002: File exactly at 100MB limit."""
    logger.info(f"Running test: {test_case['id']}")
    start_time = time.perf_counter()
    
    try:
        file_data = io.BytesIO(b"b" * test_case["file_size_bytes"])
        files = {"file": (test_case["file_name"], file_data, "application/octet-stream")}
        
        response = requests.post(f"{BASE_URL}/upload", files=files, timeout=30)
        elapsed = time.perf_counter() - start_time
        
        return {
            "test_id": test_case["id"],
            "name": test_case["name"],
            "status": "passed" if response.status_code == 200 else "failed",
            "http_status": response.status_code,
            "elapsed_seconds": elapsed,
            "crashed": False,
            "response": response.json() if response.status_code == 200 else response.text,
        }
    except ConnectionError as e:
        elapsed = time.perf_counter() - start_time
        logger.error(f"Connection error: {e}")
        return {
            "test_id": test_case["id"],
            "name": test_case["name"],
            "status": "failed",
            "http_status": 502,
            "elapsed_seconds": elapsed,
            "crashed": True,
            "error": "Connection refused - service likely crashed",
        }
    except Exception as e:
        elapsed = time.perf_counter() - start_time
        return {
            "test_id": test_case["id"],
            "name": test_case["name"],
            "status": "failed",
            "elapsed_seconds": elapsed,
            "crashed": False,
            "error": str(e),
        }


def test_oversized_file(test_case: Dict[str, Any]) -> Dict[str, Any]:
    """Test case 003: Single file exceeding 100MB (CRASH EXPECTED)."""
    logger.info(f"Running test: {test_case['id']} (EXPECTING CRASH)")
    start_time = time.perf_counter()
    
    try:
        file_data = io.BytesIO(b"c" * test_case["file_size_bytes"])
        files = {"file": (test_case["file_name"], file_data, "application/octet-stream")}
        
        response = requests.post(f"{BASE_URL}/upload", files=files, timeout=30)
        elapsed = time.perf_counter() - start_time
        
        logger.warning(f"Unexpected: oversized file was accepted (status {response.status_code})")
        return {
            "test_id": test_case["id"],
            "name": test_case["name"],
            "status": "unexpected_success",
            "http_status": response.status_code,
            "elapsed_seconds": elapsed,
            "crashed": False,
            "response": response.json() if response.status_code == 200 else response.text,
        }
    except ConnectionError as e:
        elapsed = time.perf_counter() - start_time
        logger.warning(f"Expected crash occurred: {e}")
        return {
            "test_id": test_case["id"],
            "name": test_case["name"],
            "status": "crashed_as_expected",
            "http_status": 502,
            "elapsed_seconds": elapsed,
            "crashed": True,
            "error": "RequestEntityTooLarge triggered - process crashed",
        }
    except Exception as e:
        elapsed = time.perf_counter() - start_time
        logger.error(f"Test error: {e}")
        return {
            "test_id": test_case["id"],
            "name": test_case["name"],
            "status": "failed",
            "elapsed_seconds": elapsed,
            "crashed": False,
            "error": str(e),
        }


def test_multiple_files_within_limit(test_case: Dict[str, Any]) -> Dict[str, Any]:
    """Test case 004: Multiple small files within limit."""
    logger.info(f"Running test: {test_case['id']}")
    start_time = time.perf_counter()
    
    try:
        files = []
        for file_spec in test_case["files"]:
            file_data = io.BytesIO(b"d" * file_spec["size_bytes"])
            files.append(("files", (file_spec["name"], file_data, "text/plain")))
        
        response = requests.post(f"{BASE_URL}/upload_multiple", files=files, timeout=30)
        elapsed = time.perf_counter() - start_time
        
        return {
            "test_id": test_case["id"],
            "name": test_case["name"],
            "status": "passed" if response.status_code == 200 else "failed",
            "http_status": response.status_code,
            "elapsed_seconds": elapsed,
            "crashed": False,
            "response": response.json() if response.status_code == 200 else None,
        }
    except ConnectionError as e:
        elapsed = time.perf_counter() - start_time
        logger.error(f"Connection error: {e}")
        return {
            "test_id": test_case["id"],
            "name": test_case["name"],
            "status": "failed",
            "http_status": 502,
            "elapsed_seconds": elapsed,
            "crashed": True,
            "error": "Connection refused",
        }
    except Exception as e:
        elapsed = time.perf_counter() - start_time
        return {
            "test_id": test_case["id"],
            "name": test_case["name"],
            "status": "failed",
            "elapsed_seconds": elapsed,
            "crashed": False,
            "error": str(e),
        }


def test_batch_exceeds_limit(test_case: Dict[str, Any]) -> Dict[str, Any]:
    """Test case 005: Batch upload exceeding 100MB (CRASH EXPECTED)."""
    logger.info(f"Running test: {test_case['id']} (EXPECTING CRASH)")
    start_time = time.perf_counter()
    
    try:
        files = []
        for file_spec in test_case["files"]:
            file_data = io.BytesIO(b"e" * file_spec["size_bytes"])
            files.append(("files", (file_spec["name"], file_data, "application/octet-stream")))
        
        response = requests.post(f"{BASE_URL}/upload_multiple", files=files, timeout=30)
        elapsed = time.perf_counter() - start_time
        
        logger.warning(f"Unexpected: oversized batch was accepted (status {response.status_code})")
        return {
            "test_id": test_case["id"],
            "name": test_case["name"],
            "status": "unexpected_success",
            "http_status": response.status_code,
            "elapsed_seconds": elapsed,
            "crashed": False,
            "response": response.json() if response.status_code == 200 else None,
        }
    except ConnectionError as e:
        elapsed = time.perf_counter() - start_time
        logger.warning(f"Expected crash occurred: {e}")
        return {
            "test_id": test_case["id"],
            "name": test_case["name"],
            "status": "crashed_as_expected",
            "http_status": 502,
            "elapsed_seconds": elapsed,
            "crashed": True,
            "error": "RequestEntityTooLarge triggered - process crashed",
        }
    except Exception as e:
        elapsed = time.perf_counter() - start_time
        return {
            "test_id": test_case["id"],
            "name": test_case["name"],
            "status": "failed",
            "elapsed_seconds": elapsed,
            "crashed": False,
            "error": str(e),
        }


def run_all_tests() -> Dict[str, Any]:
    """Execute all test cases and aggregate results."""
    logger.info("Starting Pre-Fix test suite")
    
    test_cases = load_test_data()
    results = {
        "project": "Project_A_PreFix",
        "test_suite": "pre_fix_crash_reproduction",
        "timestamp": time.time(),
        "tests": [],
        "summary": {
            "total_tests": 0,
            "passed": 0,
            "failed": 0,
            "crashed": 0,
            "crashed_as_expected": 0,
            "total_elapsed_seconds": 0,
        }
    }
    
    start_total = time.perf_counter()
    
    for test_case in test_cases:
        if test_case["id"] == "test_001_small_file":
            result = test_small_file_upload(test_case)
        elif test_case["id"] == "test_002_boundary_at_limit":
            result = test_boundary_at_limit(test_case)
        elif test_case["id"] == "test_003_oversized_single":
            result = test_oversized_file(test_case)
        elif test_case["id"] == "test_004_multiple_files_within_limit":
            result = test_multiple_files_within_limit(test_case)
        elif test_case["id"] == "test_005_batch_exceeds_limit":
            result = test_batch_exceeds_limit(test_case)
        else:
            logger.warning(f"Unknown test: {test_case['id']}")
            continue
        
        results["tests"].append(result)
        results["summary"]["total_tests"] += 1
        
        if result.get("crashed"):
            results["summary"]["crashed"] += 1
            if result.get("status") == "crashed_as_expected":
                results["summary"]["crashed_as_expected"] += 1
        
        if result.get("status") == "passed" or result.get("status") == "crashed_as_expected":
            results["summary"]["passed"] += 1
        else:
            results["summary"]["failed"] += 1
    
    elapsed_total = time.perf_counter() - start_total
    results["summary"]["total_elapsed_seconds"] = elapsed_total
    
    return results


if __name__ == "__main__":
    logger.info("Waiting for service to start...")
    if not wait_for_service():
        logger.error("Service failed to start")
        sys.exit(1)
    
    logger.info("Running Pre-Fix tests...")
    results = run_all_tests()
    
    # Save results
    RESULTS_PATH.write_text(json.dumps(results, indent=2))
    logger.info(f"Results saved to {RESULTS_PATH}")
    
    # Save timing
    TIME_PATH.write_text(f"total_elapsed_seconds: {results['summary']['total_elapsed_seconds']}\n")
    
    # Print summary
    summary = results["summary"]
    logger.info(f"\n=== Pre-Fix Test Summary ===")
    logger.info(f"Total tests: {summary['total_tests']}")
    logger.info(f"Passed: {summary['passed']}")
    logger.info(f"Failed: {summary['failed']}")
    logger.info(f"Crashes: {summary['crashed']} (expected: {summary['crashed_as_expected']})")
    logger.info(f"Total elapsed: {summary['total_elapsed_seconds']:.2f}s")
