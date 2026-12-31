"""Unit tests for research tools with mocked retrievers."""

from unittest.mock import patch
from langchain_core.documents import Document
from utils.tools.arxiv_tool import search_arxiv
from utils.tools.pubmed_tool import search_pubmed
from utils.tools.wikipedia_tool import search_wikipedia


# Checks that the arXiv tool returns mocked research paper results
@patch("utils.tools.arxiv_tool._call_arxiv_retriever")
def test_search_arxiv(mock_call):
    mock_call.return_value = [
        Document(page_content="ArXiv paper content", metadata={"title": "Paper 1"})
    ]
    result = search_arxiv.invoke({"query": "hydrodynamics"})
    assert len(result) == 1
    assert "ArXiv paper content" in result[0].page_content


# Checks that the PubMed tool returns mocked medical research results
@patch("utils.tools.pubmed_tool._call_pubmed_retriever")
def test_search_pubmed(mock_call):
    mock_call.return_value = [
        Document(page_content="PubMed medical content", metadata={"title": "Study A"})
    ]
    result = search_pubmed.invoke({"query": "biomimicry"})
    assert len(result) == 1
    assert "PubMed medical content" in result[0].page_content


# Checks that the Wikipedia tool returns mocked summary results
@patch("utils.tools.wikipedia_tool._call_wikipedia_retriever")
def test_search_wikipedia(mock_call):
    mock_call.return_value = [
        Document(page_content="Wikipedia summary", metadata={"title": "Shark"})
    ]
    result = search_wikipedia.invoke({"query": "shark skin"})
    assert len(result) == 1
    assert "Wikipedia summary" in result[0].page_content
