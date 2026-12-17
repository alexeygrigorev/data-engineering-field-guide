# Theory

Several candidates were asked to explain a tool they'd used and why it fit the workload. Start with the tools on your résumé. If you used Delta Lake, be ready to explain what it did for your pipeline.

## SQL and Data Modeling

- How do `ROW_NUMBER`, `RANK`, and `DENSE_RANK` differ when rows tie? Which would you use for the latest transaction per customer? [LTM, December](../data/README.md#ltm-data-engineer)
- What happens to rows with null join keys in the join you're writing? [Hartford, October](../data/README.md#the-hartford-india-ai-data-engineer)
- Which type of slowly changing dimension did you use in your project, and how did you implement it? [Deloitte USI, August](../data/README.md#deloitte-usi-databricks)
- What Snowflake table type did you choose for your project, and why? [PwC, September](../data/README.md#pwc-data-engineer)

## Spark and Lakehouse

- What happens during a Spark `groupBy`? Where does the shuffle occur? [LTM, December](../data/README.md#ltm-data-engineer)
- When would you use `repartition` or `coalesce`? Explain how each changes the partitions in your job. [Telemerge, December](../data/README.md#telemerge-data-engineer) · [LTM, December](../data/README.md#ltm-data-engineer)
- Why did you choose Delta Lake? Where did the small files come from, and when would you compact them with `OPTIMIZE`? [Deloitte USI, August](../data/README.md#deloitte-usi-databricks)
- How does Delta table versioning work, and what does the transaction log record? [PwC, September](../data/README.md#pwc-data-engineer)
- How does Unity Catalog differ from the Hive metastore? [Tredence, August](../data/README.md#tredence-data-engineer)

The [project walkthrough](03-project-deep-dive.md) has examples where the interviewer asked candidates how they used these tools.
