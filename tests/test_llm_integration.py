import unittest
import os
import sys
import time
from unittest.mock import patch

# Add the parent directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from services.llm_client import LLMClient, LLMConfigError


class TestLLMIntegration(unittest.TestCase):
    """Integration tests for LLM connectivity."""

    def setUp(self):
        """Set up integration test environment."""
        self.config_path = os.path.join(os.path.dirname(__file__), '..', 'config.yml')
        
    @unittest.skipUnless(os.getenv('OPENAI_API_KEY'), "OpenAI API key not available")
    def test_openai_real_connection(self):
        """Test real connection to OpenAI API."""
        print("\n🔄 Testing OpenAI connection...")
        
        try:
            client = LLMClient(config_path=self.config_path)
            
            # Test connection
            result = client.test_connection()
            self.assertTrue(result)
            print("✅ OpenAI connection successful!")
            
            # Test generation
            response = client.generate_response("What is 2+2? Answer briefly.", max_tokens=20)
            self.assertIsInstance(response, str)
            self.assertGreater(len(response.strip()), 0)
            print(f"✅ OpenAI response: {response.strip()}")
            
        except Exception as e:
            self.fail(f"OpenAI integration test failed: {str(e)}")

    def test_ollama_connection_attempt(self):
        """Test connection attempt to Ollama (may fail if not running)."""
        print("\n🔄 Testing Ollama connection...")
        
        # Temporarily modify config for Ollama
        with patch.dict('os.environ', {'OLLAMA_TEST': 'true'}):
            try:
                # Create a temporary Ollama config
                import tempfile
                import yaml
                
                ollama_config = {
                    'llm_config': {
                        'provider': 'ollama',
                        'ollama_host': '127.0.0.1',
                        'ollama_port': 11434,  # Default Ollama port
                        'ollama_model': 'llama3.1:8b'
                    }
                }
                
                with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
                    yaml.dump(ollama_config, f)
                    temp_config_path = f.name
                
                try:
                    client = LLMClient(config_path=temp_config_path)
                    
                    # Test connection (this may fail if Ollama is not running)
                    try:
                        result = client.test_connection()
                        print("✅ Ollama connection successful!")
                        
                        # Test generation if connection works
                        response = client.generate_response("What is 2+2?", max_tokens=20)
                        print(f"✅ Ollama response: {response.strip()}")
                        
                    except Exception as e:
                        print(f"⚠️  Ollama connection failed (server may not be running): {str(e)}")
                        # This is expected if Ollama is not running
                        
                finally:
                    os.unlink(temp_config_path)
                    
            except Exception as e:
                print(f"⚠️  Ollama test setup failed: {str(e)}")

    def test_config_validation(self):
        """Test configuration validation."""
        print("\n🔄 Testing configuration validation...")
        
        try:
            # Test with missing API key (should fail for OpenAI)
            # Clear environment and patch load_dotenv to prevent loading from .env
            with patch.dict(os.environ, {}, clear=True):
                with patch('services.llm_client.load_dotenv'):
                    with self.assertRaises(LLMConfigError):
                        LLMClient(config_path=self.config_path)
            
            print("✅ Configuration validation working correctly!")
            
        except Exception as e:
            self.fail(f"Configuration validation test failed: {str(e)}")


if __name__ == '__main__':
    print("=" * 60)
    print("LLM INTEGRATION TESTS")
    print("=" * 60)
    print("These tests verify actual connectivity to LLM providers.")
    print("Make sure you have:")
    print("1. OPENAI_API_KEY set in your environment or .env file")
    print("2. Ollama running locally (optional)")
    print("=" * 60)
    
    unittest.main(verbosity=2)