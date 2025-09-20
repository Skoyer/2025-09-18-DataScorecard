#!/usr/bin/env python3
"""
Standalone connectivity test script for LLM providers.
This script can be run independently to test LLM connectivity.
"""

import os
import sys
import time
from datetime import datetime

# Add the parent directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from services.llm_client import LLMClient, LLMConfigError


def test_openai_connectivity():
    """Test OpenAI connectivity and basic functionality."""
    print("\n" + "="*50)
    print("🤖 TESTING OPENAI CONNECTIVITY")
    print("="*50)
    
    try:
        # Check if API key is available
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            print("❌ OPENAI_API_KEY not found in environment variables")
            print("   Please set your OpenAI API key in .env file or environment")
            return False
        
        print(f"✅ API Key found: {api_key[:7]}...{api_key[-4:]}")
        
        # Initialize client
        print("🔄 Initializing OpenAI client...")
        client = LLMClient()
        
        # Test connection
        print("🔄 Testing connection...")
        start_time = time.time()
        client.test_connection()
        connection_time = time.time() - start_time
        print(f"✅ Connection successful! ({connection_time:.2f}s)")
        
        # Test generation
        print("🔄 Testing text generation...")
        start_time = time.time()
        prompt = "Explain what data quality means in one sentence."
        response = client.generate_response(prompt, max_tokens=50)
        generation_time = time.time() - start_time
        
        print(f"✅ Generation successful! ({generation_time:.2f}s)")
        print(f"📝 Prompt: {prompt}")
        print(f"🤖 Response: {response.strip()}")
        
        return True
        
    except LLMConfigError as e:
        print(f"❌ Configuration Error: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected Error: {e}")
        return False


def test_ollama_connectivity():
    """Test Ollama connectivity and basic functionality."""
    print("\n" + "="*50)
    print("🦙 TESTING OLLAMA CONNECTIVITY")
    print("="*50)
    
    try:
        # Create Ollama configuration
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
            print("🔄 Initializing Ollama client...")
            client = LLMClient(config_path=temp_config_path)
            
            # Test connection
            print("🔄 Testing connection to Ollama server...")
            start_time = time.time()
            client.test_connection()
            connection_time = time.time() - start_time
            print(f"✅ Connection successful! ({connection_time:.2f}s)")
            
            # Test generation
            print("🔄 Testing text generation...")
            start_time = time.time()
            prompt = "What is data quality? Answer briefly."
            response = client.generate_response(prompt, max_tokens=50)
            generation_time = time.time() - start_time
            
            print(f"✅ Generation successful! ({generation_time:.2f}s)")
            print(f"📝 Prompt: {prompt}")
            print(f"🦙 Response: {response.strip()}")
            
            return True
            
        finally:
            os.unlink(temp_config_path)
            
    except Exception as e:
        print(f"❌ Ollama Error: {e}")
        print("💡 Make sure Ollama is running locally:")
        print("   1. Install Ollama: https://ollama.ai/")
        print("   2. Run: ollama serve")
        print("   3. Pull a model: ollama pull llama3.1:8b")
        return False


def main():
    """Main test runner."""
    print("🚀 LLM CONNECTIVITY TEST SUITE")
    print(f"⏰ Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    results = {
        'openai': False,
        'ollama': False
    }
    
    # Test OpenAI
    results['openai'] = test_openai_connectivity()
    
    # Test Ollama
    results['ollama'] = test_ollama_connectivity()
    
    # Summary
    print("\n" + "="*50)
    print("📊 TEST SUMMARY")
    print("="*50)
    print(f"OpenAI:  {'✅ PASS' if results['openai'] else '❌ FAIL'}")
    print(f"Ollama:  {'✅ PASS' if results['ollama'] else '❌ FAIL'}")
    
    if any(results.values()):
        print("\n🎉 At least one LLM provider is working!")
    else:
        print("\n⚠️  No LLM providers are currently accessible.")
        print("   Check your configuration and network connectivity.")
    
    print(f"\n⏰ Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")


if __name__ == '__main__':
    main()