"""Deterministic analysis of what employers currently require of data engineers.

The pipeline reads Built In postings collected under job-market/data/, labels
each posting with rule-based classifiers, and writes count tables in which every
rate carries its denominator. Nothing here calls a model or the network, so the
same input files always produce the same tables.
"""
