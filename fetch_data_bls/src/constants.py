import os

# API Configurations
DATAUSA_API_URL = (
    "https://honolulu-api.datausa.io/tesseract/data.jsonrecords?"
    "cube=acs_yg_total_population_1&"
    "drilldowns=Year%2CNation&"
    "locale=en&"
    "measures=Population"
)

# Network Configurations
API_TIMEOUT_SECONDS = 30
HTTP_USER_AGENT = "DataPipeline/1.0 (Data Engineering Ingestion)"

# Target Storage Configurations
# Reads from Terraform-injected environment variable, defaults to a fallback for local testing
S3_BUCKET_NAME = os.environ.get('BUCKET_NAME', 'saroj-s3-input-files')
#S3_RAW_PREFIX = "raw/datausa/population"