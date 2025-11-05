#!/usr/bin/env python3
"""
Test harness for Project A (Pre-Fix) - Vulnerable Flask Application
This test suite demonstrates crash scenarios and process failures
"""

import json
import time
import requests
import threading
import subprocess
import psutil
import os
import signal
import logging
from typing import Dict, List, Any, Optional
import tempfile
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
import io

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/test_pre_fix.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class TestHarnessPreFix:
    """Test harness for the vulnerable Flask application"""
    
    def __init__(self, base_url: str = "http://localhost:5000"):
        self.base_url = base_url
        self.results = []
        self.server_process = None
        self.test_data = self.load_test_data()
        self.metrics = {
            'total_tests': 0,
            'passed_tests': 0,
            'failed_tests': 0,
            'crashed_tests': 0,
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'crash_count': 0,
            'average_response_time': 0.0,
            'start_time': time.time()
        }
    
    def load_test_data(self) -> Dict[str, Any]:
        """Load test data from JSON file"""
        try:
            with open('../test_data.json', 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            logger.error("test_data.json not found")
            return {}
    
    def start_server(self) -> bool:
        """Start the Flask server process"""
        try:
            logger.info("Starting Flask server for Project A (Pre-Fix)")
            
            # Start server in background
            self.server_process = subprocess.Popen(
                ['python', 'src/app.py'],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd='.',
                env=os.environ.copy()
            )
            
            # Wait for server to start
            time.sleep(3)
            
            # Check if server is responding
            max_retries = 10
            for i in range(max_retries):
                try:
                    response = requests.get(f"{self.base_url}/health", timeout=5)
                    if response.status_code == 200:
                        logger.info("Server started successfully")
                        return True
                except requests.exceptions.RequestException:
                    if i < max_retries - 1:
                        time.sleep(1)
                        continue
                    else:
                        logger.error("Server failed to start")
                        return False
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to start server: {str(e)}")
            return False
    
    def stop_server(self):
        """Stop the Flask server process"""
        if self.server_process:
            try:
                # Try graceful shutdown first
                self.server_process.terminate()
                self.server_process.wait(timeout=5)
                logger.info("Server stopped gracefully")
            except subprocess.TimeoutExpired:
                # Force kill if necessary
                self.server_process.kill()
                self.server_process.wait()
                logger.info("Server force killed")
            except Exception as e:
                logger.error(f"Error stopping server: {str(e)}")
    
    def is_server_alive(self) -> bool:
        """Check if the server process is still alive"""
        if not self.server_process:
            return False
        
        try:
            # Check process status
            if self.server_process.poll() is not None:
                return False
            
            # Try a simple health check
            response = requests.get(f"{self.base_url}/health", timeout=2)
            return response.status_code == 200
        except:
            return False
    
    def create_test_file(self, size_bytes: int, filename: str = None) -> io.BytesIO:
        """Create a test file of specified size"""
        if filename is None:
            filename = f"test_{size_bytes}.txt"
        
        content = b'A' * size_bytes
        file_obj = io.BytesIO(content)
        file_obj.name = filename
        return file_obj
    
    def run_single_file_test(self, test_case: Dict[str, Any]) -> Dict[str, Any]:
        """Run a single file upload test"""
        test_id = test_case['id']
        logger.info(f"Running test: {test_id}")
        
        start_time = time.time()
        result = {
            'test_id': test_id,
            'test_name': test_case['name'],
            'category': test_case['category'],
            'start_time': start_time,
            'server_alive_before': self.is_server_alive(),
            'request_sent': False,
            'response_received': False,
            'server_alive_after': False,
            'crash_detected': False,
            'http_status': None,
            'response_body': None,
            'response_time': None,
            'error_message': None,
            'pass': False
        }
        
        try:
            # Prepare files for upload
            files = []
            if 'files' in test_case['input']:
                for file_info in test_case['input']['files']:
                    test_file = self.create_test_file(
                        file_info['size_bytes'], 
                        file_info['name']
                    )
                    files.append(('file', (file_info['name'], test_file, file_info['content_type'])))
            
            # Send request
            result['request_sent'] = True
            self.metrics['total_requests'] += 1
            
            try:
                response = requests.post(
                    f"{self.base_url}/upload",
                    files=files,
                    timeout=30
                )
                
                result['response_received'] = True
                result['http_status'] = response.status_code
                result['response_time'] = time.time() - start_time
                
                try:
                    result['response_body'] = response.json()
                except:
                    result['response_body'] = response.text[:500]  # Truncate long responses
                
                if response.status_code < 500:
                    self.metrics['successful_requests'] += 1
                else:
                    self.metrics['failed_requests'] += 1
                
            except requests.exceptions.ConnectionError as e:
                result['error_message'] = f"Connection error: {str(e)}"
                result['crash_detected'] = True
                self.metrics['crashed_tests'] += 1
                self.metrics['crash_count'] += 1
                
            except requests.exceptions.Timeout as e:
                result['error_message'] = f"Request timeout: {str(e)}"
                result['response_time'] = time.time() - start_time
                self.metrics['failed_requests'] += 1
                
            except Exception as e:
                result['error_message'] = f"Request error: {str(e)}"
                self.metrics['failed_requests'] += 1
            
            # Check server status after request
            time.sleep(1)  # Give server time to crash if it's going to
            result['server_alive_after'] = self.is_server_alive()
            
            if not result['server_alive_after'] and result['server_alive_before']:
                result['crash_detected'] = True
                self.metrics['crash_count'] += 1
                logger.warning(f"Server crash detected during test {test_id}")
            
            # Evaluate test results
            expected = test_case['expected_output']['pre_fix']
            
            if test_case['category'] in ['oversize', 'boundary']:
                # For oversize tests, we expect crashes or 502 errors
                if result['crash_detected'] or (result['http_status'] and result['http_status'] >= 500):
                    result['pass'] = True
                    logger.info(f"Test {test_id} PASSED - Expected crash/error occurred")
                else:
                    result['pass'] = False
                    logger.warning(f"Test {test_id} FAILED - Expected crash but got status {result['http_status']}")
            else:
                # For normal tests, we expect success
                if result['http_status'] == 200 and not result['crash_detected']:
                    result['pass'] = True
                    self.metrics['passed_tests'] += 1
                    logger.info(f"Test {test_id} PASSED")
                else:
                    result['pass'] = False
                    self.metrics['failed_tests'] += 1
                    logger.warning(f"Test {test_id} FAILED - Expected success but got status {result['http_status']}")
            
            # Close file objects
            for _, (_, file_obj, _) in files:
                file_obj.close()
                
        except Exception as e:
            result['error_message'] = f"Test execution error: {str(e)}"
            result['pass'] = False
            self.metrics['failed_tests'] += 1
            logger.error(f"Test {test_id} ERROR: {str(e)}")
        
        result['end_time'] = time.time()
        result['duration'] = result['end_time'] - start_time
        
        return result
    
    def run_concurrent_test(self, test_case: Dict[str, Any]) -> Dict[str, Any]:
        """Run concurrent upload tests"""
        test_id = test_case['id']
        logger.info(f"Running concurrent test: {test_id}")
        
        start_time = time.time()
        concurrent_results = []
        
        def run_concurrent_request(req_info):
            """Execute a single concurrent request"""
            req_id = req_info['request_id']
            req_start = time.time()
            
            req_result = {
                'request_id': req_id,
                'start_time': req_start,
                'http_status': None,
                'response_body': None,
                'response_time': None,
                'error_message': None,
                'crash_detected': False
            }
            
            try:
                files = []
                for file_info in req_info['files']:
                    test_file = self.create_test_file(
                        file_info['size_bytes'], 
                        file_info['name']
                    )
                    files.append(('file', (file_info['name'], test_file, file_info['content_type'])))
                
                response = requests.post(
                    f"{self.base_url}/upload",
                    files=files,
                    timeout=30
                )
                
                req_result['http_status'] = response.status_code
                req_result['response_time'] = time.time() - req_start
                
                try:
                    req_result['response_body'] = response.json()
                except:
                    req_result['response_body'] = response.text[:200]
                
                # Close files
                for _, (_, file_obj, _) in files:
                    file_obj.close()
                    
            except requests.exceptions.ConnectionError as e:
                req_result['error_message'] = f"Connection error: {str(e)}"
                req_result['crash_detected'] = True
                
            except Exception as e:
                req_result['error_message'] = f"Request error: {str(e)}"
            
            req_result['end_time'] = time.time()
            return req_result
        
        # Execute concurrent requests
        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = []
            for req_info in test_case['input']['concurrent_requests']:
                future = executor.submit(run_concurrent_request, req_info)
                futures.append(future)
            
            # Collect results
            for future in as_completed(futures, timeout=60):
                try:
                    result = future.result()
                    concurrent_results.append(result)
                except Exception as e:
                    logger.error(f"Concurrent request failed: {str(e)}")
        
        # Analyze results
        total_requests = len(test_case['input']['concurrent_requests'])
        successful_requests = sum(1 for r in concurrent_results if r['http_status'] == 200)
        crashed_requests = sum(1 for r in concurrent_results if r['crash_detected'])
        
        overall_result = {
            'test_id': test_id,
            'test_name': test_case['name'],
            'category': test_case['category'],
            'start_time': start_time,
            'end_time': time.time(),
            'total_concurrent_requests': total_requests,
            'successful_requests': successful_requests,
            'crashed_requests': crashed_requests,
            'server_alive_after': self.is_server_alive(),
            'concurrent_results': concurrent_results,
            'pass': False
        }
        
        # For pre-fix, we expect crashes to affect all requests
        if crashed_requests > 0:
            overall_result['pass'] = True  # Expected behavior for vulnerable version
            self.metrics['crash_count'] += crashed_requests
            logger.info(f"Concurrent test {test_id} PASSED - Expected crashes occurred")
        else:
            overall_result['pass'] = False
            logger.warning(f"Concurrent test {test_id} FAILED - Expected crashes but none occurred")
        
        overall_result['duration'] = overall_result['end_time'] - start_time
        return overall_result
    
    def run_all_tests(self) -> Dict[str, Any]:
        """Run all test cases"""
        logger.info("Starting Pre-Fix test suite")
        self.metrics['start_time'] = time.time()
        
        if not self.start_server():
            logger.error("Failed to start server, aborting tests")
            return {'error': 'Failed to start server'}
        
        try:
            test_cases = self.test_data.get('test_cases', [])
            self.metrics['total_tests'] = len(test_cases)
            
            for test_case in test_cases:
                try:
                    if test_case['category'] == 'concurrency':
                        result = self.run_concurrent_test(test_case)
                    else:
                        result = self.run_single_file_test(test_case)
                    
                    self.results.append(result)
                    
                    # If server crashed, try to restart for next test
                    if not self.is_server_alive():
                        logger.warning("Server crashed, attempting to restart...")
                        self.stop_server()
                        time.sleep(2)
                        if not self.start_server():
                            logger.error("Failed to restart server, stopping tests")
                            break
                    
                    # Small delay between tests
                    time.sleep(1)
                    
                except Exception as e:
                    logger.error(f"Error running test {test_case.get('id', 'unknown')}: {str(e)}")
                    continue
        
        finally:
            self.stop_server()
        
        # Calculate final metrics
        self.metrics['end_time'] = time.time()
        self.metrics['total_duration'] = self.metrics['end_time'] - self.metrics['start_time']
        
        if self.metrics['successful_requests'] > 0:
            total_response_time = sum(r.get('response_time', 0) for r in self.results if r.get('response_time'))
            self.metrics['average_response_time'] = total_response_time / self.metrics['successful_requests']
        
        return {
            'project': 'Project_A_PreFix',
            'test_type': 'vulnerable',
            'results': self.results,
            'metrics': self.metrics,
            'summary': {
                'total_tests': self.metrics['total_tests'],
                'passed_tests': self.metrics['passed_tests'],
                'failed_tests': self.metrics['failed_tests'],
                'crashed_tests': self.metrics['crashed_tests'],
                'crash_count': self.metrics['crash_count'],
                'success_rate': self.metrics['passed_tests'] / max(1, self.metrics['total_tests']),
                'crash_rate': self.metrics['crash_count'] / max(1, self.metrics['total_requests'])
            }
        }
    
    def save_results(self, filename: str = 'results/results_pre.json'):
        """Save test results to file"""
        os.makedirs(os.path.dirname(filename), exist_ok=True)
        with open(filename, 'w') as f:
            json.dump(self.run_all_tests(), f, indent=2, default=str)
        logger.info(f"Results saved to {filename}")

def main():
    """Main test execution"""
    # Ensure directories exist
    os.makedirs('logs', exist_ok=True)
    os.makedirs('results', exist_ok=True)
    
    # Run tests
    test_harness = TestHarnessPreFix()
    results = test_harness.run_all_tests()
    
    # Save results
    test_harness.save_results()
    
    # Print summary
    print("\n" + "="*50)
    print("PROJECT A (PRE-FIX) TEST SUMMARY")
    print("="*50)
    print(f"Total Tests: {results['summary']['total_tests']}")
    print(f"Passed Tests: {results['summary']['passed_tests']}")
    print(f"Failed Tests: {results['summary']['failed_tests']}")
    print(f"Crashed Tests: {results['summary']['crashed_tests']}")
    print(f"Total Crashes: {results['summary']['crash_count']}")
    print(f"Success Rate: {results['summary']['success_rate']:.2%}")
    print(f"Crash Rate: {results['summary']['crash_rate']:.2%}")
    print("="*50)

if __name__ == "__main__":
    main()