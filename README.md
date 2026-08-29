<div align="center">
  <h1>🌐 GraphOne / FrontierAtlas Data Pipeline</h1>
  <p><em>A production-grade data ingestion and LLM extraction pipeline designed for massive scale and zero hallucinations.</em></p>
  
  [![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
  [![Google GenAI SDK](https://img.shields.io/badge/Google%20GenAI-Gemini%203.6%20Flash-orange)](https://ai.google.dev/)
  [![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](https://opensource.org/licenses/MIT)
</div>

---

## 📖 Overview

The **FrontierAtlas Pipeline** is a highly concurrent, asynchronous data engineering framework designed to ingest massive streams of unstructured web signals (startups, products, research papers, jobs, and news), structure them using state-of-the-art **Gemini Large Language Models**, and perfectly resolve entities for integration into a knowledge graph. 

It specifically solves three of the hardest problems in modern LLM data engineering: **Rate Limits (429s)**, **Context Window Overflows (413s)**, and **LLM Hallucinations**.

## 🚀 Key Features

*   ⚡ **Massive Bulk Extraction (Async I/O)**: Built on `asyncio` and `httpx`, the ingestion layer utilizes connection pooling and semaphores to gracefully scrape hundreds of feeds and APIs concurrently without triggering IP bans.
*   ⏱️ **24-Hour Freshness Engine**: Implements strict date normalization via `dateparser`. Outdated data is instantly dropped, ensuring the downstream knowledge graph strictly represents live, 24-hour fresh signals.
*   🛡️ **Resilient LLM Fallback Routing**: Wraps the official `google-genai` SDK with an advanced **Circuit Breaker** pattern. If the primary LLM tier hits rate limits, it automatically triggers exponential backoffs, jitter, and fails over to secondary tiers.
*   🔪 **Intelligent Semantic Chunking**: Protects against HTTP 413 (Payload Too Large) by dynamically chunking massive HTML documents while maintaining semantic overlap boundaries.
*   🔗 **Zero-Hallucination Extraction**: Forces the LLM into strict JSON-mode using canonical Pydantic schemas. Programmatically injects and verifies exact source URLs to guarantee unbreakable data provenance.
*   🔍 **Entity Resolution & Deduplication**: Cleans strings and leverages fuzzy matching (`RapidFuzz`) against canonical seed databases to merge duplicate companies and gracefully log transformations to an unbroken audit trail.

---

## 📂 Repository Architecture

```text
frontier-atlas-pipeline/
├── README.md                 # Project Overview
├── architecture.md           # Deep-Dive System Architecture & Scale Strategy
├── requirements.txt          # Python Dependencies
├── .env.example              # Environment Variable Template
├── exports/                  # Generated CSV Datasets
│   ├── startups.csv
│   ├── products.csv
│   ├── research_papers.csv
│   ├── jobs.csv
│   ├── news.csv
│   └── entity_mapping_log.csv
└── src/                      # Source Code
    ├── pipeline.py           # Master Orchestrator
    ├── ingestion/            # Async Web Scrapers & Freshness Filters
    ├── extraction/           # Pydantic Schemas & Data Validators
    ├── fallback/             # LLM Routing, Retries, & Circuit Breakers
    └── resolution/           # Fuzzy Matching & Canonicalization
```

---

## 🛠️ Quick Start Guide

### 1. Prerequisites
Ensure you have **Python 3.11+** installed.

### 2. Installation
Clone the repository and install the required dependencies:
```bash
git clone https://github.com/bhoomika-manjunath/frontier-atlas-pipeline.git
cd frontier-atlas-pipeline
pip install -r requirements.txt
```

### 3. Environment Variables
Create a `.env` file in the root directory and add your Google Gemini API key:
```env
GEMINI_API_KEY="your_google_gemini_api_key_here"
```
*(You can get a free API key from [Google AI Studio](https://aistudio.google.com/))*

### 4. Run the Pipeline
Execute the master orchestrator to kick off the scraping, extraction, and resolution process:
```bash
python -m src.pipeline
```
Once complete, check the `exports/` directory for your perfectly structured, zero-hallucination datasets!

---

## 📚 Technical Documentation

For a deep dive into the engineering decisions, including the **Graph Database Storage Strategy**, **429 Rate-Limit Protections**, and **Semantic Chunking Algorithms**, please review our [Architecture Document](architecture.md).
