import unittest
import os
import tempfile
import yaml
from unittest.mock import patch, MagicMock
import sys

# Add the parent directory to the path so we can import from services
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from services.llm_client import LLMClient, LLMConfigError, OllamaClient


class TestLLMClient(unittest.TestCase):
    """Unit tests for LLMClient class."""

    def setUp(self):
        """Set up test fixtures before each test method."""
        # Create a temporary config file for testing
        self.test_config = {
            'llm_config': {
                'provider': 'openai',
                'model': 'gpt-4o-mini',
                'api_key': '',
                'base_url': '',
                'ollama_host': '127.0.0.1',
                'ollama_port': 8000,
                'ollama_model': 'llama3.1:8b'
            }
        }
        
        # Create temporary config file
        self.temp_config = tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False)
        yaml.dump(self.test_config, self.temp_config)
        self.temp_config.close()
        self.config_path = self.temp_config.name

    def tearDown(self):
        """Clean up after each test method."""
        # Remove temporary config file
        if os.path.exists(self.config_path):
            os.unlink(self.config_path)

    def test_config_loading(self):
        """Test that configuration is loaded correctly."""
        with patch.dict(os.environ, {'OPENAI_API_KEY': 'test-key-123'}):
            client = LLMClient(config_path=self.config_path)
            config = client.get_config()
            
            self.assertEqual(config['provider'], 'openai')
            self.assertEqual(config['model'], 'gpt-4o-mini')
            self.assertEqual(config['api_key'], 'test-key-123')

    def test_missing_config_file(self):
        """Test error handling when config file is missing."""
        with self.assertRaises(LLMConfigError) as context:
            LLMClient(config_path='nonexistent.yml')
        
        self.assertIn('Configuration file not found', str(context.exception))

    def test_missing_openai_api_key(self):
        """Test error handling when OpenAI API key is missing."""
        # Clear all environment variables and ensure no OPENAI_API_KEY
        with patch.dict(os.environ, {}, clear=True):
            # Also patch load_dotenv to prevent loading from .env file
            with patch('services.llm_client.load_dotenv'):
                with self.assertRaises(LLMConfigError) as context:
                    LLMClient(config_path=self.config_path)
                
                self.assertIn('OpenAI API key not found', str(context.exception))

    def test_ollama_config(self):
        """Test Ollama configuration loading."""
        # Modify config for Ollama
        ollama_config = self.test_config.copy()
        ollama_config['llm_config']['provider'] = 'ollama'
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
            yaml.dump(ollama_config, f)
            ollama_config_path = f.name
        
        try:
            client = LLMClient(config_path=ollama_config_path)
            config = client.get_config()
            
            self.assertEqual(config['provider'], 'ollama')
            self.assertEqual(config['ollama_host'], '127.0.0.1')
            self.assertEqual(config['ollama_port'], 8000)
        finally:
            os.unlink(ollama_config_path)

    @patch('openai.OpenAI')  # Patch the actual OpenAI import location
    def test_openai_client_creation(self, mock_openai):
        """Test OpenAI client creation."""
        with patch.dict(os.environ, {'OPENAI_API_KEY': 'test-key-123'}):
            client = LLMClient(config_path=self.config_path)
            llm_client = client.get_client()
            
            mock_openai.assert_called_once_with(
                api_key='test-key-123',
                base_url=None
            )

    def test_unsupported_provider(self):
        """Test error handling for unsupported providers."""
        unsupported_config = self.test_config.copy()
        unsupported_config['llm_config']['provider'] = 'unsupported'
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
            yaml.dump(unsupported_config, f)
            unsupported_config_path = f.name
        
        try:
            client = LLMClient(config_path=unsupported_config_path)
            with self.assertRaises(LLMConfigError) as context:
                client.get_client()
            
            self.assertIn('Unsupported LLM provider', str(context.exception))
        finally:
            os.unlink(unsupported_config_path)


class TestOllamaClient(unittest.TestCase):
    """Unit tests for OllamaClient class."""

    def setUp(self):
        """Set up test fixtures."""
        self.client = OllamaClient(host='127.0.0.1', port=8000, model='llama3.1:8b')

    @patch('requests.get')
    def test_connection_success(self, mock_get):
        """Test successful connection to Ollama."""
        mock_response = MagicMock()
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response
        
        result = self.client.test_connection()
        self.assertTrue(result)
        mock_get.assert_called_once_with('http://127.0.0.1:8000/api/tags', timeout=5)

    @patch('requests.get')
    def test_connection_failure(self, mock_get):
        """Test connection failure to Ollama."""
        # Use requests.exceptions.RequestException to match the actual exception handling
        from requests.exceptions import RequestException
        mock_get.side_effect = RequestException("Connection refused")
        
        with self.assertRaises(Exception) as context:
            self.client.test_connection()
        
        self.assertIn('Cannot connect to Ollama server', str(context.exception))

    @patch('requests.post')
    def test_generate_success(self, mock_post):
        """Test successful text generation with Ollama."""
        mock_response = MagicMock()
        mock_response.raise_for_status.return_value = None
        mock_response.json.return_value = {'response': 'Test response from Ollama'}
        mock_post.return_value = mock_response
        
        result = self.client.generate("Test prompt", max_tokens=50)
        
        self.assertEqual(result, 'Test response from Ollama')
        mock_post.assert_called_once()

    @patch('requests.post')
    def test_generate_failure(self, mock_post):
        """Test generation failure with Ollama."""
        # Use requests.exceptions.RequestException to match the actual exception handling
        from requests.exceptions import RequestException
        mock_post.side_effect = RequestException("Server error")
        
        with self.assertRaises(Exception) as context:
            self.client.generate("Test prompt")
        
        self.assertIn('Ollama generation failed', str(context.exception))


if __name__ == '__main__':
    unittest.main()