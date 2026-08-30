"""Adapters for IO, log ingestion, and external interfaces."""

from esologs.adapters.local_json import load_events_from_json

__all__ = ["load_events_from_json"]
