import argparse
import os
import sys

from dotenv import load_dotenv

# Ensure the 'src' directory is in the system path for seamless local imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Load variables from the .env file into os.environ
load_dotenv()

# Import the handlers from the ingestion modules
from ingest_datausa import lambda_handler as datausa_lambda_handler
from lambda_function import lambda_handler as bls_lambda_handler


def run_local_lambda(source: str = "datausa"):
    print(f"--- Simulating AWS Lambda Execution Locally ({source}) ---")

    # Mock event and context configurations
    # (Since our specific code doesn't parse data from the event payload, we leave them blank)
    mock_event = {}
    mock_context = None

    if source == "datausa":
        response = datausa_lambda_handler(mock_event, mock_context)
    else:
        response = bls_lambda_handler(mock_event, mock_context)

    print("\n--- Execution Response ---")
    print(f"Status Code: {response['statusCode']}")
    print(f"Response Body: {response['body']}")
    


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the local ingestion lambda")
    parser.add_argument(
        "--source",
        choices=["bls", "datausa"],
        default="datausa",
        help="Which ingestion pipeline to run locally",
    )
    args = parser.parse_args()
    run_local_lambda(args.source)