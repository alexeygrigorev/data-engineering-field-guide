# Data System Design

Begin by asking what the output is used for and how fresh it has to be. Then trace what the design does with a normal input and with the failure mentioned in the prompt.

## Pipeline for 50 Sources

Design a metadata-driven pipeline for 50 source files or tables. The same Amgen report includes a follow-up on duplicate source files. Explain how your design identifies a file it has already processed. [Amgen, September](../data/README.md#amgen-data-engineer)

## Late Files and Schema Changes

How would a batch pipeline handle files that miss their expected arrival time? How would you handle an upstream schema change? The Hartford candidate reported both scenarios in the first technical round. [Hartford, October](../data/README.md#the-hartford-india-ai-data-engineer)

## Cloud Warehouse and Hybrid Sources

- Design a scalable pipeline that ingests data from several source systems into a cloud data warehouse. Explain what each component does. [Deloitte, August](../data/README.md#deloitte-data-engineer-spark-and-design)
- Discuss a pipeline spanning AWS, Azure, and on-premises systems. The interview also touched on data quality and sensitive information. The public account gives the scope without an exact prompt. [Disney Experiences, September](../data/README.md#disney-experiences-senior-data-engineer)

## LLMs and Data Quality

A Disney Experiences candidate was asked how they would prompt an LLM to migrate a Java codebase to Python. Another question in the same round was about using an LLM to clean tens of thousands of rows while protecting sensitive data and keeping the results accurate. [Disney Experiences, September](../data/README.md#disney-experiences-senior-data-engineer)

## Slow Spark Job

A Spark job is taking longer than expected. Where would you look for the bottleneck, and what would you change based on what you find? [Deloitte, August](../data/README.md#deloitte-data-engineer-spark-and-design) · [Telemerge, December](../data/README.md#telemerge-data-engineer)

## Modeling and Follow-Ups

A Meta candidate worked through a product scenario, chose metrics, designed a model, and then used it in SQL and Python. A Lyft candidate described explaining their modeling decisions before doing a SQL calculation, and answering questions about scalability and reliability in a separate design round. Neither report supplies the exact product scenario. [Meta, October](../data/README.md#meta-data-engineer) · [Lyft, November](../data/README.md#lyft-l4-data-engineer)
