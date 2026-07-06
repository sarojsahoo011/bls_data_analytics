import os
from lambda_function import lambda_handler

# 1. Mock your environment variables
os.environ['BUCKET_NAME'] = 'saroj-s3-input-files'

# 2. Mock a basic AWS event/context
mock_event = {}
mock_context = None

print("Starting local test execution...")
response = lambda_handler(mock_event, mock_context)
print("Execution Response:", response)