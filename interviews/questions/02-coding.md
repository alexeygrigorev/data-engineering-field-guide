# Coding

These SQL, Python, and PySpark exercises are paraphrased from candidate reports. Where the candidate only gives the operation, use a small input you can check by hand.

## SQL

### Latest Record Per Claim

Return the most recently updated row for each claim. [Amgen, September](../data/README.md#amgen-data-engineer)

### SQL Joins and Missing Keys

- Given two tables, find keys present in one and missing from the other using SQL or PySpark. [Telemerge, December](../data/README.md#telemerge-data-engineer)
- Work out the output for inner, left, right, and full joins on the two supplied tables. [LTM, December](../data/README.md#ltm-data-engineer)
- Write a self-join. The reports give the operation without the table schema. [Tredence, August](../data/README.md#tredence-data-engineer) · [Hartford, October](../data/README.md#the-hartford-india-ai-data-engineer)

### Conditional Values and Running Counts

- Return a value from one column when a condition holds and a value from a different column otherwise. [Deloitte, October](../data/README.md#deloitte-data-engineer-october)
- Calculate a cumulative count by month. [LTM, December](../data/README.md#ltm-data-engineer)

## Python

### Batch Items in Python

Split input into batches and return the batches as a nested list. The report gives the operation and output shape. [Anonymous data engineer candidate, December](../data/README.md#sql-and-python-batching)

### Transform Lists and JSON

- Remove duplicate dictionaries from a list. [Deloitte, October](../data/README.md#deloitte-data-engineer-october)
- Flatten nested JSON. The source gives the task without the output shape. [LTIMindtree specialist round, August](../data/README.md#ltimindtree-specialist-data-engineer)
- Solve a coin change problem. The report gives the problem family without the exact variant. [Tredence, August](../data/README.md#tredence-data-engineer)

## PySpark

- Use a DataFrame to return the highest and lowest distinct salaries. [Deloitte USI, August](../data/README.md#deloitte-usi-databricks)
- Write a DataFrame join and calculate an average. [LTM, December](../data/README.md#ltm-data-engineer)
