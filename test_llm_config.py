#!/usr/bin/env python3
"""
Test script to verify LLM client configuration and connection
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_config():
    """Test configuration loading"""
    try:
        import yaml
        with open('config.yml', 'r') as f:
            config = yaml.safe_load(f)
        print("✓ Configuration file loaded successfully")
        print(f"  Provider: {config.get('llm_config', {}).get('provider', 'NOT SET')}")
        print(f"  Ollama Host: {config.get('llm_config', {}).get('ollama_host', 'NOT SET')}")
        print(f"  Ollama Port: {config.get('llm_config', {}).get('ollama_port', 'NOT SET')}")
        print(f"  Ollama Model: {config.get('llm_config', {}).get('ollama_model', 'NOT SET')}")
        return config
    except Exception as e:
        print(f"✗ Configuration error: {e}")
        return None

def test_llm_client(provider='ollama', model_override=None):
    """Test LLM client initialization and connection"""
    try:
        from services.llm_client import LLMClient
        print(f"\n--- Testing {provider.upper()} LLM Client ---")
        if model_override:
            print(f"Using model override: {model_override}")
        
        client = LLMClient(provider_override=provider, ollama_model_override=model_override)
        print("✓ LLM Client initialized")
        
        config = client.get_config()
        print(f"✓ Configuration loaded")
        print(f"  Provider: {config.get('provider')}")
        if provider == 'ollama':
            print(f"  Ollama Model: {config.get('ollama_model')}")
        
        # Test connection
        client.test_connection()
        print("✓ Connection test passed")
        
        # Test model listing for Ollama
        if provider == 'ollama':
            ollama_client = client.get_client()
            if hasattr(ollama_client, 'get_available_models'):
                models = ollama_client.get_available_models()
                print(f"✓ Available models: {models}")
        
        return True
    except Exception as e:
        print(f"✗ LLM Client error: {e}")
        return False

if __name__ == "__main__":
    print("=== LLM Configuration Test ===")
    
    # Test configuration
    config = test_config()
    if not config:
        sys.exit(1)
    
    # Test Ollama client with default model
    test_llm_client('ollama')
    
    # Test Ollama client with model override
    test_llm_client('ollama', 'deepseek-coder-v2:16b-lite-instruct-q4_K_M')
    
    # Test OpenAI client (if API key is available)
    if os.getenv('OPENAI_API_KEY'):
        test_llm_client('openai')
    else:
        print("\n--- Skipping OpenAI test (no API key) ---")
    
    print("\n=== Test Complete ===")