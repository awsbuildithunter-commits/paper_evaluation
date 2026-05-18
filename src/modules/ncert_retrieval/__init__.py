"""NCERT Page Index Retrieval Worker."""

from src.modules.ncert_retrieval.retriever import (
    NcertRetriever,
    DummyNcertRetriever,
    create_retriever,
)

__all__ = ["NcertRetriever", "DummyNcertRetriever", "create_retriever"]