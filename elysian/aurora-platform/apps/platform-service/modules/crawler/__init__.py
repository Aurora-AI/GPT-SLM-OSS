"""Crawler modules for Aurora Platform."""

from .contracts import Asset, ExtractedDocument, FileIngestResult
from .ingest.markit_pipeline import convert_file_to_markdown
from .orchestration.frontier import Frontier
from .orchestration.profiles import Profiles
from .orchestration.robots import RobotsCache
from .orchestration.runner import run as run_crawler
from .persist.sink import PersistOptions, persist_markdown
from .webdom.extractor import extract_url_to_markdown

__all__ = [
    "Asset",
    "ExtractedDocument",
    "FileIngestResult",
    "convert_file_to_markdown",
    "PersistOptions",
    "persist_markdown",
    "Frontier",
    "Profiles",
    "RobotsCache",
    "run_crawler",
    "extract_url_to_markdown",
]
