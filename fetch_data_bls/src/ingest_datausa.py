import os
import json
from datetime import datetime
import urllib.request
import boto3
from botocore.exceptions import ClientError

def lambda_handler(event, context):
    """
    Ingests population data from DataUSA API and stores it in an S3 bucket.
    Can be run locally or deployed inside an AWS Lambda function.
    """
    # 1. Configuration
    # Replace 'your-s3-bucket-name' with your actual bucket or set the BUCKET_NAME env variable
    s3_bucket = os.environ.get('BUCKET_NAME', 'saroj-s3-input-files')
    #s3_bucket = 'saroj-s3-input-files'
    api_url = (
        "https://honolulu-api.datausa.io/tesseract/data.jsonrecords?"
        "cube=acs_yg_total_population_1&"
        "drilldowns=Year%2CNation&"
        "locale=en&"
        "measures=Population"
    )
    
    # Generate a dynamic file path based on the execution date (Hive partitioning format)
    current_date = datetime.utcnow()
    year_dir = current_date.strftime("%Y")
    month_dir = current_date.strftime("%m")
    day_dir = current_date.strftime("%d")
    timestamp = current_date.strftime("%Y%m%d_%H%M%S")
    
    s3_key = f"raw/datausa/population/year={year_dir}/month={month_dir}/day={day_dir}/population_{timestamp}.json"
    
    print(f"Starting data ingestion from: {api_url}")
    
    # 2. Fetch the Data from the API
    try:
        # DataUSA doesn't strictly block generic headers like BLS, but standardizing it is good practice
        headers = {'User-Agent': 'DataPipeline/1.0 (Data Engineering Ingestion)'}
        req = urllib.request.Request(api_url, headers=headers)
        
        with urllib.request.urlopen(req, timeout=30) as response:
            if response.status != 200:
                raise Exception(f"API returned non-200 status code: {response.status}")
                
            # Parse response bytes to a python dict to validate it's proper JSON
            raw_data = json.loads(response.read().decode('utf-8'))
            
    except Exception as e:
        error_msg = f"Failed to pull data from API. Error: {str(e)}"
        print(error_msg)
        return {'statusCode': 500, 'body': json.dumps(error_msg)}

    # 3. Stream and Store the JSON Object into Amazon S3
    print(f"Successfully fetched data. Preparing upload to s3://{s3_bucket}/{s3_key}")
    
    s3_client = boto3.client('s3')
    try:
        # Convert the Python dictionary back into a cleanly formatted JSON string
        json_string = json.dumps(raw_data, indent=2)
        
        # Upload directly using put_object
        s3_client.put_object(
            Bucket=s3_bucket,
            Key=s3_key,
            Body=json_string,
            ContentType='application/json'
        )
        
        success_msg = f"Success! Data written securely to S3 at path: {s3_key}"
        print(success_msg)
        return {'statusCode': 200, 'body': json.dumps(success_msg)}
        
    except ClientError as e:
        error_msg = f"AWS S3 Client Error: {e.response['Error']['Message']}"
        print(error_msg)
        return {'statusCode': 500, 'body': json.dumps(error_msg)}
    except Exception as e:
        error_msg = f"An unexpected error occurred during S3 upload: {str(e)}"
        print(error_msg)
        return {'statusCode': 500, 'body': json.dumps(error_msg)}