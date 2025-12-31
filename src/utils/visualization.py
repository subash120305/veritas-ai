"""
Visualization Module

Provides visualization for:
1. Reasoning traces
2. Agent responses with metadata
3. Error reports
4. Correction history
"""

from typing import Dict, List, Any, Optional
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.tree import Tree
from rich.text import Text
from rich import box


console = Console()


def visualize_reasoning_trace(trace: Dict, show_details: bool = True) -> str:
    """
    Create a visual representation of the reasoning trace.
    
    Args:
        trace: Dictionary with 'stages' key containing list of stage info
        show_details: Whether to show detailed info for each stage
        
    Returns:
        Formatted string representation
    """
    output_lines = []
    output_lines.append("\n" + "=" * 60)
    output_lines.append("REASONING TRACE")
    output_lines.append("=" * 60)
    
    stages = trace.get("stages", [])
    
    for i, stage in enumerate(stages, 1):
        stage_name = stage.get("stage", f"Stage {i}")
        output_lines.append(f"\n▶ Stage {i}: {stage_name}")
        output_lines.append("-" * 40)
        
        for key, value in stage.items():
            if key == "stage":
                continue
            
            if isinstance(value, list):
                output_lines.append(f"  {key}:")
                for item in value[:5]:  # Limit to 5 items
                    output_lines.append(f"    • {item}")
                if len(value) > 5:
                    output_lines.append(f"    ... and {len(value) - 5} more")
            elif isinstance(value, dict):
                output_lines.append(f"  {key}:")
                for k, v in list(value.items())[:5]:
                    output_lines.append(f"    {k}: {v}")
            else:
                # Truncate long strings
                str_value = str(value)
                if len(str_value) > 100:
                    str_value = str_value[:100] + "..."
                output_lines.append(f"  {key}: {str_value}")
    
    output_lines.append("\n" + "=" * 60)
    
    return "\n".join(output_lines)


def format_result(result, use_rich: bool = True) -> str:
    """
    Format an agent response for display.
    
    Args:
        result: AgentResponse object
        use_rich: Whether to use rich formatting (for terminal)
        
    Returns:
        Formatted string
    """
    if use_rich:
        return _format_result_rich(result)
    else:
        return _format_result_plain(result)


def _format_result_rich(result) -> None:
    """Format result using rich library for terminal display."""
    
    # Main answer panel
    answer_text = result.answer if hasattr(result, 'answer') else str(result)
    
    # Determine panel color based on confidence
    confidence = getattr(result, 'confidence', 0.5)
    if confidence >= 0.8:
        panel_style = "green"
        confidence_emoji = "✅"
    elif confidence >= 0.5:
        panel_style = "yellow"
        confidence_emoji = "⚠️"
    else:
        panel_style = "red"
        confidence_emoji = "❌"
    
    console.print()
    console.print(Panel(
        answer_text,
        title="[bold]Agent Response[/bold]",
        border_style=panel_style,
        padding=(1, 2)
    ))
    
    # Metadata table
    table = Table(box=box.ROUNDED, show_header=True)
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="white")
    
    table.add_row("Confidence", f"{confidence_emoji} {confidence:.1%}")
    
    corrections = getattr(result, 'corrections_made', 0)
    table.add_row("Corrections Made", str(corrections))
    
    error = getattr(result, 'error_detected', None)
    error_str = error if error else "None"
    table.add_row("Error Detected", error_str)
    
    verified_claims = getattr(result, 'verified_claims', [])
    table.add_row("Verified Claims", str(len(verified_claims)))
    
    console.print(table)
    
    # Verified claims
    if verified_claims:
        console.print("\n[bold cyan]Verified Claims:[/bold cyan]")
        for claim in verified_claims[:5]:
            console.print(f"  ✓ {claim}")
        if len(verified_claims) > 5:
            console.print(f"  ... and {len(verified_claims) - 5} more")


def _format_result_plain(result) -> str:
    """Format result as plain text."""
    lines = []
    
    answer = result.answer if hasattr(result, 'answer') else str(result)
    confidence = getattr(result, 'confidence', 0.5)
    corrections = getattr(result, 'corrections_made', 0)
    error = getattr(result, 'error_detected', None)
    verified_claims = getattr(result, 'verified_claims', [])
    
    lines.append("=" * 50)
    lines.append("AGENT RESPONSE")
    lines.append("=" * 50)
    lines.append(f"\n{answer}\n")
    lines.append("-" * 50)
    lines.append(f"Confidence: {confidence:.1%}")
    lines.append(f"Corrections Made: {corrections}")
    lines.append(f"Error Detected: {error or 'None'}")
    lines.append(f"Verified Claims: {len(verified_claims)}")
    
    if verified_claims:
        lines.append("\nVerified Claims:")
        for claim in verified_claims[:5]:
            lines.append(f"  ✓ {claim}")
    
    lines.append("=" * 50)
    
    return "\n".join(lines)


def print_welcome_banner():
    """Print a welcome banner for the agent."""
    banner = """
╔═══════════════════════════════════════════════════════════════════╗
║                                                                   ║
║   🧠 META-COGNITIVE NEURO-SYMBOLIC AGENT                         ║
║                                                                   ║
║   Combining Neural LLMs with Symbolic Reasoning                  ║
║   for Self-Correcting AI                                         ║
║                                                                   ║
╚═══════════════════════════════════════════════════════════════════╝
"""
    console.print(banner, style="bold cyan")


def print_error(message: str):
    """Print an error message."""
    console.print(f"[bold red]Error:[/bold red] {message}")


def print_success(message: str):
    """Print a success message."""
    console.print(f"[bold green]✓[/bold green] {message}")


def print_warning(message: str):
    """Print a warning message."""
    console.print(f"[bold yellow]⚠[/bold yellow] {message}")


def print_stage(stage_name: str, description: str = ""):
    """Print a stage indicator."""
    console.print(f"\n[bold blue]▶ {stage_name}[/bold blue]")
    if description:
        console.print(f"  {description}")


# Testing
if __name__ == "__main__":
    print_welcome_banner()
    
    # Test with mock result
    class MockResult:
        answer = "Paris is the capital of France with a population of 2.1 million."
        confidence = 0.92
        corrections_made = 0
        error_detected = None
        verified_claims = ["capital_of(france, paris)", "population(paris, 2100000)"]
    
    format_result(MockResult())
    
    # Test trace visualization
    trace = {
        "stages": [
            {"stage": "Neural Generation", "output": "Paris is...", "claims_extracted": 2},
            {"stage": "Symbolic Verification", "verifications": [{"claim": "capital(france, paris)", "result": "true"}]},
        ]
    }
    
    print(visualize_reasoning_trace(trace))
