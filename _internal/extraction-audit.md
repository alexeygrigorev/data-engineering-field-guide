# Checking the Structured Postings

The spot checks use the same job IDs as the December 5, 2026 extraction. They assess the categories and the handling of skill requirements separately.

## Role Labels

[Astra’s diagnostic labels](taxonomy-diagnostic.csv) cover 16 deliberately chosen cases. The examples include roles whose duties pull in different directions or whose titles suggest the wrong type of work. Thirteen have a definite expected label. Two boundary cases and one ambiguous case are recorded for inspection.

The [held-out labels](taxonomy-holdout.csv) were recorded before checking the production replies. I sampled six postings from each of four groups formed by crossing the original title-screen class (core or adjacent) with the listed end date (on or after December 5, or earlier). I used a fixed seed of `20261205`, selected one row per duplicate cluster, and skipped the examples used to design the taxonomy. Seventeen have definite expected labels, six were marked as boundary cases, and one was ambiguous. These judgments reflect a small, stratified sample and are sensitive to how a person reads the duties.

The published audit counts top-level agreement and joint agreement on the role and engineering family. It lists disagreements by job ID so readers can compare each judgment with the posting. Boundary and ambiguous cases are outside the agreement denominator.

The schema version 2 extraction agreed on the top-level role for 15 of 17 scored holdout postings and on both role and family for 12 (version 1: 16 and 14). In the diagnostic set it agreed on the role for all 13 scored postings and on both labels for 12 (version 1: 13). Two holdout disagreements are on the role: a posting labeled unclear and one labeled other were read as data engineering. Three are delivery roles read as shared platform or unspecified. The diagnostic miss is the Daintta junior role, read as integration and migration instead of data delivery. [Audit results](../analysis/current/output/2026-12-05/llm_audit.json)

## Skill Context

Records of schema version 2 store no evidence quotes. Every skill name and responsibility is checked against the posting during extraction, and [audit-v2.md](audit-v2.md) reports the automatic check of a random sample of 100 records after each run. Deciding whether a clause makes a skill mandatory remains a judgment of the model.

The [Huzzle posting](https://builtin.com/job/data-engineer/12126482) makes SQL an independent requirement and offers Python, Java or Scala for a programming-language requirement. It also offers separate choices of cloud providers, warehouses and orchestrators. SQL is in `skills_required`; the offered languages, clouds, warehouses and orchestrators are in `skills` only, because no single one of them is required.

In the skill tables, each posting contributes at most once to a skill's count. `any` counts the postings that name the skill anywhere, `required` those that require it on its own. The dated cohort consists of postings with a Built In end date on or after December 5.

## Duty Tags

I checked eight examples each of the AI/ML data and AI-assisted coding tags in the dated cohort. Three AI/ML data examples had evidence about applying AI to a workflow, a list of AWS services or ordinary data quality. The AI-assisted coding sample also included broader AI workflow evidence. The tag table keeps these as model labels for finding examples. The skills page uses the requirement-extraction counts. [Duty tags](../analysis/current/output/2026-12-05/llm_tags.csv)
