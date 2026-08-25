"""
Unit tests for TASK-1: Project structure and dependencies
Tests that all required dependencies can be imported successfully.
"""
import pytest


def test_flask_import():
    """Test that Flask can be imported."""
    try:
        import flask
        assert flask.__version__.startswith('3.')
    except ImportError as e:
        pytest.fail(f"Failed to import Flask: {e}")


def test_bcrypt_import():
    """Test that bcrypt can be imported."""
    try:
        import bcrypt
        assert bcrypt.__version__.startswith('4.')
    except ImportError as e:
        pytest.fail(f"Failed to import bcrypt: {e}")


def test_pyjwt_import():
    """Test that PyJWT can be imported."""
    try:
        import jwt
        # PyJWT 2.x has __version__ attribute
        assert hasattr(jwt, '__version__')
    except ImportError as e:
        pytest.fail(f"Failed to import PyJWT: {e}")


def test_email_validator_import():
    """Test that email-validator can be imported."""
    try:
        import email_validator
        assert hasattr(email_validator, '__version__')
    except ImportError as e:
        pytest.fail(f"Failed to import email-validator: {e}")


def test_dotenv_import():
    """Test that python-dotenv can be imported."""
    try:
        import dotenv
        # python-dotenv module is successfully imported
        assert dotenv
    except ImportError as e:
        pytest.fail(f"Failed to import python-dotenv: {e}")


def test_pytest_import():
    """Test that pytest can be imported."""
    try:
        import pytest
        # pytest module is already imported at the top
        assert pytest.__version__
    except ImportError as e:
        pytest.fail(f"Failed to import pytest: {e}")


def test_pytest_flask_import():
    """Test that pytest-flask can be imported."""
    try:
        import pytest_flask
        # pytest-flask doesn't always have __version__, just verify import works
        assert pytest_flask
    except ImportError as e:
        pytest.fail(f"Failed to import pytest-flask: {e}")


def test_all_src_packages_importable():
    """Test that all src packages can be imported."""
    packages = [
        'src',
        'src.api',
        'src.services',
        'src.repositories',
        'src.models',
        'src.utils',
        'src.config',
    ]

    for package in packages:
        try:
            __import__(package)
        except ImportError as e:
            pytest.fail(f"Failed to import {package}: {e}")


def test_directory_structure():
    """Test that the required directory structure exists."""
    import os
    import pathlib

    # Get project root (2 levels up from this test file)
    project_root = pathlib.Path(__file__).parent.parent.parent

    required_dirs = [
        'src/api',
        'src/services',
        'src/repositories',
        'src/models',
        'src/utils',
        'src/config',
        'tests/unit',
        'tests/integration',
    ]

    for dir_path in required_dirs:
        full_path = project_root / dir_path
        assert full_path.exists(), f"Directory {dir_path} does not exist"
        assert full_path.is_dir(), f"{dir_path} is not a directory"


def test_required_files_exist():
    """Test that required configuration files exist."""
    import pathlib

    project_root = pathlib.Path(__file__).parent.parent.parent

    required_files = [
        'requirements.txt',
        '.env.example',
        '.gitignore',
    ]

    for file_path in required_files:
        full_path = project_root / file_path
        assert full_path.exists(), f"Required file {file_path} does not exist"
        assert full_path.is_file(), f"{file_path} is not a file"


def test_gitignore_contains_sensitive_files():
    """Test that .gitignore excludes sensitive files."""
    import pathlib

    project_root = pathlib.Path(__file__).parent.parent.parent
    gitignore_path = project_root / '.gitignore'

    with open(gitignore_path, 'r') as f:
        gitignore_content = f.read()

    required_patterns = ['.env', '*.db', '__pycache__/']

    for pattern in required_patterns:
        assert pattern in gitignore_content, f"Pattern '{pattern}' not found in .gitignore"


def test_env_example_contains_required_variables():
    """Test that .env.example documents all required environment variables."""
    import pathlib

    project_root = pathlib.Path(__file__).parent.parent.parent
    env_example_path = project_root / '.env.example'

    with open(env_example_path, 'r') as f:
        env_content = f.read()

    required_variables = [
        'JWT_SECRET_KEY',
        'JWT_EXPIRATION_HOURS',
        'BCRYPT_WORK_FACTOR',
        'DATABASE_PATH',
        'FLASK_ENV',
    ]

    for variable in required_variables:
        assert variable in env_content, f"Variable '{variable}' not documented in .env.example"


def test_requirements_txt_contains_all_dependencies():
    """Test that requirements.txt contains all required dependencies."""
    import pathlib

    project_root = pathlib.Path(__file__).parent.parent.parent
    requirements_path = project_root / 'requirements.txt'

    with open(requirements_path, 'r') as f:
        requirements_content = f.read()

    required_packages = [
        'Flask==3.1.3',
        'bcrypt==4.1.1',
        'PyJWT==2.13.0',
        'email-validator==2.1.0',
        'python-dotenv==1.2.2',
        'pytest==9.0.3',
        'pytest-flask==1.3.0',
    ]

    for package in required_packages:
        assert package in requirements_content, f"Package '{package}' not found in requirements.txt"
