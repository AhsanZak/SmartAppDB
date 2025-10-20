"""
Generate Secure Keys for Environment Variables
"""
import secrets
import string


def generate_secret_key(length: int = 64) -> str:
    """Generate a cryptographically secure secret key."""
    alphabet = string.ascii_letters + string.digits + string.punctuation
    return ''.join(secrets.choice(alphabet) for _ in range(length))


def generate_api_key(length: int = 32) -> str:
    """Generate a secure API key."""
    return secrets.token_urlsafe(length)


if __name__ == "__main__":
    print("=" * 80)
    print("  SmartMijharrDB - Secure Keys Generator")
    print("=" * 80)
    print()
    
    secret_key = generate_secret_key(64)
    api_key = generate_api_key(32)
    
    print("Generated secure keys:")
    print()
    print(f"SECRET_KEY={secret_key}")
    print()
    print(f"QDRANT_API_KEY={api_key}")
    print()
    print("=" * 80)
    print("  Copy these to your .env file")
    print("=" * 80)

