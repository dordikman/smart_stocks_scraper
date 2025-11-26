import sys
import argparse
from pprint import pprint
import traceback

from fin_rag_agent.rag.rag_service import RAGService
from fin_rag_agent.utils import get_logger

logger = get_logger("rag_tools")

def index_cmd(args):
    """Handler for indexing command."""
    logger.info("Starting RAG Indexing...")
    service = RAGService()
    count = service.index_all_articles()
    # Avoid non-ASCII characters to prevent encoding issues on some terminals
    print(f"\nIndexing complete. Processed {count} articles.\n")

def query_cmd(args):
    """Handler for query command."""
    if not args.question:
        print("Error: Please provide a question using 'query \"Your question here\"'")
        return

    logger.info(f"Querying RAG with: {args.question}")
    service = RAGService()
    
    # Parse optional filters if we wanted to support them in CLI
    # e.g. tickers = args.tickers.split(",") if args.tickers else None
    
    result = service.query(args.question)
    
    # Avoid non-ASCII characters (emojis) for better Windows terminal compatibility
    print(f"\nRAG Results for: '{result.question}'")
    print(f"{'-' * 60}")
    
    if not result.articles:
        print("No relevant articles found.")
    
    for i, art in enumerate(result.articles, 1):
        print(f"{i}. [{art.get('published_at', 'No Date')}] {art.get('title', 'Untitled')}")
        print(f"   Source: {art.get('source')} | Ticker: {art.get('ticker')}")
        print(f"   URL: {art.get('url')}")
        print(f"   Summary: {art.get('summary')[:150]}...")
        print("")
    print(f"{'-' * 60}")

def main():
    parser = argparse.ArgumentParser(description="RAG Management Tools")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Index command
    parser_index = subparsers.add_parser("index", help="Index all articles from DB into Vector Store")
    parser_index.set_defaults(func=index_cmd)
    
    # Query command
    parser_query = subparsers.add_parser("query", help="Run a semantic query")
    parser_query.add_argument("question", type=str, help="The question to ask")
    parser_query.set_defaults(func=query_cmd)
    
    args = parser.parse_args()
    
    if hasattr(args, "func"):
        try:
            args.func(args)
        except Exception as e:
            # Use traceback to print full error details for debugging
            logger.critical("Command failed while executing RAG tool command.")
            logger.error(f"Error details: {e}")
            traceback.print_exc()
            # Avoid immediate exit if we want to see logs, but generally good to exit 1 on failure
            sys.exit(1)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
