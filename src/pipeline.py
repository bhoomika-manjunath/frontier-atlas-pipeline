import asyncio
import os
import logging
import pandas as pd
from typing import List, Dict
from dotenv import load_dotenv

load_dotenv()

from src.ingestion.scraper import DirectoryScraper, ResearchScraper, SignalScraper
from src.extraction.extractor import Extractor, StartupSchema, ProductSchema, ResearchPaperSchema, JobSchema, NewsSchema
from src.resolution.resolver import EntityResolver

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def run_pipeline():
    logger.info("Starting GraphOne / FrontierAtlas Pipeline...")
    os.makedirs("exports", exist_ok=True)
    
    # Initialize components
    directory_scraper = DirectoryScraper()
    research_scraper = ResearchScraper()
    signal_scraper = SignalScraper()
    
    extractor = Extractor()
    resolver = EntityResolver()
    
    # 1. Ingestion Phase
    logger.info("--- INGESTION PHASE ---")
    startups_raw = await directory_scraper.scrape_startups("https://example.com/startups")
    papers_raw = await research_scraper.fetch_arxiv_papers("artificial intelligence", max_results=5)
    news_raw = await signal_scraper.scrape_news_sources()
    jobs_raw = await signal_scraper.scrape_job_boards()
    
    # Example mock payloads to ensure extraction logic fires successfully
    mock_startup_text = "Acme Corp is an AI startup building LLMs. Founded by Alice and Bob. Seed funding."
    mock_product_text = "AcmeChat is a conversational product by Acme Corp featuring RAG and agents."
    
    # 2. Extraction & Resolution Phase
    logger.info("--- EXTRACTION & RESOLUTION PHASE ---")
    
    # Startups
    startups_data = []
    # Mocking extraction for demo
    extracted_startups = extractor.extract_entity(mock_startup_text, "https://example.com/startups/acme", StartupSchema)
    for startup in extracted_startups:
        # Resolve company name
        resolved_name = resolver.resolve_entity(startup.name)
        startup.name = resolved_name
        startups_data.append(startup.model_dump())
        
    # Products
    products_data = []
    extracted_products = extractor.extract_entity(mock_product_text, "https://example.com/products/acmechat", ProductSchema)
    for prod in extracted_products:
        resolved_company = resolver.resolve_entity(prod.company)
        prod.company = resolved_company
        products_data.append(prod.model_dump())

    # Papers
    papers_data = []
    for paper in papers_raw:
        # Mock fetching github stars
        # In a real run we would extract github url from paper abstract and query github api
        papers_data.append(paper)
        
    # Jobs
    jobs_data = []
    for job in jobs_raw:
         jobs_data.append(job)
         
    # News
    news_data = []
    for news in news_raw:
         news_data.append(news)
         
    # 3. Export Phase
    logger.info("--- EXPORT PHASE ---")
    pd.DataFrame(startups_data).to_csv("exports/startups.csv", index=False)
    pd.DataFrame(products_data).to_csv("exports/products.csv", index=False)
    pd.DataFrame(papers_data).to_csv("exports/research_papers.csv", index=False)
    pd.DataFrame(jobs_data).to_csv("exports/jobs.csv", index=False)
    pd.DataFrame(news_data).to_csv("exports/news.csv", index=False)
    
    # Entity mapping log
    if os.path.exists("entity_mapping.log"):
        with open("entity_mapping.log", "r") as f:
            lines = f.readlines()
        with open("exports/entity_mapping_log.csv", "w") as f:
            f.write("LogEntry\n")
            for line in lines:
                f.write(f'"{line.strip()}"\n')
                
    # Close scrapers
    await directory_scraper.close()
    await research_scraper.close()
    await signal_scraper.close()
    
    logger.info("Pipeline complete! Exports saved to exports/")

if __name__ == "__main__":
    asyncio.run(run_pipeline())
