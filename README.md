# GraphOne / FrontierAtlas Data Pipeline

This repository contains the production-grade data ingestion and LLM extraction pipeline for GraphOne / FrontierAtlas.

## Architecture Overview

The pipeline is designed to handle high-throughput, fault-tolerant data extraction and processing, focusing on the following key pillars:

1. **Massive Bulk Extraction**: High-concurrency asynchronous ingestion engines capable of scraping and processing millions of documents using batching and queuing systems.
2. **24-Hour Freshness Signals**: Continuous monitoring and delta-updates to ensure the graph database and knowledge stores represent data no older than 24 hours. Includes TTL tracking and delta-crawls.
3. **LLM Fallback Chains**: Robust structural extraction utilizing primary frontier models (e.g., GPT-4o, Claude 3.5 Sonnet) with automatic fallbacks to faster/cheaper models (e.g., Haiku, GPT-4o-mini) or retry mechanisms (via `tenacity`) when structural parsing fails or rate limits are hit.
4. **Entity Resolution**: An advanced reconciliation engine to deduplicate, merge, and link extracted entities using graph-based algorithms and similarity scoring to ensure a clean knowledge graph.

## Directory Structure

```text
frontier-atlas-pipeline/
├── README.md
├── requirements.txt
└── src/
    ├── __init__.py
    ├── ingestion/         # Modules for bulk data extraction, web crawling, API polling
    │   ├── __init__.py
    │   ├── crawler.py     # Asynchronous web scrapers
    │   └── freshness.py   # TTL and 24-hour update trackers
    ├── extraction/        # LLM parsing and structured data generation
    │   ├── __init__.py
    │   ├── llm_client.py  # Centralized LLM inference client
    │   └── prompts.py     # Extraction schemas and prompts
    ├── fallback/          # Routing and fallback logic for LLM chains
    │   ├── __init__.py
    │   └── router.py      # Tiered model routing and retry mechanisms
    ├── resolution/        # Entity resolution and deduplication
    │   ├── __init__.py
    │   ├── linker.py      # Cross-referencing and canonicalization
    │   └── graph.py       # Graph generation utilities
    └── utils/             # Cross-cutting concerns (logging, config)
        ├── __init__.py
        └── config.py      # Environment and pipeline configurations
```

## Setup Instructions

1. **Clone the repository**:
   (Ensure you have access to the internal repo if applicable).

2. **Create a virtual environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure Environment Variables**:
   Create a `.env` file in the root directory and add your API keys:
   ```env
   GEMINI_API_KEY=your_key_here
   GITHUB_TOKEN=optional_key_here
   ```

5. **Run the Pipeline**:
   ```bash
   python -m src.pipeline
   ```
   Check the `exports/` folder for the generated CSV files.

## Technical Documentation
For a deep dive into the scale strategy, 413/429 error handling, freshness tracking, and storage solutions, please see the [Architecture Document](architecture.md).
