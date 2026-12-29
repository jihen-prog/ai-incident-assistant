"""Ensure tests never inherit paid configuration or real secrets."""

import os

os.environ["ANALYSIS_MODE"] = "demo"
os.environ["RETRIEVAL_MODE"] = "lexical"
os.environ["OPENAI_API_KEY"] = ""
os.environ["API_KEY"] = ""
os.environ["REQUESTS_PER_MINUTE"] = "120"
