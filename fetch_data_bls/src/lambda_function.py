import os
import urllib.request
import boto3
from bs4 import BeautifulSoup  # Requires installation: pip install beautifulsoup4

s3 = boto3.client('s3')

def lambda_handler(event, context):
    base_url = "https://download.bls.gov/pub/time.series/pr/"
    bucket_name = 'saroj-s3-input-files' #os.environ.get('BUCKET_NAME', 'your-bucket-name')
    
    headers = {
        'User-Agent': 'sarojsahoo01@gmail.com'
    }
    
    try:
        # Step 1: Read the directory page index
        req = urllib.request.Request(base_url, headers=headers)
        with urllib.request.urlopen(req) as response:
            html = response.read()
            
        # Step 2: Parse out all file links
        soup = BeautifulSoup(html, 'html.parser')
        links = soup.find_all('a')
        
        for link in links:
            href = link.get('href', '')
            
            # Filter out parent directories or irrelevant links
            if href and not href.startswith('?') and href != '/pub/time.series/':
                # Reconstruct full URL if href is relative
                file_name = href.split('/')[-1]
                file_url = base_url + file_name if not href.startswith('http') else href
                
                print(f"Downloading file: {file_name}...")
                
                # Fetch the individual file
                file_req = urllib.request.Request(file_url, headers=headers)
                with urllib.request.urlopen(file_req) as file_response:
                    file_data = file_response.read()
                
                # Step 3: Stream file straight into S3
                s3_key = f"bls_data/pr/{file_name}"
                s3.put_object(Bucket=bucket_name, Key=s3_key, Body=file_data)
                print(f"Successfully saved {file_name} to S3.")
                
        return {'statusCode': 200, 'body': 'All files downloaded successfully!'}

    except Exception as e:
        print(f"Error encountered: {str(e)}")
        return {'statusCode': 500, 'body': str(e)}