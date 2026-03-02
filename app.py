"""
Streamlit Web Interface for Professional RAG System
David's RAG System - Web Interface

Beautiful, interactive web interface for the RAG system
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import json
from pathlib import Path
import sys
import os

# Add the current directory to path so we can import our modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from rag_agent import RAGAgent
    from document_processor import DocumentProcessor
    from chunking_engine import ChunkingEngine
    from embedding_generator import EmbeddingGenerator
except ImportError:
    st.error("⚠️ RAG system modules not found. Make sure you're running from the correct directory.")
    st.stop()

# Page configuration
st.set_page_config(
    page_title="🚀 David's Professional RAG System",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 10px;
        margin-bottom: 2rem;
        text-align: center;
        color: white;
    }
    .metric-card {
        background: #f8f9fa;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #667eea;
    }
    .chat-message {
        padding: 1rem;
        margin: 0.5rem 0;
        border-radius: 8px;
    }
    .user-message {
        background: #e3f2fd;
        border-left: 4px solid #2196f3;
    }
    .bot-message {
        background: #f3e5f5;
        border-left: 4px solid #9c27b0;
    }
    .source-citation {
        background: #fff3e0;
        padding: 0.5rem;
        border-radius: 4px;
        margin: 0.5rem 0;
        font-size: 0.9em;
        border-left: 3px solid #ff9800;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []
if 'rag_agent' not in st.session_state:
    st.session_state.rag_agent = None
if 'system_stats' not in st.session_state:
    st.session_state.system_stats = {
        'total_queries': 0,
        'avg_response_time': 0,
        'avg_confidence': 0,
        'documents_processed': 0
    }

def initialize_rag_system():
    """Initialize the RAG system components"""
    try:
        with st.spinner("🚀 Initializing RAG System..."):
            agent = RAGAgent()
            st.session_state.rag_agent = agent
            
            # Check for existing collections
            collections = agent.vector_store.list_collections()
            st.session_state.available_collections = [col.name for col in collections]
            
            if collections:
                st.success(f"✅ RAG System initialized! Found {len(collections)} collection(s)")
                return True
            else:
                st.warning("⚠️ No document collections found. Please process some documents first.")
                return False
    except Exception as e:
        st.error(f"❌ Error initializing RAG system: {str(e)}")
        return False

def render_header():
    """Render the main header"""
    st.markdown("""
    <div class="main-header">
        <h1>🚀 David's Professional RAG System</h1>
        <p>Complete Retrieval-Augmented Generation with Scientific Evaluation</p>
        <p><em>From Zero to RAG Master - Now with Beautiful Web Interface!</em></p>
    </div>
    """, unsafe_allow_html=True)

def render_sidebar():
    """Render the sidebar with system controls"""
    st.sidebar.header("🎛️ System Controls")
    
    # System status
    if st.session_state.rag_agent is None:
        st.sidebar.error("❌ RAG System Not Initialized")
        if st.sidebar.button("🚀 Initialize System"):
            initialize_rag_system()
    else:
        st.sidebar.success("✅ RAG System Active")
    
    st.sidebar.divider()
    
    # Collection selection
    if st.session_state.rag_agent and st.session_state.available_collections:
        st.sidebar.subheader("📚 Document Collections")
        selected_collection = st.sidebar.selectbox(
            "Select Collection:",
            st.session_state.available_collections,
            key="selected_collection"
        )
        
        # Retrieval configuration
        st.sidebar.subheader("🔍 Retrieval Config")
        retrieval_configs = list(st.session_state.rag_agent.retrieval_configs.keys())
        selected_config = st.sidebar.selectbox(
            "Select Strategy:",
            retrieval_configs,
            key="selected_config"
        )
        
        # Advanced settings
        with st.sidebar.expander("⚙️ Advanced Settings"):
            use_hyde = st.checkbox("Use HyDE Enhancement", value=False)
            max_results = st.slider("Max Results", 1, 10, 5)
            confidence_threshold = st.slider("Confidence Threshold", 0.0, 1.0, 0.7)
    
    st.sidebar.divider()
    
    # System stats
    st.sidebar.subheader("📊 System Statistics")
    stats = st.session_state.system_stats
    st.sidebar.metric("Total Queries", stats['total_queries'])
    st.sidebar.metric("Avg Response Time", f"{stats['avg_response_time']:.2f}s")
    st.sidebar.metric("Avg Confidence", f"{stats['avg_confidence']:.2f}")

def render_chat_interface():
    """Render the main chat interface"""
    st.header("💬 Chat with Your Documents")
    
    if st.session_state.rag_agent is None:
        st.warning("⚠️ Please initialize the RAG system first using the sidebar.")
        return
    
    if not st.session_state.available_collections:
        st.warning("⚠️ No document collections available. Please process some documents first.")
        st.info("💡 Tip: Run `python run_masterclass.py` to process documents and create collections.")
        return
    
    # Chat input
    col1, col2 = st.columns([4, 1])
    with col1:
        user_query = st.text_input(
            "Ask a question about your documents:",
            placeholder="e.g., What is RAG and how does it work?",
            key="user_input"
        )
    with col2:
        search_button = st.button("🔍 Search", type="primary", use_container_width=True)
    
    # Process query
    if search_button and user_query.strip():
        process_user_query(user_query)
    
    # Display chat history
    display_chat_history()

def process_user_query(query):
    """Process user query and display results"""
    try:
        with st.spinner("🤖 Thinking..."):
            start_time = datetime.now()
            
            # Get selected collection and config
            collection = st.session_state.get('selected_collection', st.session_state.available_collections[0])
            config = st.session_state.get('selected_config', 'standard_conservative')
            
            # Query the RAG system
            result = st.session_state.rag_agent.ask(
                query=query,
                collection_name=collection,
                retrieval_config=config
            )
            
            end_time = datetime.now()
            response_time = (end_time - start_time).total_seconds()
            
            # Update statistics
            stats = st.session_state.system_stats
            stats['total_queries'] += 1
            stats['avg_response_time'] = (stats['avg_response_time'] * (stats['total_queries'] - 1) + response_time) / stats['total_queries']
            if 'confidence' in result:
                stats['avg_confidence'] = (stats['avg_confidence'] * (stats['total_queries'] - 1) + result['confidence']) / stats['total_queries']
            
            # Add to chat history
            chat_entry = {
                'timestamp': end_time,
                'query': query,
                'response': result.get('answer', 'No response generated'),
                'sources': result.get('sources', []),
                'confidence': result.get('confidence', 0),
                'response_time': response_time,
                'collection': collection,
                'config': config
            }
            
            st.session_state.chat_history.append(chat_entry)
            
    except Exception as e:
        st.error(f"❌ Error processing query: {str(e)}")

def display_chat_history():
    """Display the chat history"""
    if not st.session_state.chat_history:
        st.info("💡 Start a conversation by asking a question about your documents!")
        return
    
    # Reverse order to show newest first
    for i, chat in enumerate(reversed(st.session_state.chat_history)):
        with st.container():
            # User message
            st.markdown(f"""
            <div class="chat-message user-message">
                <strong>👤 You:</strong> {chat['query']}
            </div>
            """, unsafe_allow_html=True)
            
            # Bot response
            st.markdown(f"""
            <div class="chat-message bot-message">
                <strong>🤖 RAG Assistant:</strong><br>
                {chat['response']}
            </div>
            """, unsafe_allow_html=True)
            
            # Metadata and sources
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.caption(f"⏱️ {chat['response_time']:.2f}s")
            with col2:
                st.caption(f"🎯 {chat['confidence']:.2%} confidence")
            with col3:
                st.caption(f"📚 {chat['collection']}")
            with col4:
                st.caption(f"🔧 {chat['config']}")
            
            # Sources
            if chat['sources']:
                with st.expander(f"📖 Sources ({len(chat['sources'])})"):
                    for source in chat['sources']:
                        page_info = f" (Page {source['page']})" if source.get('page') else ""
                        similarity = source.get('similarity', 0)
                        st.markdown(f"""
                        <div class="source-citation">
                            📄 <strong>{source['source']}</strong>{page_info}<br>
                            🎯 Similarity: {similarity:.3f} | 🔧 Strategy: {source.get('chunk_strategy', 'Unknown')}
                        </div>
                        """, unsafe_allow_html=True)
            
            st.divider()

def render_dashboard():
    """Render the performance dashboard"""
    st.header("📊 Performance Dashboard")
    
    if not st.session_state.chat_history:
        st.info("💡 No data yet. Start chatting to see performance metrics!")
        return
    
    # Metrics overview
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown("""
        <div class="metric-card">
            <h3>📈 Total Queries</h3>
            <h2>{}</h2>
        </div>
        """.format(st.session_state.system_stats['total_queries']), unsafe_allow_html=True)
    
    with col2:
        avg_time = st.session_state.system_stats['avg_response_time']
        st.markdown("""
        <div class="metric-card">
            <h3>⏱️ Avg Response Time</h3>
            <h2>{:.2f}s</h2>
        </div>
        """.format(avg_time), unsafe_allow_html=True)
    
    with col3:
        avg_conf = st.session_state.system_stats['avg_confidence']
        st.markdown("""
        <div class="metric-card">
            <h3>🎯 Avg Confidence</h3>
            <h2>{:.1%}</h2>
        </div>
        """.format(avg_conf), unsafe_allow_html=True)
    
    with col4:
        collections_count = len(st.session_state.available_collections) if st.session_state.available_collections else 0
        st.markdown("""
        <div class="metric-card">
            <h3>📚 Collections</h3>
            <h2>{}</h2>
        </div>
        """.format(collections_count), unsafe_allow_html=True)
    
    # Charts
    if len(st.session_state.chat_history) >= 2:
        col1, col2 = st.columns(2)
        
        with col1:
            # Response time over time
            df = pd.DataFrame(st.session_state.chat_history)
            fig_time = px.line(
                df, 
                y='response_time', 
                title="📈 Response Time Over Time",
                labels={'response_time': 'Response Time (s)', 'index': 'Query Number'}
            )
            fig_time.update_layout(showlegend=False)
            st.plotly_chart(fig_time, use_container_width=True)
        
        with col2:
            # Confidence distribution
            fig_conf = px.histogram(
                df, 
                x='confidence', 
                title="🎯 Confidence Score Distribution",
                labels={'confidence': 'Confidence Score', 'count': 'Frequency'}
            )
            st.plotly_chart(fig_conf, use_container_width=True)

def main():
    """Main application"""
    render_header()
    render_sidebar()
    
    # Initialize system if not already done
    if st.session_state.rag_agent is None:
        if st.button("🚀 Initialize RAG System", type="primary"):
            initialize_rag_system()
    
    # Main content tabs
    tab1, tab2, tab3 = st.tabs(["💬 Chat", "📊 Dashboard", "ℹ️ About"])
    
    with tab1:
        render_chat_interface()
    
    with tab2:
        render_dashboard()
    
    with tab3:
        st.header("ℹ️ About This System")
        
        st.markdown("""
        ### 🚀 David's Professional RAG System
        
        This is a **complete, production-ready RAG (Retrieval-Augmented Generation) system** 
        with scientific evaluation and multiple strategies.
        
        #### ✨ Features:
        - **Multiple Chunking Strategies**: Recursive, Token-based, Semantic
        - **Scientific Evaluation**: LLM-as-Judge, performance metrics
        - **Advanced Techniques**: HyDE, adaptive retrieval
        - **Interactive Chat**: Real-time document Q&A
        - **Performance Dashboard**: Comprehensive analytics
        
        #### 🛠️ Technology Stack:
        - **Backend**: Python, LangChain, ChromaDB
        - **Frontend**: Streamlit
        - **LLM Providers**: OpenAI, Gemini
        - **Evaluation**: Automated metrics
        
        #### 🏆 Created by:
        **David De Cunto** - RAG Systems Specialist
        - Profile: ENFP-A, High IQ + ADHD (2e)
        - Expertise: AI, Psychology, Music, Digital Marketing
        - Achievement: Zero to RAG Master in one session!
        
        #### 📚 Learn More:
        - [GitHub Repository](https://github.com/Froggerr10/professional-rag-system)
        - [Standard Operating Procedure](https://github.com/Froggerr10/professional-rag-system/blob/main/POP.md)
        """)
        
        st.balloons()

if __name__ == "__main__":
    main()