import os
import yaml
import requests
from dotenv import load_dotenv

class LLMConfigError(Exception):
    """Custom exception for LLM configuration errors."""
    pass

class LLMClient:
    def __init__(self, config_path='config.yml', provider_override=None, ollama_model_override=None):
        """
        Initializes the LLMClient, loading configuration from a YAML file
        and environment variables.
        """
        # Load environment variables from .env file for local development
        load_dotenv()

        # Load base configuration from the YAML file
        try:
            with open(config_path, 'r') as f:
                self.config = yaml.safe_load(f).get('llm_config', {})
        except FileNotFoundError:
            raise LLMConfigError(f"Configuration file not found at: {config_path}")
        except yaml.YAMLError as e:
            raise LLMConfigError(f"Error parsing YAML configuration: {e}")

        # Apply provider override if provided
        if provider_override and provider_override in ['openai', 'ollama']:
            self.config['provider'] = provider_override

        # Apply Ollama model override if provided
        if self.config['provider'] == 'ollama' and ollama_model_override:
            self.config['ollama_model'] = ollama_model_override

        # ✅ NEW: Expose provider and model as instance attributes
        self.provider = self.config.get('provider', 'unknown')

        # Determine the model based on provider
        if self.provider == 'openai':
            self.model = self.config.get('model', 'gpt-3.5-turbo')
        elif self.provider == 'ollama':
            self.model = self.config.get('ollama_model', 'llama3.1:8b')
        else:
            self.model = 'unknown'

        # Securely retrieve the API key
        self._load_api_key()

        # Initialize the actual client
        self.client = None

    @staticmethod
    def _sanitize_secret(value: str | None) -> str | None:
        """Trim spaces and surrounding quotes from a secret if present."""
        if value is None:
            return None
        v = value.strip()
        if (v.startswith('"') and v.endswith('"')) or (v.startswith("'") and v.endswith("'")):
            v = v[1:-1]
        return v.strip()

    def _load_api_key(self):
        """
        Loads the OpenAI API key, prioritizing the environment variable.
        Raises an error if the key is not found when the provider is OpenAI.
        """
        provider = self.config.get('provider')
        if provider == 'openai':
            # Prioritize environment variable over the config file value
            api_key = os.getenv('OPENAI_API_KEY')
            if not api_key:
                # Fallback to config file (which should be empty or a placeholder)
                api_key = self.config.get('api_key')

            api_key = self._sanitize_secret(api_key)

            if not api_key:
                raise LLMConfigError(
                    "OpenAI API key not found. Please set the OPENAI_API_KEY "
                    "environment variable or add it to your .env file."
                )

            self.config['api_key'] = api_key

    def get_config(self):
        """Returns the fully loaded and validated configuration."""
        return self.config

    def get_client(self):
        """
        Returns an initialized LLM client based on the provider configuration.
        """
        if self.client is not None:
            return self.client

        # Normalize/translate config keys so downstream provider-specific code
        # (like the Ollama branch) can rely on consistent keys.
        # Some YAML files may provide Ollama settings as top-level keys
        # (ollama_host, ollama_port, ollama_model) or nested under an 'ollama'
        # mapping. Prefer explicit ollama_* keys, then nested values, then
        # legacy top-level host/port/model keys.
        provider = self.config.get('provider')
        if provider == 'ollama':
            ollama_section = self.config.get('ollama', {}) or {}
            host = self.config.get('ollama_host') or ollama_section.get('host') or self.config.get('host')
            port = self.config.get('ollama_port') or ollama_section.get('port') or self.config.get('port')
            model = self.config.get('ollama_model') or ollama_section.get('model') or self.config.get('model')

            if host is not None:
                self.config['ollama_host'] = host
            if port is not None:
                self.config['ollama_port'] = port
            if model is not None:
                self.config['ollama_model'] = model
                # ✅ NEW: Update instance attribute when model changes
                self.model = model

        provider = self.config.get('provider')

        if provider == 'openai':
            try:
                from openai import OpenAI
                self.client = OpenAI(
                    api_key=self.config['api_key'],
                    base_url=self._sanitize_secret(self.config.get('base_url')) or None
                )
                return self.client
            except ImportError:
                raise LLMConfigError(
                    "OpenAI library not installed. Run: pip install openai"
                )
        elif provider == 'ollama':
            # For Ollama, we'll use requests directly since there's no official client
            host = self.config.get('ollama_host', '127.0.0.1')
            port = self.config.get('ollama_port', 8000)
            # Store resolved Ollama connection info on the client object for easier debugging.
            # This can be used by connection test helpers to show the attempted host/port.
            self._ollama_debug_info = f"Host: {host}, Port: {port}"
            self.client = OllamaClient(
                host=host,
                port=port,
                model=self.config.get('ollama_model', 'llama3.1:8b')
            )
            return self.client
        else:
            raise LLMConfigError(f"Unsupported LLM provider: {provider}")

    def test_connection(self):
        """
        Tests the connection to the configured LLM provider.
        Returns True if successful, raises exception if failed.
        """
        provider = self.config.get('provider')

        if provider == 'openai':
            return self._test_openai_connection()
        elif provider == 'ollama':
            return self._test_ollama_connection()
        else:
            raise LLMConfigError(f"Cannot test connection for provider: {provider}")

    def _test_openai_connection(self):
        """Test OpenAI API connection."""
        try:
            client = self.get_client()
            # Make a simple API call to test connectivity
            response = client.chat.completions.create(
                model=self.config.get('model', 'gpt-3.5-turbo'),
                messages=[{"role": "user", "content": "Hello, this is a connection test."}],
                max_tokens=10
            )
            return True
        except Exception as e:
            raise LLMConfigError(f"OpenAI connection test failed: {str(e)}")

    def _test_ollama_connection(self):
        """Test Ollama API connection."""
        try:
            client = self.get_client()
            return client.test_connection()
        except Exception as e:
            raise LLMConfigError(f"Ollama connection test failed: {str(e)}")

    def generate_response(self, prompt, max_tokens=100):
        """
        Generate a response using the configured LLM provider.
        """
        provider = self.config.get('provider')

        if provider == 'openai':
            return self._generate_openai_response(prompt, max_tokens)
        elif provider == 'ollama':
            return self._generate_ollama_response(prompt, max_tokens)
        else:
            raise LLMConfigError(f"Cannot generate response for provider: {provider}")

    def _generate_openai_response(self, prompt, max_tokens):
        """Generate response using OpenAI."""
        client = self.get_client()
        response = client.chat.completions.create(
            model=self.config.get('model', 'gpt-3.5-turbo'),
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens
        )
        return response.choices[0].message.content

    def generate_summary(self, profile_results, max_tokens=500):
        """
        Generates a summary of the data quality analysis using the LLM.
        """
        prompt = self._construct_summary_prompt(profile_results)
        return self.generate_response(prompt, max_tokens)

    def _construct_summary_prompt(self, profile_results):
        """
        Constructs a detailed prompt for the LLM to summarize the analysis.
        """
        prompt = (
            "Please provide a summary of the following data quality analysis report.\n"
            "The report includes metrics for each column in the dataset.\n\n"
            "**Analysis Results:**\n"
        )

        for col_name, col_data in profile_results['columns'].items():
            prompt += f"- **Column: {col_name}**\n"
            prompt += f"  - Completeness: {col_data['completeness']:.2%}\n"
            prompt += f"  - Uniqueness: {col_data['uniqueness']:.2%}\n"

        prompt += "\n**Summary Task:**\n"
        prompt += "Based on the metrics above, please provide a brief, human-readable summary of the overall data quality. "
        prompt += "Highlight any columns that might be problematic (e.g., low completeness or low uniqueness) "
        prompt += "and suggest potential next steps for data cleaning or validation."

        return prompt

    def _generate_ollama_response(self, prompt, max_tokens):
        """Generate response using Ollama."""
        client = self.get_client()
        return client.generate(prompt, max_tokens)

class OllamaClient:
    """Client for FastAPI server that proxies to Ollama."""

    def __init__(self, host='127.0.0.1', port=8000, model='llama3.1:8b'):
        self.base_url = f"http://{host}:{port}"
        self.model = model

    def test_connection(self):
        """Test connection to FastAPI server."""
        try:
            response = requests.get(f"{self.base_url}/health", timeout=5)
            response.raise_for_status()
            health_data = response.json()
            if health_data.get('ollama_status') == 'connected':
                return True
            else:
                raise Exception(f"Ollama backend not connected: {health_data.get('ollama_status')}")
        except requests.exceptions.RequestException as e:
            raise Exception(f"Cannot connect to FastAPI server: {str(e)}")

    def generate(self, prompt, max_tokens=100):
        """Generate text using FastAPI server's /chat endpoint."""
        try:
            # Format the request according to your FastAPI server's expected format
            payload = {
                "model": self.model,
                "messages": [
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.7,
                "max_tokens": max_tokens,
                "stream": False
            }

            response = requests.post(
                f"{self.base_url}/chat",
                json=payload,
                timeout=60,
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()

            # Parse the response according to your FastAPI server's format
            response_data = response.json()
            return response_data.get('content', '')

        except requests.exceptions.RequestException as e:
            raise Exception(f"Error communicating with FastAPI server: {str(e)}")
        except KeyError as e:
            raise Exception(f"Unexpected response format from FastAPI server: {str(e)}")

    def get_available_models(self):
        """Get available models from the FastAPI server."""
        try:
            response = requests.get(f"{self.base_url}/models", timeout=10)
            response.raise_for_status()
            models = response.json()
            return [model['name'] for model in models]
        except requests.exceptions.RequestException as e:
            raise Exception(f"Error fetching models from FastAPI server: {str(e)}")