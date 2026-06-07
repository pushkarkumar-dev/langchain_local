# FirstProject — LangChain + Google Gemini

A beginner LangChain project using Google Gemini as the LLM backend.

## Prerequisites

- Python >= 3.12
- A [Google AI Studio](https://aistudio.google.com/app/apikey) API key

## Setup

### 1. Create a virtual environment

```bash
python -m venv .venv
```

Activate it:

- **macOS / Linux**
  ```bash
  source .venv/bin/activate
  ```
- **Windows**
  ```bash
  .venv\Scripts\activate
  ```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Create the `.env` file

Create a `.env` file in the project root and add your Google API key:

```bash
GOOGLE_API_KEY=your_google_api_key_here
```

> The `.env` file is listed in `.gitignore` and will not be committed.

## Running the project

Run the core LangChain concept demo:

```bash
python CoreConcept.py
```

Run the main entry point:

```bash
python main.py
```
