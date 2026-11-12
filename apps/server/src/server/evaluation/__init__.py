"""Offline Evaluation Contract v0.1; run `python -m server.evaluation --help`."""

from .engine import evaluate
from .models import Dataset, Report

__all__ = ["Dataset", "Report", "evaluate"]
