import os
import hashlib
import urllib.request
import boto3
from botocore.exceptions import ClientError
from bs4 import BeautifulSoup  # Requires installation: pip install beautifulsoup4

s3 = boto3.client('s3')

def get_s3_file_metadata(bucket_name, s3_key):
    """
    Retrieve existing file metadata from S3 (ETag).
    Returns None if the file doesn't exist.
    """
    try:
        print(f"Checking S3 for existing file: s3://{bucket_name}/{s3_key}")
        response = s3.head_object(Bucket=bucket_name, Key=s3_key)
        return {
            'etag': response.get('ETag', '').strip('"'),
            'last_modified': response.get('LastModified'),
            'size': response.get('ContentLength')
        }
    except ClientError as e:
        if e.response['Error']['Code'] == '404':
            return None
        raise

def get_remote_file_metadata(file_url, headers):
    """
    Fetch remote file metadata (Last-Modified, Content-Length) without downloading the full body.
    """
    try:
        req = urllib.request.Request(file_url, headers=headers)
        with urllib.request.urlopen(req) as response:
            return {
                'last_modified': response.headers.get('Last-Modified'),
                'content_length': response.headers.get('Content-Length'),
                'etag': response.headers.get('ETag', '').strip('"')
            }
    except Exception as e:
        print(f"Error fetching metadata for {file_url}: {str(e)}")
        return None

def file_has_changed(remote_metadata, s3_metadata):
    """
    Compare remote and S3 metadata to determine if file has changed.
    Returns True if file should be downloaded.
    """
    # If file doesn't exist in S3, it has "changed" (new file)
    if s3_metadata is None:
        return True
    
    # Compare by Last-Modified header if available - This does not work
    # if remote_metadata and remote_metadata.get('last_modified'):
    #     return True  # Conservative approach: if we have Last-Modified, assume change possible
    
    # Compare by Content-Length 
    if remote_metadata and remote_metadata.get('content_length'):
        remote_size = int(remote_metadata['content_length'])
        s3_size = s3_metadata.get('size', 0)
        if remote_size != s3_size:
            return True
    
    return False

def lambda_handler(event, context):
    base_url = "https://download.bls.gov/pub/time.series/pr/"
    bucket_name = os.environ.get('BUCKET_NAME', 'saroj-s3-input-files')
    
    headers = {
        'User-Agent': 'sarojsahoo01@gmail.com'
    }
    
    downloaded_count = 0
    skipped_count = 0
    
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
                s3_key = f"bls_data/pr/{file_name}"
                
                # Check if file already exists in S3 and compare metadata
                s3_metadata = get_s3_file_metadata(bucket_name, s3_key)
                remote_metadata = get_remote_file_metadata(file_url, headers)
                print(f"Checking file: {file_name} | S3 Metadata: {s3_metadata} | Remote Metadata: {remote_metadata}")
                
                if not file_has_changed(remote_metadata, s3_metadata):
                    print(f"Skipping {file_name} - no changes detected.")
                    skipped_count += 1
                    continue
                
                print(f"Downloading file: {file_name}...")
                
                # Fetch the individual file
                file_req = urllib.request.Request(file_url, headers=headers)
                with urllib.request.urlopen(file_req) as file_response:
                    file_data = file_response.read()
                
                # Step 3: Stream file straight into S3
                s3.put_object(Bucket=bucket_name, Key=s3_key, Body=file_data)
                print(f"Successfully saved {file_name} to S3.")
                downloaded_count += 1
        
        message = f"Download complete! Downloaded: {downloaded_count}, Skipped (no changes): {skipped_count}"
        print(message)
        return {'statusCode': 200, 'body': message}

    except Exception as e:
        error_msg = f"Error encountered: {str(e)}"
        print(error_msg)
        return {'statusCode': 500, 'body': error_msg}