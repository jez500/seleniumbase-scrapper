#!/usr/bin/env python3
"""
Integration/Feature tests for API endpoints in server.py
"""
import unittest
import json
import tempfile
import shutil
from pathlib import Path
from unittest.mock import patch, MagicMock, mock_open
import sys
import os

# Add parent directory to path to import server
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import server


class TestHealthEndpoint(unittest.TestCase):
    """Test /health endpoint"""
    
    def setUp(self):
        """Set up test client"""
        server.app.config['TESTING'] = True
        self.client = server.app.test_client()
    
    def test_health_endpoint_returns_200(self):
        """Test that /health endpoint returns 200 status"""
        response = self.client.get('/health')
        self.assertEqual(response.status_code, 200)
    
    def test_health_endpoint_returns_json(self):
        """Test that /health endpoint returns JSON"""
        response = self.client.get('/health')
        self.assertEqual(response.content_type, 'application/json')
    
    def test_health_endpoint_contains_status(self):
        """Test that /health endpoint contains status field"""
        response = self.client.get('/health')
        data = json.loads(response.data)
        
        self.assertIn('status', data)
        self.assertEqual(data['status'], 'healthy')
    
    def test_health_endpoint_contains_service_name(self):
        """Test that /health endpoint contains service field"""
        response = self.client.get('/health')
        data = json.loads(response.data)
        
        self.assertIn('service', data)
        self.assertEqual(data['service'], 'seleniumbase-api')


class TestRootEndpoint(unittest.TestCase):
    """Test / (root) endpoint"""
    
    def setUp(self):
        """Set up test client"""
        server.app.config['TESTING'] = True
        self.client = server.app.test_client()
    
    def test_root_endpoint_returns_200(self):
        """Test that / endpoint returns 200 status"""
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
    
    def test_root_endpoint_returns_json(self):
        """Test that / endpoint returns JSON"""
        response = self.client.get('/')
        self.assertEqual(response.content_type, 'application/json')
    
    def test_root_endpoint_contains_service_info(self):
        """Test that / endpoint contains service information"""
        response = self.client.get('/')
        data = json.loads(response.data)
        
        self.assertIn('service', data)
        self.assertIn('version', data)
        self.assertEqual(data['service'], 'SeleniumBase API')
    
    def test_root_endpoint_contains_endpoints_documentation(self):
        """Test that / endpoint contains endpoints documentation"""
        response = self.client.get('/')
        data = json.loads(response.data)
        
        self.assertIn('endpoints', data)
        self.assertIn('/api/article', data['endpoints'])
        self.assertIn('/health', data['endpoints'])
    
    def test_root_endpoint_article_docs_complete(self):
        """Test that /api/article documentation is complete"""
        response = self.client.get('/')
        data = json.loads(response.data)
        
        article_docs = data['endpoints']['/api/article']
        self.assertIn('method', article_docs)
        self.assertIn('description', article_docs)
        self.assertIn('parameters', article_docs)
        self.assertIn('example', article_docs)


class TestArticleEndpointBasics(unittest.TestCase):
    """Test basic functionality of /api/article endpoint"""
    
    def setUp(self):
        """Set up test client and temp directories"""
        server.app.config['TESTING'] = True
        self.client = server.app.test_client()
        
        # Create temporary directories
        self.temp_cache_dir = tempfile.mkdtemp()
        self.temp_screenshots_dir = tempfile.mkdtemp()
        self.temp_user_scripts_dir = tempfile.mkdtemp()
        
        # Store original directories
        self.original_cache_dir = server.CACHE_DIR
        self.original_screenshots_dir = server.SCREENSHOTS_DIR
        self.original_user_scripts_dir = server.USER_SCRIPTS_DIR
        
        # Replace with temp directories
        server.CACHE_DIR = Path(self.temp_cache_dir)
        server.SCREENSHOTS_DIR = Path(self.temp_screenshots_dir)
        server.USER_SCRIPTS_DIR = Path(self.temp_user_scripts_dir)
    
    def tearDown(self):
        """Clean up temp directories"""
        shutil.rmtree(self.temp_cache_dir, ignore_errors=True)
        shutil.rmtree(self.temp_screenshots_dir, ignore_errors=True)
        shutil.rmtree(self.temp_user_scripts_dir, ignore_errors=True)
    
    def test_article_endpoint_requires_url(self):
        """Test that /api/article returns error without URL parameter"""
        response = self.client.get('/api/article')
        
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertIn('detail', data)
        self.assertEqual(data['detail'][0]['type'], 'missing_parameter')
    
    def test_article_endpoint_error_format(self):
        """Test that error responses follow the correct format"""
        response = self.client.get('/api/article')
        
        data = json.loads(response.data)
        self.assertIn('detail', data)
        self.assertIsInstance(data['detail'], list)
        self.assertIn('type', data['detail'][0])
        self.assertIn('msg', data['detail'][0])
    
    @patch('endpoints.article.Driver')
    def test_article_endpoint_with_url(self, mock_driver_class):
        """Test that /api/article works with URL parameter"""
        # Mock the Driver
        mock_driver = MagicMock()
        mock_driver_class.return_value = mock_driver
        mock_driver.current_url = 'https://example.com'
        mock_driver.page_source = '<html><head><title>Test</title></head><body><p>Content</p></body></html>'
        
        response = self.client.get('/api/article?url=https://example.com')
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        
        # Verify response structure
        self.assertIn('id', data)
        self.assertIn('url', data)
        self.assertIn('title', data)
        self.assertIn('content', data)
    
    @patch('endpoints.article.Driver')
    def test_article_endpoint_returns_all_required_fields(self, mock_driver_class):
        """Test that /api/article returns all required fields"""
        mock_driver = MagicMock()
        mock_driver_class.return_value = mock_driver
        mock_driver.current_url = 'https://example.com/article'
        mock_driver.page_source = '''
        <html lang="en">
        <head>
            <title>Test Article</title>
            <meta name="description" content="Test description">
            <meta name="author" content="Test Author">
        </head>
        <body>
            <article>
                <h1>Article Title</h1>
                <p>Article content here</p>
            </article>
        </body>
        </html>
        '''
        
        response = self.client.get('/api/article?url=https://example.com/article')
        data = json.loads(response.data)
        
        # Check all required fields
        required_fields = [
            'id', 'url', 'domain', 'title', 'byline', 'excerpt',
            'siteName', 'content', 'textContent', 'length', 'lang',
            'dir', 'publishedTime', 'fullContent', 'date', 'query',
            'meta', 'resultUri', 'screenshotUri'
        ]
        
        for field in required_fields:
            self.assertIn(field, data, f"Missing required field: {field}")
    
    @patch('endpoints.article.Driver')
    def test_article_endpoint_driver_called_correctly(self, mock_driver_class):
        """Test that Driver is instantiated with correct parameters"""
        mock_driver = MagicMock()
        mock_driver_class.return_value = mock_driver
        mock_driver.current_url = 'https://example.com'
        mock_driver.page_source = '<html><body>Test</body></html>'
        
        self.client.get('/api/article?url=https://example.com')
        
        # Verify Driver was called
        mock_driver_class.assert_called_once()
        call_kwargs = mock_driver_class.call_args[1]
        
        self.assertEqual(call_kwargs['browser'], 'chrome')
        self.assertTrue(call_kwargs['headless'])
        self.assertTrue(call_kwargs['uc'])
    
    @patch('endpoints.article.Driver')
    def test_article_endpoint_driver_quit_called(self, mock_driver_class):
        """Test that Driver.quit() is always called"""
        mock_driver = MagicMock()
        mock_driver_class.return_value = mock_driver
        mock_driver.current_url = 'https://example.com'
        mock_driver.page_source = '<html><body>Test</body></html>'
        
        self.client.get('/api/article?url=https://example.com')
        
        # Verify quit was called
        mock_driver.quit.assert_called_once()
    
    @patch('endpoints.article.Driver')
    def test_article_endpoint_applies_cookies_and_headers(self, mock_driver_class):
        """Test that extra-http-headers reach the browser before the page loads"""
        mock_driver = MagicMock()
        mock_driver_class.return_value = mock_driver
        mock_driver.current_url = 'https://example.com'
        mock_driver.page_source = '<html><body>Test</body></html>'

        self.client.get('/api/article', query_string={
            'url': 'https://example.com',
            'extra-http-headers': 'X-Test:1;Cookie:a=1; b=2',
        })

        calls = [c.args for c in mock_driver.execute_cdp_cmd.call_args_list]
        self.assertIn(('Network.setCookie', {'name': 'a', 'value': '1', 'url': 'https://example.com'}), calls)
        self.assertIn(('Network.setCookie', {'name': 'b', 'value': '2', 'url': 'https://example.com'}), calls)
        self.assertIn(('Network.setExtraHTTPHeaders', {'headers': {'X-Test': '1'}}), calls)
        names = [c[0] for c in mock_driver.method_calls]
        self.assertLess(names.index('execute_cdp_cmd'), names.index('get'))

    @patch('endpoints.article.Driver')
    def test_article_endpoint_without_extra_headers_skips_cdp(self, mock_driver_class):
        """Test that no CDP commands are sent without extra-http-headers"""
        mock_driver = MagicMock()
        mock_driver_class.return_value = mock_driver
        mock_driver.current_url = 'https://example.com'
        mock_driver.page_source = '<html><body>Test</body></html>'

        self.client.get('/api/article?url=https://example.com')

        mock_driver.execute_cdp_cmd.assert_not_called()

    @patch('endpoints.article.Driver')
    def test_article_endpoint_handles_driver_exception(self, mock_driver_class):
        """Test that endpoint handles exceptions from Driver"""
        mock_driver = MagicMock()
        mock_driver_class.return_value = mock_driver
        mock_driver.get.side_effect = Exception("Connection error")
        
        response = self.client.get('/api/article?url=https://example.com')
        
        self.assertEqual(response.status_code, 500)
        data = json.loads(response.data)
        self.assertIn('detail', data)
        self.assertEqual(data['detail'][0]['type'], 'fetch_error')

    @patch('endpoints.article.reap_abandoned_child_processes')
    @patch('endpoints.article.Driver')
    def test_article_endpoint_reaps_after_success(
        self, mock_driver_class, mock_reap
    ):
        """Test that the endpoint reaps abandoned children after a scrape"""
        mock_driver = MagicMock()
        mock_driver_class.return_value = mock_driver
        mock_driver.current_url = 'https://example.com'
        mock_driver.page_source = '<html><body>Test</body></html>'

        self.client.get('/api/article?url=https://example.com')

        mock_reap.assert_called_once()

    @patch('endpoints.article.reap_abandoned_child_processes')
    @patch('endpoints.article.Driver')
    def test_article_endpoint_reaps_after_driver_init_failure(
        self, mock_driver_class, mock_reap
    ):
        """Test that the endpoint reaps when Driver() itself fails"""
        mock_driver_class.side_effect = Exception("Chrome failed to start")

        response = self.client.get('/api/article?url=https://example.com')

        self.assertEqual(response.status_code, 500)
        mock_reap.assert_called_once()

    @patch('endpoints.article.reap_abandoned_child_processes')
    @patch('endpoints.article.Driver')
    def test_article_endpoint_reaps_when_quit_fails(
        self, mock_driver_class, mock_reap
    ):
        """Test that a failing quit() does not skip the reap"""
        mock_driver = MagicMock()
        mock_driver_class.return_value = mock_driver
        mock_driver.current_url = 'https://example.com'
        mock_driver.page_source = '<html><body>Test</body></html>'
        mock_driver.quit.side_effect = Exception("quit failed")

        response = self.client.get('/api/article?url=https://example.com')

        self.assertEqual(response.status_code, 200)
        mock_reap.assert_called_once()


class TestArticleEndpointParameters(unittest.TestCase):
    """Test parameter handling in /api/article endpoint"""
    
    def setUp(self):
        """Set up test client and temp directories"""
        from endpoints import article, health, root
        from flask import Flask
        
        self.app = Flask(__name__)
        self.app.config['TESTING'] = True
        self.client = self.app.test_client()
        
        self.temp_cache_dir = tempfile.mkdtemp()
        self.temp_screenshots_dir = tempfile.mkdtemp()
        self.temp_user_scripts_dir = tempfile.mkdtemp()
        
        health.register_routes(self.app)
        root.register_routes(self.app)
        article.register_routes(
            self.app, Path(self.temp_cache_dir), Path(self.temp_user_scripts_dir), Path(self.temp_screenshots_dir),
            server.DEFAULT_CACHE, server.DEFAULT_FULL_CONTENT, server.DEFAULT_SCREENSHOT,
            server.DEFAULT_USER_SCRIPTS, server.DEFAULT_USER_SCRIPTS_TIMEOUT, server.DEFAULT_INCOGNITO,
            server.DEFAULT_TIMEOUT, server.DEFAULT_WAIT_UNTIL, server.DEFAULT_SLEEP, server.DEFAULT_RESOURCE,
            server.DEFAULT_VIEWPORT_WIDTH, server.DEFAULT_VIEWPORT_HEIGHT, server.DEFAULT_SCREEN_WIDTH,
            server.DEFAULT_SCREEN_HEIGHT, server.DEFAULT_DEVICE, server.DEFAULT_SCROLL_DOWN,
            server.DEFAULT_IGNORE_HTTPS_ERRORS, server.DEFAULT_USER_AGENT, server.DEFAULT_LOCALE,
            server.DEFAULT_TIMEZONE, server.DEFAULT_HTTP_CREDENTIALS, server.DEFAULT_EXTRA_HTTP_HEADERS,
            server.DEFAULT_CACHE_TTL
        )
    
    def tearDown(self):
        """Clean up temp directories"""
        shutil.rmtree(self.temp_cache_dir, ignore_errors=True)
        shutil.rmtree(self.temp_screenshots_dir, ignore_errors=True)
        shutil.rmtree(self.temp_user_scripts_dir, ignore_errors=True)
    
    @patch('endpoints.article.Driver')
    def test_article_endpoint_full_content_parameter(self, mock_driver_class):
        """Test full-content parameter includes full HTML"""
        mock_driver = MagicMock()
        mock_driver_class.return_value = mock_driver
        mock_driver.current_url = 'https://example.com'
        mock_driver.page_source = '<html><body>Full HTML content</body></html>'
        
        # Without full-content
        response = self.client.get('/api/article?url=https://example.com')
        data = json.loads(response.data)
        self.assertIsNone(data['fullContent'])
        
        # With full-content
        response = self.client.get('/api/article?url=https://example.com&full-content=true')
        data = json.loads(response.data)
        self.assertIsNotNone(data['fullContent'])
        self.assertIn('Full HTML content', data['fullContent'])
    
    @patch('endpoints.article.Driver')
    def test_article_endpoint_viewport_parameters(self, mock_driver_class):
        """Test viewport-width and viewport-height parameters"""
        mock_driver = MagicMock()
        mock_driver_class.return_value = mock_driver
        mock_driver.current_url = 'https://example.com'
        mock_driver.page_source = '<html><body>Test</body></html>'
        
        response = self.client.get('/api/article?url=https://example.com&viewport-width=1024&viewport-height=768')
        
        self.assertEqual(response.status_code, 200)
        mock_driver.set_window_size.assert_called_once_with(1024, 768)
    
    @patch('endpoints.article.Driver')
    def test_article_endpoint_timeout_parameter(self, mock_driver_class):
        """Test timeout parameter"""
        mock_driver = MagicMock()
        mock_driver_class.return_value = mock_driver
        mock_driver.current_url = 'https://example.com'
        mock_driver.page_source = '<html><body>Test</body></html>'
        
        response = self.client.get('/api/article?url=https://example.com&timeout=30000')
        
        self.assertEqual(response.status_code, 200)
        mock_driver.set_page_load_timeout.assert_called_once_with(30.0)
    
    @patch('endpoints.article.Driver')
    @patch('time.sleep')
    def test_article_endpoint_sleep_parameter(self, mock_sleep, mock_driver_class):
        """Test sleep parameter"""
        mock_driver = MagicMock()
        mock_driver_class.return_value = mock_driver
        mock_driver.current_url = 'https://example.com'
        mock_driver.page_source = '<html><body>Test</body></html>'
        
        response = self.client.get('/api/article?url=https://example.com&sleep=2000')
        
        self.assertEqual(response.status_code, 200)
        # Check that sleep was called with 2.0 seconds
        mock_sleep.assert_called()
        sleep_calls = [call[0][0] for call in mock_sleep.call_args_list]
        self.assertIn(2.0, sleep_calls)
    
    @patch('endpoints.article.Driver')
    def test_article_endpoint_scroll_down_parameter(self, mock_driver_class):
        """Test scroll-down parameter"""
        mock_driver = MagicMock()
        mock_driver_class.return_value = mock_driver
        mock_driver.current_url = 'https://example.com'
        mock_driver.page_source = '<html><body>Test</body></html>'
        
        response = self.client.get('/api/article?url=https://example.com&scroll-down=500')
        
        self.assertEqual(response.status_code, 200)
        # Check that execute_script was called with scroll command
        mock_driver.execute_script.assert_called()
        script_calls = [str(call) for call in mock_driver.execute_script.call_args_list]
        self.assertTrue(any('scrollBy' in str(call) for call in script_calls))
    
    @patch('endpoints.article.Driver')
    def test_article_endpoint_user_scripts_parameter(self, mock_driver_class):
        """Test user-scripts parameter"""
        mock_driver = MagicMock()
        mock_driver_class.return_value = mock_driver
        mock_driver.current_url = 'https://example.com'
        mock_driver.page_source = '<html><body>Test</body></html>'
        
        # Create a test user script
        script_path = Path(self.temp_user_scripts_dir) / 'test-script.js'
        with open(script_path, 'w') as f:
            f.write('console.log("test");')
        
        response = self.client.get('/api/article?url=https://example.com&user-scripts=test-script.js')
        
        self.assertEqual(response.status_code, 200)
        # Verify execute_script was called with user script
        mock_driver.execute_script.assert_called()
    
    @patch('endpoints.article.Driver')
    def test_article_endpoint_incognito_parameter(self, mock_driver_class):
        """Test incognito parameter"""
        mock_driver = MagicMock()
        mock_driver_class.return_value = mock_driver
        mock_driver.current_url = 'https://example.com'
        mock_driver.page_source = '<html><body>Test</body></html>'
        
        response = self.client.get('/api/article?url=https://example.com&incognito=false')
        
        self.assertEqual(response.status_code, 200)
        # Check that Driver was called with incognito=False
        call_kwargs = mock_driver_class.call_args[1]
        self.assertFalse(call_kwargs['incognito'])


class TestArticleEndpointCaching(unittest.TestCase):
    """Test caching functionality in /api/article endpoint"""
    
    def setUp(self):
        """Set up test client and temp directories"""
        from endpoints import article, health, root
        from flask import Flask
        
        self.app = Flask(__name__)
        self.app.config['TESTING'] = True
        self.client = self.app.test_client()
        
        self.temp_cache_dir = tempfile.mkdtemp()
        self.temp_screenshots_dir = tempfile.mkdtemp()
        self.temp_user_scripts_dir = tempfile.mkdtemp()
        
        health.register_routes(self.app)
        root.register_routes(self.app)
        article.register_routes(
            self.app, Path(self.temp_cache_dir), Path(self.temp_user_scripts_dir), Path(self.temp_screenshots_dir),
            server.DEFAULT_CACHE, server.DEFAULT_FULL_CONTENT, server.DEFAULT_SCREENSHOT,
            server.DEFAULT_USER_SCRIPTS, server.DEFAULT_USER_SCRIPTS_TIMEOUT, server.DEFAULT_INCOGNITO,
            server.DEFAULT_TIMEOUT, server.DEFAULT_WAIT_UNTIL, server.DEFAULT_SLEEP, server.DEFAULT_RESOURCE,
            server.DEFAULT_VIEWPORT_WIDTH, server.DEFAULT_VIEWPORT_HEIGHT, server.DEFAULT_SCREEN_WIDTH,
            server.DEFAULT_SCREEN_HEIGHT, server.DEFAULT_DEVICE, server.DEFAULT_SCROLL_DOWN,
            server.DEFAULT_IGNORE_HTTPS_ERRORS, server.DEFAULT_USER_AGENT, server.DEFAULT_LOCALE,
            server.DEFAULT_TIMEZONE, server.DEFAULT_HTTP_CREDENTIALS, server.DEFAULT_EXTRA_HTTP_HEADERS,
            server.DEFAULT_CACHE_TTL
        )
    
    def tearDown(self):
        """Clean up temp directories"""
        shutil.rmtree(self.temp_cache_dir, ignore_errors=True)
        shutil.rmtree(self.temp_screenshots_dir, ignore_errors=True)
        shutil.rmtree(self.temp_user_scripts_dir, ignore_errors=True)
    
    @patch('endpoints.article.Driver')
    def test_article_endpoint_saves_to_cache(self, mock_driver_class):
        """Test that results are saved to cache"""
        mock_driver = MagicMock()
        mock_driver_class.return_value = mock_driver
        mock_driver.current_url = 'https://example.com'
        mock_driver.page_source = '<html><body>Test</body></html>'
        
        response = self.client.get('/api/article?url=https://example.com')
        
        self.assertEqual(response.status_code, 200)
        
        # Check that cache file was created
        cache_files = list(Path(self.temp_cache_dir).glob('*.json'))
        self.assertGreater(len(cache_files), 0)
    
    @patch('endpoints.article.Driver')
    def test_article_endpoint_uses_cache_when_enabled(self, mock_driver_class):
        """Test that cached results are used when cache=true"""
        mock_driver = MagicMock()
        mock_driver_class.return_value = mock_driver
        mock_driver.current_url = 'https://example.com'
        mock_driver.page_source = '<html><body>Test</body></html>'
        
        # First request - creates cache
        response1 = self.client.get('/api/article?url=https://example.com')
        self.assertEqual(response1.status_code, 200)
        
        # Reset mock to verify it's not called again
        mock_driver_class.reset_mock()
        
        # Second request with cache=true
        response2 = self.client.get('/api/article?url=https://example.com&cache=true')
        self.assertEqual(response2.status_code, 200)
        
        # Verify Driver was NOT instantiated again (cache was used)
        mock_driver_class.assert_not_called()
    
    @patch('endpoints.article.Driver')
    def test_article_endpoint_ignores_cache_by_default(self, mock_driver_class):
        """Test that cache is not used by default"""
        mock_driver = MagicMock()
        mock_driver_class.return_value = mock_driver
        mock_driver.current_url = 'https://example.com'
        mock_driver.page_source = '<html><body>Test</body></html>'
        
        # First request - creates cache
        response1 = self.client.get('/api/article?url=https://example.com')
        self.assertEqual(response1.status_code, 200)
        
        # Reset mock
        mock_driver_class.reset_mock()
        
        # Second request without cache parameter
        response2 = self.client.get('/api/article?url=https://example.com')
        self.assertEqual(response2.status_code, 200)
        
        # Verify Driver WAS instantiated again (cache was not used)
        mock_driver_class.assert_called()


class TestArticleEndpointScreenshot(unittest.TestCase):
    """Test screenshot functionality in /api/article endpoint"""
    
    def setUp(self):
        """Set up test client and temp directories"""
        from endpoints import article, health, root
        from flask import Flask
        
        self.app = Flask(__name__)
        self.app.config['TESTING'] = True
        self.client = self.app.test_client()
        
        self.temp_cache_dir = tempfile.mkdtemp()
        self.temp_screenshots_dir = tempfile.mkdtemp()
        self.temp_user_scripts_dir = tempfile.mkdtemp()
        
        health.register_routes(self.app)
        root.register_routes(self.app)
        article.register_routes(
            self.app, Path(self.temp_cache_dir), Path(self.temp_user_scripts_dir), Path(self.temp_screenshots_dir),
            server.DEFAULT_CACHE, server.DEFAULT_FULL_CONTENT, server.DEFAULT_SCREENSHOT,
            server.DEFAULT_USER_SCRIPTS, server.DEFAULT_USER_SCRIPTS_TIMEOUT, server.DEFAULT_INCOGNITO,
            server.DEFAULT_TIMEOUT, server.DEFAULT_WAIT_UNTIL, server.DEFAULT_SLEEP, server.DEFAULT_RESOURCE,
            server.DEFAULT_VIEWPORT_WIDTH, server.DEFAULT_VIEWPORT_HEIGHT, server.DEFAULT_SCREEN_WIDTH,
            server.DEFAULT_SCREEN_HEIGHT, server.DEFAULT_DEVICE, server.DEFAULT_SCROLL_DOWN,
            server.DEFAULT_IGNORE_HTTPS_ERRORS, server.DEFAULT_USER_AGENT, server.DEFAULT_LOCALE,
            server.DEFAULT_TIMEZONE, server.DEFAULT_HTTP_CREDENTIALS, server.DEFAULT_EXTRA_HTTP_HEADERS,
            server.DEFAULT_CACHE_TTL
        )
    
    def tearDown(self):
        """Clean up temp directories"""
        shutil.rmtree(self.temp_cache_dir, ignore_errors=True)
        shutil.rmtree(self.temp_screenshots_dir, ignore_errors=True)
        shutil.rmtree(self.temp_user_scripts_dir, ignore_errors=True)
    
    @patch('endpoints.article.Driver')
    def test_article_endpoint_screenshot_parameter_false(self, mock_driver_class):
        """Test that screenshot is None when screenshot=false"""
        mock_driver = MagicMock()
        mock_driver_class.return_value = mock_driver
        mock_driver.current_url = 'https://example.com'
        mock_driver.page_source = '<html><body>Test</body></html>'
        
        response = self.client.get('/api/article?url=https://example.com')
        data = json.loads(response.data)
        
        self.assertIsNone(data['screenshotUri'])
        mock_driver.save_screenshot.assert_not_called()
    
    @patch('endpoints.article.Driver')
    def test_article_endpoint_screenshot_parameter_true(self, mock_driver_class):
        """Test that screenshot is taken when screenshot=true"""
        mock_driver = MagicMock()
        mock_driver_class.return_value = mock_driver
        mock_driver.current_url = 'https://example.com'
        mock_driver.page_source = '<html><body>Test</body></html>'
        mock_driver.save_screenshot.return_value = True
        
        response = self.client.get('/api/article?url=https://example.com&screenshot=true')
        data = json.loads(response.data)
        
        self.assertIsNotNone(data['screenshotUri'])
        self.assertTrue(data['screenshotUri'].startswith('file://screenshots/'))
        mock_driver.save_screenshot.assert_called_once()

if __name__ == '__main__':
    unittest.main()


class TestBearerTokenAuth(unittest.TestCase):
    """Test that the server enforces a bearer token when one is configured"""

    def setUp(self):
        """Configure a token on the real server app"""
        server.app.config['TESTING'] = True
        self.client = server.app.test_client()
        self.original_tokens = server.app.config.get('API_TOKENS')
        server.app.config['API_TOKENS'] = ['test-token']

    def tearDown(self):
        """Restore the token list the server started with"""
        server.app.config['API_TOKENS'] = self.original_tokens

    def test_health_stays_open(self):
        """Test that /health answers without a token"""
        response = self.client.get('/health')
        self.assertEqual(response.status_code, 200)

    def test_root_requires_a_token(self):
        """Test that / rejects a request with no token"""
        response = self.client.get('/')
        self.assertEqual(response.status_code, 401)

    def test_root_accepts_the_token(self):
        """Test that / answers with a valid token"""
        response = self.client.get(
            '/', headers={'Authorization': 'Bearer test-token'}
        )
        self.assertEqual(response.status_code, 200)

    def test_article_requires_a_token(self):
        """Test that /api/article rejects a request with no token"""
        response = self.client.get('/api/article?url=https://example.com')

        self.assertEqual(response.status_code, 401)
        data = json.loads(response.data)
        self.assertEqual(data['detail'][0]['type'], 'missing_token')

    def test_article_rejects_a_wrong_token(self):
        """Test that /api/article rejects a wrong token"""
        response = self.client.get(
            '/api/article?url=https://example.com',
            headers={'Authorization': 'Bearer wrong'}
        )

        self.assertEqual(response.status_code, 401)
        data = json.loads(response.data)
        self.assertEqual(data['detail'][0]['type'], 'invalid_token')

    @patch('endpoints.article.Driver')
    def test_article_accepts_the_token(self, mock_driver_class):
        """Test that /api/article answers with a valid token"""
        mock_driver = MagicMock()
        mock_driver_class.return_value = mock_driver
        mock_driver.current_url = 'https://example.com'
        mock_driver.page_source = '<html><head><title>T</title></head></html>'

        response = self.client.get(
            '/api/article?url=https://example.com',
            headers={'Authorization': 'Bearer test-token'}
        )

        self.assertEqual(response.status_code, 200)

    @patch('endpoints.article.Driver')
    def test_no_driver_starts_when_the_token_is_missing(
        self, mock_driver_class
    ):
        """Test that a rejected request never starts a browser"""
        self.client.get('/api/article?url=https://example.com')

        mock_driver_class.assert_not_called()


class TestServerWithoutToken(unittest.TestCase):
    """Test that the server stays open when no token is configured"""

    def setUp(self):
        """Clear the token list on the real server app"""
        server.app.config['TESTING'] = True
        self.client = server.app.test_client()
        self.original_tokens = server.app.config.get('API_TOKENS')
        server.app.config['API_TOKENS'] = []

    def tearDown(self):
        """Restore the token list the server started with"""
        server.app.config['API_TOKENS'] = self.original_tokens

    def test_root_answers_without_a_token(self):
        """Test that / answers without a token when none is configured"""
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)

    @patch('endpoints.article.Driver')
    def test_article_answers_without_a_token(self, mock_driver_class):
        """Test that /api/article answers without a configured token"""
        mock_driver = MagicMock()
        mock_driver_class.return_value = mock_driver
        mock_driver.current_url = 'https://example.com'
        mock_driver.page_source = '<html><head><title>T</title></head></html>'

        response = self.client.get('/api/article?url=https://example.com')

        self.assertEqual(response.status_code, 200)
