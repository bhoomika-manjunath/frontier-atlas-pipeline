# GraphOne / FrontierAtlas Architecture

## 1. Scale Strategy
The pipeline is designed for massive horizontal scalability:
*   **Asynchronous I/O**: The entire ingestion layer runs on `asyncio` and `httpx`, allowing thousands of concurrent network requests on a single thread.
*   **Connection Pooling**: `httpx.AsyncClient` manages connection pools efficiently, while `asyncio.Semaphore` enforces hard concurrency limits (e.g., max 10 concurrent requests to a specific domain) to prevent getting IP banned.
*   **Decoupled Architecture**: Scrapers, Extractors, and Resolvers are fully decoupled. In a production environment, `src/pipeline.py` can be replaced by a message broker (like RabbitMQ or Kafka) or an orchestrator (like Apache Airflow/Prefect) to distribute tasks across a Kubernetes cluster.

## 2. Handling 413 (Payload Too Large) and 429 (Too Many Requests)
*   **413 Prevention (Semantic Chunking)**: Modern LLMs have large context windows, but processing a 300-page PDF or a massively bloated HTML dump will still trigger 413s or degrade output quality. The `Extractor` implements a robust character-overlap chunking strategy (`max_chunk_chars=100000`, `overlap=1000`) that splits massive payloads while retaining semantic boundaries, feeding them sequentially to the LLM.
*   **429 Resilience (Circuit Breaker & Backoff)**: LLM APIs are notoriously rate-limited. The `LLMRouter` leverages the `tenacity` library to wrap all `google-genai` calls with exponential backoff and randomized jitter. Furthermore, it implements a stateful **Circuit Breaker**: if the primary tier (`gemini-2.5-flash`) fails consecutively `N` times, it trips the breaker and routes subsequent traffic to a fallback tier (`gemini-2.5-flash-8b`), preventing cascading failures.

## 3. 24-Hour Freshness Tracking
A core requirement of FrontierAtlas is maintaining live signals. 
*   **Strict Date Normalization**: `SignalScraper` leverages `dateparser` to interpret heterogeneous date strings ("2 hours ago", "Oct 12th, 2023", timestamps) into UTC-aware `datetime` objects. 
*   **Delta Filtering**: Any scraped item where the absolute difference between `datetime.now(timezone.utc)` and the published date exceeds 24 hours is instantly dropped, ensuring the knowledge graph only ingests fresh data.

## 4. Storage Strategy & Zero Hallucination
*   **Zero-Hallucination Prompts**: Data integrity is paramount. LLM prompts strictly enforce the use of `response_schema` bound to Canonical Pydantic models. We programmatically inject the `source_url` into the prompt and validate its presence in the output. If the LLM hallucinates or drops the URL, the wrapper re-injects it, guaranteeing perfect provenance.
*   **Canonical Resolution**: The `EntityResolver` cleans strings and performs fuzzy matching against a seed database (e.g., RapidFuzz). The transition logs are written to an `entity_mapping_log` to maintain an unbroken audit trail.
*   **Future Graph Storage**: While currently exporting to CSV for Google Sheets, the schemas are perfectly optimized for bulk insertion into a Graph Database (like Neo4j) where `Startups`, `Products`, and `Papers` represent Nodes, and the extracted relationships (e.g., "Founded By", "Authored By") form Edges. Vector embeddings can be generated from the `abstract` and `summary` fields for semantic search in a Vector DB.
