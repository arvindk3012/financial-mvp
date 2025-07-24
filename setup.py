#!/usr/bin/env python3
"""
Setup script for Financial Data Analyzer
This script helps with initial setup and configuration
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

def print_header(text):
    print("\n" + "="*50)
    print(f"  {text}")
    print("="*50 + "\n")

def check_python_version():
    """Check if Python version is 3.8 or higher"""
    print("Checking Python version...")
    if sys.version_info < (3, 8):
        print(f"❌ Error: Python 3.8 or higher is required. You have {sys.version}")
        sys.exit(1)
    print(f"✅ Python {sys.version.split()[0]} detected")

def create_virtual_environment():
    """Create virtual environment if it doesn't exist"""
    print("\nChecking virtual environment...")
    venv_path = Path("venv")
    
    if not venv_path.exists():
        print("Creating virtual environment...")
        subprocess.run([sys.executable, "-m", "venv", "venv"], check=True)
        print("✅ Virtual environment created")
    else:
        print("✅ Virtual environment already exists")
    
    # Get the activation command based on OS
    if sys.platform == "win32":
        activate_cmd = "venv\\Scripts\\activate"
    else:
        activate_cmd = "source venv/bin/activate"
    
    print(f"\n💡 To activate the virtual environment, run:")
    print(f"   {activate_cmd}")

def install_dependencies():
    """Install required Python packages"""
    print("\nInstalling dependencies...")
    
    # Determine pip command
    if sys.platform == "win32":
        pip_cmd = "venv\\Scripts\\pip"
    else:
        pip_cmd = "venv/bin/pip"
    
    try:
        subprocess.run([pip_cmd, "install", "-r", "requirements.txt"], check=True)
        print("✅ Dependencies installed successfully")
    except subprocess.CalledProcessError:
        print("❌ Error installing dependencies")
        print("Please activate the virtual environment and run: pip install -r requirements.txt")

def setup_environment_file():
    """Create .env file from template"""
    print("\nSetting up environment configuration...")
    
    env_path = Path(".env")
    env_example_path = Path(".env.example")
    
    if env_path.exists():
        print("⚠️  .env file already exists")
        response = input("Do you want to overwrite it? (y/N): ").lower()
        if response != 'y':
            print("Keeping existing .env file")
            return
    
    if env_example_path.exists():
        shutil.copy(env_example_path, env_path)
        print("✅ Created .env file from template")
        print("\n⚠️  IMPORTANT: Edit .env file and add your:")
        print("   - OpenAI API key")
        print("   - PostgreSQL credentials")
    else:
        print("❌ .env.example file not found")

def check_postgresql():
    """Check if PostgreSQL is available"""
    print("\nChecking PostgreSQL...")
    
    try:
        result = subprocess.run(["psql", "--version"], capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ PostgreSQL detected: {result.stdout.strip()}")
        else:
            raise FileNotFoundError
    except FileNotFoundError:
        print("⚠️  PostgreSQL not found in PATH")
        print("   Please ensure PostgreSQL is installed and accessible")
        print("   Download from: https://www.postgresql.org/download/")

def create_directories():
    """Create necessary directories"""
    print("\nCreating directories...")
    
    directories = ["logs", "uploads", "exports"]
    for dir_name in directories:
        dir_path = Path(dir_name)
        if not dir_path.exists():
            dir_path.mkdir()
            print(f"✅ Created {dir_name}/ directory")
        else:
            print(f"✅ {dir_name}/ directory already exists")

def main():
    print_header("Financial Data Analyzer Setup")
    
    try:
        # Run setup steps
        check_python_version()
        create_virtual_environment()
        install_dependencies()
        setup_environment_file()
        check_postgresql()
        create_directories()
        
        print_header("Setup Complete!")
        
        print("Next steps:")
        print("1. Activate the virtual environment:")
        if sys.platform == "win32":
            print("   venv\\Scripts\\activate")
        else:
            print("   source venv/bin/activate")
        
        print("\n2. Edit .env file with your credentials")
        print("\n3. Create PostgreSQL database:")
        print("   CREATE DATABASE financial_analyzer;")
        print("\n4. Initialize the database:")
        print("   python database/init_db.py")
        print("\n5. Run the application:")
        print("   streamlit run app.py")
        
        print("\n📚 For more information, see README.md")
        
    except Exception as e:
        print(f"\n❌ Setup failed: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()