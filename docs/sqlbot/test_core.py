import os
import sys
import json

# Add current directory to path so we can import our core modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core.engine import QueryEngine
from core.db_client import DBClient
from core.models import LLMConfig

def test_core():
    # 1. Setup Mock/Test config
    # Note: In a real test we'd need valid LLM credentials.
    # For verification of structure and logic flow, we'll see if it initializes and handles errors correctly.
    llm_config = LLMConfig(
        model_type="openai",
        model_name="gpt-3.5-turbo",
        api_key="sk-dummy",
        api_base_url="https://api.openai.com/v1"
    )

    db_config = {
        "database": "simple_sqlbot.db"
    }

    try:
        db_client = DBClient("sqlite", db_config)
        print("DBClient initialized.")

        # Test schema retrieval
        schema = db_client.get_schema_info()
        print(f"Schema info retrieved (first 100 chars): {schema[:100]}...")

        # Test engine initialization
        # templates_dir is backend/templates relative to repo root
        templates_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../backend/templates')
        engine = QueryEngine(llm_config, db_client, templates_dir)
        print("QueryEngine initialized.")

        # We won't run smart_query because it needs a real LLM key,
        # but we can verify the SQL extraction logic part by mocking it if needed.
        # For now, initializing and getting schema is a good sign of basic wiring.

        print("Basic core logic verification successful.")
    except Exception as e:
        print(f"Verification failed: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_core()
