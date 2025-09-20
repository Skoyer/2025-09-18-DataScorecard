# LLM Client Test Suite

This directory contains comprehensive tests for the LLM client functionality, including unit tests, integration tests, and connectivity verification.

## Test Structure
tests/
├── README.md # This file - test documentation
├── test_llm_client.py # Unit tests for LLMClient class
├── test_llm_integration.py # Integration tests with real APIs
└── test_connectivity.py # Standalone connectivity test script


## Test Files Overview

### 1. `test_llm_client.py` - Unit Tests
- **Purpose**: Tests the LLMClient class functionality without external dependencies
- **Coverage**: Configuration loading, error handling, client initialization
- **Dependencies**: Uses mocks to simulate external services
- **Run Time**: Fast (< 5 seconds)

### 2. `test_llm_integration.py` - Integration Tests  
- **Purpose**: Tests real connectivity to LLM providers
- **Coverage**: Actual API calls to OpenAI and Ollama
- **Dependencies**: Requires valid API keys and running services
- **Run Time**: Moderate (10-30 seconds depending on network)

### 3. `test_connectivity.py` - Standalone Connectivity Test
- **Purpose**: Interactive test script for verifying LLM connectivity
- **Coverage**: End-to-end connectivity verification with detailed output
- **Dependencies**: Same as integration tests but with user-friendly output
- **Run Time**: Moderate (10-30 seconds)

## Prerequisites

### Required Python Packages
```bash
pip install pytest unittest-mock pyyaml python-dotenv requests openai