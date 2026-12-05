# Data Engineering Field Guide

What employers ask data engineers to build, which tools they name in job descriptions, and how those descriptions have changed.

The numbers come from Built In job postings that I collected and counted. On December 5, 2026, searches in four cities returned 2,406 distinct posting IDs before title screening. The historical study recovered 998 archived postings, and 831 of them were published between November 2025 and November 2026. Each page says which count its percentages use. Opinions from outside sources, such as surveys and engineering blog posts, stay apart from those counts.


## The Data Engineer Role

Five pages cover the role, from what the work looks like to how postings changed during 2026.

- [The role](role/01-the-role.md) - what data engineers are asked to build and run, with examples from real postings
- [Skills](role/02-skills.md) - tools, practices and experience named in 324 postings within their listed dates on December 5, 2026
- [Industry overview](role/03-landscape.md) - a survey, a hiring report and engineering case studies, each with its date and limits
- [Job market trends](role/04-trends.md) - what changed in postings between early and late 2026
- [Employer requirements now](analysis/current/what-employers-require.md) - the short reading of the December 5 snapshot


## Job Market Data

The data pages list every source, collection date, denominator and table.

- [Job market data](job-market/README.md) - sources, dates, denominators, limits and links to every table
- [Current tables](analysis/current/output/2026-12-05/SUMMARY.md) - generated counts for tools, practices, seniority, years and geography
- [Historical study](trends/README.md) - cohorts, coverage and provenance for the archived postings


## Archive

The archive keeps the study this guide grew from.

- [Original ChatGPT study](archive/README.md) - the complete Russian-language study, unchanged, with its source commit and checksum


## Technical Notes

Commands and implementation details live in one folder.

- [_internal/](_internal/README.md) - how to collect, rebuild and check everything above
