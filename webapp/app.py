"""
Meta-Cognitive Neuro-Symbolic Agent - Web Interface

A Streamlit-based web interface for interacting with the agent.

Run with:
    streamlit run webapp/app.py
"""

import streamlit as st
import sys
from pathlib import Path

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.agent import MetaCognitiveAgent, create_agent
from src.utils.config import Config

# Page configuration
st.set_page_config(
    page_title="Meta-Cognitive NeSy Agent",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem;
        border-radius: 10px;
        margin-bottom: 2rem;
    }
    .main-header h1 {
        color: white;
        margin: 0;
        font-size: 2rem;
    }
    .main-header p {
        color: rgba(255,255,255,0.9);
        margin: 0.5rem 0 0 0;
    }
    .stMetric {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 10px;
    }
    .reasoning-stage {
        background-color: #f8f9fa;
        border-left: 4px solid #667eea;
        padding: 1rem;
        margin: 0.5rem 0;
        border-radius: 0 8px 8px 0;
    }
    .confidence-high {
        color: #28a745;
        font-weight: bold;
    }
    .confidence-medium {
        color: #ffc107;
        font-weight: bold;
    }
    .confidence-low {
        color: #dc3545;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)


@st.cache_resource
def load_agent():
    """Load the agent (cached to avoid reinitialization)."""
    return MetaCognitiveAgent()


def render_header():
    """Render the header."""
    st.markdown("""
    <div class="main-header">
        <h1>🧠 Meta-Cognitive Neuro-Symbolic Agent</h1>
        <p>Combining Neural LLMs with Symbolic Reasoning for Self-Correcting AI</p>
    </div>
    """, unsafe_allow_html=True)


def render_sidebar():
    """Render the sidebar with settings and info."""
    with st.sidebar:
        st.header("⚙️ Settings")
        
        enable_correction = st.checkbox(
            "Enable Self-Correction",
            value=True,
            help="Allow the agent to correct its own errors"
        )
        
        show_trace = st.checkbox(
            "Show Reasoning Trace",
            value=True,
            help="Display the step-by-step reasoning process"
        )
        
        st.divider()
        
        st.header("📊 Knowledge Base")
        
        try:
            agent = load_agent()
            stats = agent.get_knowledge_base_stats()
            
            col1, col2 = st.columns(2)
            col1.metric("Facts", stats['total_facts'])
            col2.metric("Rules", stats['rules'])
        except Exception as e:
            st.error(f"Error loading agent: {e}")
        
        st.divider()
        
        st.header("ℹ️ About")
        st.markdown("""
        This agent combines:
        - **Neural reasoning** (LLM)
        - **Symbolic verification** (Logic)
        - **Meta-cognition** (Self-monitoring)
        
        It can detect and correct its own errors!
        """)
        
        st.divider()
        
        st.header("📚 Example Queries")
        
        examples = [
            "Is Paris larger than London?",
            "What is the capital of France?",
            "What is the population of Tokyo?",
            "Is Berlin in Europe?",
        ]
        
        for example in examples:
            if st.button(example, key=f"ex_{example[:20]}"):
                st.session_state.query = example
        
        return enable_correction, show_trace


def render_response(response, show_trace: bool):
    """Render the agent response."""
    
    # Main answer
    st.header("💬 Response")
    st.write(response.answer)
    
    # Metrics row
    st.header("📈 Metrics")
    col1, col2, col3, col4 = st.columns(4)
    
    # Confidence with color coding
    confidence = response.confidence
    if confidence >= 0.8:
        confidence_class = "confidence-high"
        confidence_emoji = "✅"
    elif confidence >= 0.5:
        confidence_class = "confidence-medium"
        confidence_emoji = "⚠️"
    else:
        confidence_class = "confidence-low"
        confidence_emoji = "❌"
    
    col1.metric(
        "Confidence",
        f"{confidence_emoji} {confidence:.1%}"
    )
    
    col2.metric(
        "Corrections Made",
        response.corrections_made
    )
    
    col3.metric(
        "Verified Claims",
        len(response.verified_claims)
    )
    
    col4.metric(
        "Error Detected",
        response.error_detected or "None"
    )
    
    # Verified claims
    if response.verified_claims:
        with st.expander("✅ Verified Claims", expanded=False):
            for claim in response.verified_claims:
                st.write(f"• {claim}")
    
    # Reasoning trace
    if show_trace and response.reasoning_trace.get("stages"):
        st.header("🔍 Reasoning Trace")
        
        for i, stage in enumerate(response.reasoning_trace["stages"]):
            stage_name = stage.get("stage", f"Stage {i+1}")
            
            with st.expander(f"Stage {i+1}: {stage_name}", expanded=i==0):
                for key, value in stage.items():
                    if key == "stage":
                        continue
                    
                    if isinstance(value, list):
                        st.write(f"**{key}:**")
                        for item in value[:10]:
                            if isinstance(item, dict):
                                st.json(item)
                            else:
                                st.write(f"  • {item}")
                    elif isinstance(value, dict):
                        st.write(f"**{key}:**")
                        st.json(value)
                    else:
                        st.write(f"**{key}:** {value}")


def main():
    """Main Streamlit app."""
    render_header()
    
    # Load settings from sidebar
    enable_correction, show_trace = render_sidebar()
    
    # Query input
    st.header("💭 Ask a Question")
    
    # Get query from session state or input
    default_query = st.session_state.get("query", "")
    query = st.text_input(
        "Enter your question:",
        value=default_query,
        placeholder="e.g., Is Paris larger than London?",
        key="query_input"
    )
    
    col1, col2 = st.columns([1, 5])
    submit = col1.button("🔮 Ask Agent", type="primary")
    col2.write("")
    
    if submit and query:
        try:
            agent = load_agent()
            
            with st.spinner("🔄 Processing through meta-cognitive pipeline..."):
                response = agent.query(
                    query,
                    enable_correction=enable_correction,
                    verbose=False
                )
            
            render_response(response, show_trace)
            
        except Exception as e:
            st.error(f"Error: {e}")
            st.info("""
            **Troubleshooting:**
            1. Make sure Ollama is installed and running
            2. Pull a model: `ollama pull llama3.2:3b`
            3. Check Ollama status: `ollama list`
            """)
    
    elif submit:
        st.warning("Please enter a question first.")


if __name__ == "__main__":
    main()
