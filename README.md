#  Hybrid AI E-commerce Support Chatbot

An intelligent, context-aware customer support chatbot designed for an e-commerce store selling Motor Spare Parts and Clothing. 

##  Architecture (How it works)
This project uses a **Hybrid AI Architecture** to combine the speed of traditional programming with the conversational flexibility of Generative AI:
1. **Regex (Python):** Extracts 3+ digit order numbers instantly.
2. **Local Database:** Simulates a database lookup to check order statuses.
3. **LLM Fallback:** Uses the Groq API (`openai/gpt-oss-120b`) to handle complex questions, multi-intent messages, and natural conversation.
4. **State Management:** Remembers context so users don't have to repeat themselves.

##  Tech Stack
- **Frontend:** Streamlit (Custom CSS for iMessage-style dark mode UI)
- **AI/LLM:** Groq API
- **Python Libraries:** `re` (Regex), `time`, `dotenv` (Environment variables)

##  How to Run Locally
1. Clone the repository.
2. Install dependencies: `pip install streamlit groq python-dotenv`
3. Create a `.env` file in the root directory and add your Groq API key: 
   ```text
   GROQ_API_KEY=your_groq_api_key_here
