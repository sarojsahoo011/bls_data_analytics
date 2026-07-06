# Rearc Data Engineering Quest Submission

This repository contains the end-to-end data pipeline automating ingestion from the Bureau of Labor Statistics (BLS) and DataUSA APIs into AWS S3, alongside event-driven analytical reporting.

## 🚀 Live AWS Architecture Links (Step 1)
* **S3 Raw Ingestion Bucket:** `s3://saroj-s3-input-files/`
* **BLS Data Path:** `s3://saroj-s3-input-files/bls_data/pr/pr.data.0.Current`
* **DataUSA Data Path:** `s3://saroj-s3-input-files/raw/datausa/population_data.json`

---

## 🛠️ Project Architecture & Components

### 1. Ingestion & Storage (Steps 1 & 2)
* **Source Code:** Found inside `fetch_data_bls/src/lambda_function.py`.
* **Details:** Connects directly to the BLS HTTP endpoints and the DataUSA API, downloads the payloads, handles formatting streams safely, and writes them directly to the target prefixes in the existing S3 bucket.

### 2. Analytics Notebook (Step 3)
* **File:** `fetch_data_bls/src/analysis.ipynb`
* **Details:** Contains the exploratory data analysis, data type cleaning conversions (`pd.to_numeric`), population mean/std calculations, and multi-dataset time-series joins. (All execution results are saved and viewable in-line).

### 3. Infrastructure as Code (Step 4)
* **Directory:** `fetch_data_bls/terraform/`
* **Details:** Deploys the architecture using Terraform. It configures:
  * An automated **EventBridge Daily Cron Schedule** to kick off the data ingestor.
  * An **SQS Queue** with access control policies allowing S3 message routing.
  * **S3 Event Notifications** attached directly to your existing bucket to publish notifications immediately when the target JSON lands.
  * The Python Lambda execution roles, resource policies, and deployment layer attachments.

---

## 💻 How to Run Locally

### Prerequisites
* Python 3.11+
* Terraform CLI
* Configured AWS CLI profiles (`us-west-2` or matching bucket region)

### Running Python Scripts
```bash
pip install -r requirements.txt
python fetch_data_bls/src/lambda_function.py