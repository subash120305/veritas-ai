#!/usr/bin/env python3
"""
Meta-Cognitive Neuro-Symbolic Agent - Main Entry Point

This script provides a command-line interface to interact with the agent.

Usage:
    python main.py                    # Interactive mode
    python main.py --query "..."      # Single query mode
    python main.py --demo             # Run demo queries
"""

import argparse
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.agent import MetaCognitiveAgent, create_agent
from src.utils.visualization import (
    print_welcome_banner, 
    format_result, 
    visualize_reasoning_trace,
    print_error,
    print_success,
    print_warning,
    print_stage,
)
from rich.console import Console

console = Console()


def run_interactive_mode(agent: MetaCognitiveAgent):
    """Run the agent in interactive mode."""
    print_welcome_banner()
    
    print("\nType your questions (or 'quit' to exit, 'help' for commands):\n")
    
    while True:
        try:
            query = input("\n🔮 Query: ").strip()
            
            if not query:
                continue
            
            if query.lower() in ['quit', 'exit', 'q']:
                print("\nGoodbye! 👋")
                break
            
            if query.lower() == 'help':
                print_help()
                continue
            
            if query.lower() == 'stats':
                stats = agent.get_knowledge_base_stats()
                console.print(f"\n📊 [bold]Knowledge Base Stats:[/bold]")
                console.print(f"   Total facts: {stats['total_facts']}")
                console.print(f"   Predicates: {stats['predicates']}")
                console.print(f"   Rules: {stats['rules']}")
                continue
            
            if query.lower().startswith('trace'):
                # Show last reasoning trace
                if hasattr(agent, '_last_trace'):
                    print(visualize_reasoning_trace(agent._last_trace))
                else:
                    print_warning("No recent trace available. Run a query first.")
                continue
            
            # Process query
            print_stage("Processing", "Running through meta-cognitive pipeline...")
            
            response = agent.query(query, verbose=False)
            
            # Store trace for 'trace' command
            agent._last_trace = response.reasoning_trace
            
            # Display result
            format_result(response)
            
        except KeyboardInterrupt:
            print("\n\nInterrupted. Type 'quit' to exit.")
        except Exception as e:
            print_error(f"Error processing query: {e}")


def print_help():
    """Print help information."""
    help_text = """
╭─────────────────────────────────────────────────────────────────╮
│                           COMMANDS                              │
├─────────────────────────────────────────────────────────────────┤
│  help     - Show this help message                              │
│  stats    - Show knowledge base statistics                      │
│  trace    - Show reasoning trace from last query                │
│  quit     - Exit the program                                    │
├─────────────────────────────────────────────────────────────────┤
│                        EXAMPLE QUERIES                          │
├─────────────────────────────────────────────────────────────────┤
│  "Is Paris larger than London?"                                 │
│  "What is the capital of France?"                               │
│  "What is the population of Tokyo?"                             │
│  "Is Berlin in Europe?"                                         │
╰─────────────────────────────────────────────────────────────────╯
"""
    console.print(help_text, style="cyan")


def run_demo(agent: MetaCognitiveAgent):
    """Run demo queries to showcase the agent's capabilities."""
    print_welcome_banner()
    
    demo_queries = [
        ("Factual Query", "What is the capital of France?"),
        ("Comparison Query", "Is London larger than Paris?"),
        ("Potentially Incorrect Query", "Is Paris larger than London?"),
        ("Multi-fact Query", "What is the population of Tokyo?"),
    ]
    
    console.print("\n[bold cyan]Running Demo Queries[/bold cyan]\n")
    console.print("=" * 60)
    
    for title, query in demo_queries:
        console.print(f"\n[bold yellow]Demo: {title}[/bold yellow]")
        console.print(f"Query: [italic]{query}[/italic]\n")
        
        response = agent.query(query, verbose=False)
        format_result(response)
        
        console.print("\n" + "-" * 60)
    
    console.print("\n[bold green]Demo completed![/bold green]")


def run_single_query(agent: MetaCognitiveAgent, query: str, show_trace: bool = False):
    """Run a single query and display results."""
    print_welcome_banner()
    
    console.print(f"\n[bold]Query:[/bold] {query}\n")
    
    response = agent.query(query, verbose=True)
    
    format_result(response)
    
    if show_trace:
        print(visualize_reasoning_trace(response.reasoning_trace))


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Meta-Cognitive Neuro-Symbolic Agent",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                          # Interactive mode
  python main.py --demo                   # Run demo queries
  python main.py -q "Is Paris in France?" # Single query
  python main.py -q "..." --trace         # Show reasoning trace
        """
    )
    
    parser.add_argument(
        "-q", "--query",
        type=str,
        help="Single query to process"
    )
    
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run demo queries"
    )
    
    parser.add_argument(
        "--trace",
        action="store_true",
        help="Show reasoning trace (with --query)"
    )
    
    parser.add_argument(
        "--model",
        type=str,
        default=None,
        help="LLM model to use (default: llama3.2:3b)"
    )
    
    parser.add_argument(
        "--no-correction",
        action="store_true",
        help="Disable self-correction"
    )
    
    args = parser.parse_args()
    
    try:
        # Create agent
        agent = create_agent(model=args.model, verbose=True)
        
        if args.no_correction:
            agent.config.enable_self_correction = False
        
        if args.query:
            run_single_query(agent, args.query, show_trace=args.trace)
        elif args.demo:
            run_demo(agent)
        else:
            run_interactive_mode(agent)
            
    except Exception as e:
        print_error(f"Failed to initialize agent: {e}")
        console.print("\n[yellow]Troubleshooting tips:[/yellow]")
        console.print("  1. Make sure Ollama is installed and running")
        console.print("  2. Pull a model: ollama pull llama3.2:3b")
        console.print("  3. Check if Ollama is accessible: ollama list")
        sys.exit(1)


if __name__ == "__main__":
    main()
