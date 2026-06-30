
import json
import s3fs
import pandas as pd

# Define your bucket and file paths
BUCKET_NAME = "saroj-s3-input-files"  # Replace with your actual bucket name
BLS_FILE_KEY = "bls_data/pr/pr.data.0.Current"
DATAUSA_FILE_KEY = "raw/datausa/population/year=2026/month=06/day=29/population_20260629_040049.json"

# Initialize the S3 File System wrapper (uses your local AWS credentials)
fs = s3fs.S3FileSystem()

# -------------------------------------------------------------------------
# 1. READ THE BLS CSV FILE
# -------------------------------------------------------------------------
print("Reading BLS file from S3...")
s3_bls_path = f"s3://{BUCKET_NAME}/{BLS_FILE_KEY}"

# The file is tab-separated (\t)
df_bls = pd.read_csv(s3_bls_path, sep="\t")
# Clean up whitespaces from columns and string fields immediately
df_bls.columns = df_bls.columns.str.strip()
df_bls['series_id'] = df_bls['series_id'].str.strip()
df_bls['period'] = df_bls['period'].str.strip()
df_bls['year'] = df_bls['year'].astype(int)
df_bls['value'] = pd.to_numeric(df_bls['value'], errors='coerce') 
# 2. Filter specifically for quarterly records (Q01 through Q04)
df_quarters = df_bls[df_bls['period'].str.startswith('Q') & df_bls['period'].isin(['Q01', 'Q02', 'Q03', 'Q04'])]
# 3. Sum up the values for each combination of series_id and year
df_yearly_sum = df_quarters.groupby(['series_id', 'year'], as_index=False)['value'].sum()

# 4. Sort by the summed value descending so that the largest sum is on top
df_sorted = df_yearly_sum.sort_values(by='value', ascending=False)

# 5. Drop duplicates keeping the first occurrence per series_id (which is now guaranteed to be the max)
df_best_years = df_sorted.drop_duplicates(subset=['series_id'], keep='first')

# 6. Clean up the output formatting and view the result
df_report = df_best_years.sort_values(by='series_id').reset_index(drop=True)

print("--- Best Year Per Series ID Report ---")
print(df_report.head(10))

#print(df_bls.head(10))

# # -------------------------------------------------------------------------
# # 2. READ THE DATAUSA JSON FILE (Safely avoiding ordering/dict errors)
# # -------------------------------------------------------------------------
print("Reading DataUSA file from S3...")
s3_json_path = f"s3://{BUCKET_NAME}/{DATAUSA_FILE_KEY}"

# Open the file object from S3 and load it using Python's standard json library first
with fs.open(s3_json_path, "r") as f:
    raw_json_data = json.load(f)

# Extract only the list under the "data" key into the DataFrame
df_pop = pd.DataFrame(raw_json_data["data"])

# # -------------------------------------------------------------------------
# # 3. VERIFY DATA
# # -------------------------------------------------------------------------
# print("\n--- BLS DataFrame Preview ---")
# print(df_bls.head(3))

# print("\n--- Population DataFrame Preview ---")
# print(df_pop.head(3))

df_pop['Year'] = df_pop['Year'].astype(int)
df_pop['Population'] = pd.to_numeric(df_pop['Population'])

# 2. Filter for years 2013 through 2018 inclusive
# You can use a boolean mask or the .between() method
df_filtered_pop = df_pop[df_pop['Year'].between(2013, 2018)]

# 3. Calculate Mean and Standard Deviation
pop_mean = df_filtered_pop['Population'].mean()
pop_std = df_filtered_pop['Population'].std()

# 4. Display the results clearly
print("--- US Population Analytics (2013 - 2018) ---")
print(f"Filtered Years: {sorted(df_filtered_pop['Year'].unique())}")
print(f"Mean Population: {pop_mean:,.2f}")
print(f"Standard Deviation: {pop_std:,.2f}")

# 1. Standardize types and clean filters
df_bls['year'] = df_bls['year'].astype(int)
df_pop['Year'] = df_pop['Year'].astype(int)

# 2. Filter the BLS dataframe for the targeted series and period
df_target_bls = df_bls[
    (df_bls['series_id'] == 'PRS30006032') & 
    (df_bls['period'] == 'Q01')
]

# 3. Perform a left join to align population data to the target series data
df_joined_report = pd.merge(
    df_target_bls,
    df_pop[['Year', 'Population']],  # Bring only relevant columns from DataUSA
    left_on='year',
    right_on='Year',
    how='left'
)

# 4. Clean up the final output structure
# Drop the duplicate 'Year' column and order the columns to match the quest specification
final_columns = ['series_id', 'year', 'period', 'value', 'Population']
df_final_report = df_joined_report[final_columns].sort_values(by='year').reset_index(drop=True)

# 5. Display the report
print("--- Joined Analysis Report ---")
print(df_final_report)