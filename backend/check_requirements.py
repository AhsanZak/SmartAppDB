"""
Check System Requirements
Validates all required dependencies and services
"""
import sys
import subprocess
from pathlib import Path


def check_python_version():
    """Check Python version."""
    print("Checking Python version...")
    version = sys.version_info
    if version.major >= 3 and version.minor >= 11:
        print(f"  ✅ Python {version.major}.{version.minor}.{version.micro}")
        return True
    else:
        print(f"  ❌ Python {version.major}.{version.minor}.{version.micro} (Need 3.11+)")
        return False


def check_mysql():
    """Check MySQL."""
    print("\nChecking MySQL...")
    try:
        result = subprocess.run(
            ["mysql", "--version"],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            print(f"  ✅ {result.stdout.strip()}")
            return True
        else:
            print("  ❌ MySQL not found")
            return False
    except Exception:
        print("  ❌ MySQL not found")
        return False


def check_ollama():
    """Check Ollama."""
    print("\nChecking Ollama...")
    try:
        result = subprocess.run(
            ["ollama", "list"],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            print("  ✅ Ollama is installed")
            
            # Check for required models
            output = result.stdout
            has_llama2 = "llama2" in output
            has_embed = "nomic-embed-text" in output
            
            if has_llama2:
                print("    ✅ llama2 model found")
            else:
                print("    ❌ llama2 model not found (run: ollama pull llama2)")
            
            if has_embed:
                print("    ✅ nomic-embed-text model found")
            else:
                print("    ❌ nomic-embed-text model not found (run: ollama pull nomic-embed-text)")
            
            return has_llama2 and has_embed
        else:
            print("  ❌ Ollama not found")
            return False
    except Exception:
        print("  ❌ Ollama not found")
        print("     Install from: https://ollama.ai/")
        return False


def check_env_file():
    """Check .env file."""
    print("\nChecking .env file...")
    env_path = Path(".env")
    if env_path.exists():
        print("  ✅ .env file exists")
        return True
    else:
        print("  ❌ .env file not found")
        print("     Run: copy env.example .env")
        return False


def check_directories():
    """Check required directories."""
    print("\nChecking required directories...")
    dirs = ["logs", "uploads", "temp"]
    all_exist = True
    
    for dir_name in dirs:
        dir_path = Path(dir_name)
        if dir_path.exists():
            print(f"  ✅ {dir_name}/")
        else:
            print(f"  ⚠️  {dir_name}/ (will be created)")
            dir_path.mkdir(exist_ok=True)
    
    return True


def main():
    """Run all checks."""
    print("=" * 60)
    print("  SmartMijharrDB - System Requirements Check")
    print("=" * 60)
    
    checks = []
    
    checks.append(("Python 3.11+", check_python_version()))
    checks.append(("MySQL", check_mysql()))
    checks.append(("Ollama + Models", check_ollama()))
    checks.append((".env file", check_env_file()))
    checks.append(("Directories", check_directories()))
    
    print("\n" + "=" * 60)
    print("  Summary")
    print("=" * 60)
    
    for name, result in checks:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {name}")
    
    all_passed = all(result for _, result in checks)
    
    print("\n" + "=" * 60)
    if all_passed:
        print("  ✅ All requirements met!")
        print("  Ready to run: python run.py")
    else:
        print("  ❌ Some requirements missing")
        print("  Please install missing components")
    print("=" * 60)
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())

