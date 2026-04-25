# AI Negotiation Simulator 🤝

An Autonomous AI Negotiation Simulator powered by Groq LLMs. Watch two AI agents haggle in real-time through a stunning Streamlit UI with live analytics, SQLite logging, and strict OOP logic.

## Features
- **Real-Time Simulation**: Watch an AI Buyer and AI Seller interact autonomously using dynamic conversational flows.
- **Object-Oriented Architecture**: Built with a clean OOP structure (Encapsulation, Inheritance, Polymorphism) making it easily extensible.
- **Custom System Prompts**: Adjust the underlying Groq system instructions for each agent directly from the UI.
- **Interactive Data Logging**: All negotiations are automatically tracked to a local SQLite database for persistence.
- **Streamlit Analytics Dashboard**: Beautiful wide-layout data grid and Plotly diagrams for visualizing win rates and average deal pricing!

## Tech Stack
- **Frontend / UI**: Streamlit (with Custom CSS styling)
- **Backend**: Python 3, Object-oriented classes
- **Database**: Built-in SQLite
- **LLM Engine**: Groq API (`llama-3.1-8b-instant`)
- **Data Visualization**: Pandas & Plotly Express

## Setup & Running Locally

1. **Install Requirements**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure your API Key**
   Rename `.env.example` to `.env` and insert your API key:
   ```env
   GROQ_API_KEY=your_groq_api_key_here
   ```

3. **Start the Application**
   ```bash
   streamlit run app.py
   ```
   Open `http://localhost:8501` to view the beautiful dashboard.

---
*Built as a 4th Semester Software Engineering Demonstration.*
