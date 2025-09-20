import os
from dotenv import load_dotenv

print("=== ENVIRONMENT VARIABLE DEBUG ===")

# Check environment before load_dotenv
print(f"OPENAI_API_KEY from os.environ (before load_dotenv): {os.environ.get('OPENAI_API_KEY', 'NOT FOUND')}")

# Load .env file
load_dotenv()
print(f"OPENAI_API_KEY from os.getenv (after load_dotenv): {os.getenv('OPENAI_API_KEY', 'NOT FOUND')}")

# Check if .env file exists
if os.path.exists('.env'):
    print("\n.env file exists. Contents:")
    with open('.env', 'r') as f:
        content = f.read()
        if 'OPENAI_API_KEY' in content:
            # Show first and last few characters for security
            lines = content.strip().split('\n')
            for line in lines:
                if line.startswith('OPENAI_API_KEY'):
                    key_part = line.split('=', 1)[1].strip('"\'')
                    if len(key_part) > 10:
                        print(f"  {line.split('=')[0]}={key_part[:7]}...{key_part[-4:]}")
                    else:
                        print(f"  {line.split('=')[0]}=<short_value>")
        else:
            print("  No OPENAI_API_KEY found in .env file")
else:
    print("\n.env file does not exist")

# Test the key format
api_key = os.getenv('OPENAI_API_KEY')
if api_key:
    print(f"\nAPI Key format check:")
    print(f"  Length: {len(api_key)}")
    print(f"  Starts with 'sk-': {api_key.startswith('sk-')}")
    print(f"  First 10 chars: {api_key[:10]}")
    print(f"  Last 4 chars: {api_key[-4:]}")
else:
    print("\nNo API key found to check format")