import os

import streamlit as st

# Import the necessary functions from the RAG pipeline
from src.rag_pipeline import indexing_pipeline, get_answer
# Load environment variables from .env file
from dotenv import load_dotenv

load_dotenv()

# Set up the Streamlit app
st.set_page_config(page_title="Financial Policy Assistant", page_icon=":bank:", layout="centered")
st.title("Financial Policy Assistant Chatbot")
st.caption("Answers are grounded only in the uploaded financial policy documents, with page citations.")

# Upload Document
uploaded_file = st.file_uploader("Upload the financial policy document", type=["pdf"], key="file_uploader")

if uploaded_file is not None:
    safe_name = os.path.basename(uploaded_file.name)
    file_path = os.path.join("data", "sample_pdfs", safe_name)
    os.makedirs(os.path.dirname(file_path), exist_ok=True)

    with open(file_path, "wb") as f:
        f.write(uploaded_file.getbuffer())

    st.success("File uploaded successfully!")

    if st.button("Ingest/Process Document"):
        with st.spinner("Processing document..."):
            try:
                indexing_pipeline(file_path)
                st.success("Document processed and indexed successfully!")
            except Exception as e:
                st.error(f"Error processing document: {e}")

# Question Answering
st.subheader("Ask a question about the financial policies")

question = st.text_input(
    "Enter your question here",
    key="question_input",
    placeholder="e.g. What are the quotation requirements based on purchase value?",
)

if st.button("Get Answer"):
    if question.strip() == "":
        st.warning("Please enter a question.")
    else:
        with st.spinner("Getting answer..."):
            try:
                answer = get_answer(question)
                st.markdown(f"**Answer:** {answer}")
            except FileNotFoundError as e:
                st.warning(str(e))
            except Exception as e:
                st.error(f"Error getting answer: {e}")