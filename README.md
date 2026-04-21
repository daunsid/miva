# Miva - Research Agent

A powerful research assistant built with Streamlit, LangGraph, and MCP (Model Context Protocol) that helps users decompose complex research questions into targeted search queries and gather comprehensive information.

## Features

- **Intelligent Query Planning**: Automatically breaks down research goals into focused, targeted search queries
- **Multi-Tool Search Integration**: Leverages MCP tools for comprehensive information gathering
- **Interactive Chat Interface**: Clean Streamlit UI for natural conversation and research exploration
- **Research Details View**: Expandable sections showing planned queries and raw search results
- **LangGraph Orchestration**: Robust workflow management for complex research tasks

## Installation

### Prerequisites

- Python 3.12 or higher
- uv package manager (recommended)

### Setup

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd miva
   ```

2. Install dependencies using uv:
   ```bash
   uv sync
   ```

3. Set up environment variables:
   Create a `.env` file in the root directory with your API keys:
   ```
   # Add your API keys here (e.g., for AWS Bedrock, search providers)
   AWS_ACCESS_KEY_ID=your_key
   AWS_SECRET_ACCESS_KEY=your_secret
   ```

## Usage

### Running the Application

Start the Streamlit app:
```bash
uv run streamlit run app.py
```

Open your browser to `http://localhost:8501` to access the Research Agent interface.

### Using the Research Agent

1. Enter your research question in the chat input
2. The agent will automatically plan targeted search queries
3. View the research process and results in the expandable details section
4. Continue the conversation for follow-up research

### MCP Server

The project includes an MCP server (`server.py`) that provides research planning and search tools. You can run it separately or integrate it with other MCP-compatible applications.

## Architecture

- **app.py**: Streamlit frontend for the chat interface
- **client.py**: LangGraph-based agent that orchestrates research planning and execution
- **server.py**: MCP server providing research tools
- **main.py**: Entry point (currently empty)

## Dependencies

- langchain: Core LLM framework
- langchain-aws: AWS Bedrock integration
- langchain-mcp-adapters: MCP tool integration
- langchain-mongodb: Database integration (if used)
- streamlit: Web UI framework
- python-dotenv: Environment variable management

## Configuration

The agent uses Claude 3.5 Haiku via AWS Bedrock. Configure your AWS credentials in the `.env` file.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

<!-- ## License

[Add your license here] -->

## Support

For questions or issues, please open an issue on the GitHub repository.