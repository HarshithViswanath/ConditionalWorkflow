"""Backend for the College Assistant: your LangGraph RAG pipeline, packaged so a UI can import it."""

from typing import TypedDict, Annotated

from dotenv import load_dotenv
from langgraph.graph.message import add_messages
from langgraph.graph import StateGraph, START, END
from langchain_groq import ChatGroq
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS

load_dotenv()


class State(TypedDict):
    programme: str
    messages: Annotated[list, add_messages]
    query_type: str
    retrieved_context: str


def build_retriever(pdf_path: str, embeddings):
    document = PyPDFLoader(pdf_path).load()
    splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=100)
    chunks = splitter.split_documents(document)
    vectorstore = FAISS.from_documents(chunks, embeddings)
    return vectorstore.as_retriever(search_kwargs={"k": 4})


def build_graph(
    academics_pdf: str = "academics_handbook.pdf",
    fee_pdf: str = "fee_structure.pdf",
):
    """Builds retrievers + LLM + graph once and returns the compiled app."""
    
    embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
    academic_retriever = build_retriever(academics_pdf, embeddings)
    fee_retriever = build_retriever(fee_pdf, embeddings)
    llm = ChatGroq(model="openai/gpt-oss-120b", temperature=0.4)

    # ---------- nodes ----------
    def classifier_node(state: State) -> dict:
        last_message = state["messages"][-1].content
        prompt = (
            "Classify the following student query into exactly one category: "
            "'academic', 'fee', or 'general'.\n\n"
            "Use 'academic' for questions about attendance, exams, grading, credits, "
            "promotion, course structure, summer training, or degree requirements.\n"
            "Use 'fee' for questions about tuition, payment, refund, late charges, "
            "scholarships, or any money-related topic.\n"
            "Use 'general' for greetings, casual talk, or anything not related to "
            "the college rules or fee.\n\n"
            f"Query: {last_message}\n\n"
            "Return only one word: academic, fee, or general."
        )
        category = llm.invoke(prompt).content.strip().lower()
        if "academic" in category:
            category = "academic"
        elif "fee" in category:
            category = "fee"
        else:
            category = "general"
        return {"query_type": category}

    def academic_rag_node(state: State) -> dict:
        docs = academic_retriever.invoke(state["messages"][-1].content)
        return {"retrieved_context": "\n\n".join(d.page_content for d in docs)}

    def fee_rag_node(state: State) -> dict:
        docs = fee_retriever.invoke(state["messages"][-1].content)
        return {"retrieved_context": "\n\n".join(d.page_content for d in docs)}

    def general_node(state: State) -> dict:
        return {"retrieved_context": "NO_RETRIEVAL_NEEDED"}

    def response_node(state: State) -> dict:
        query = state["messages"][-1].content
        programme = state.get("programme", "Unknown")
        context = state["retrieved_context"]

        if context == "NO_RETRIEVAL_NEEDED":
            prompt = (
                f"You are a friendly college assistant talking to a {programme} student. "
                f"Answer this question using your own general knowledge:\n\n{query}"
            )
        else:
            prompt = (
                f"You are a college assistant helping a {programme} student. "
                f"Use the following context from the official college documents to answer "
                f"the question accurately. If the context mentions specific figures for "
                f"different programmes, highlight the one relevant to {programme} if possible.\n\n"
                f"Context:\n{context}\n\n"
                f"Question: {query}\n\n"
                f"Give a clear, friendly, and precise answer."
            )
        response = llm.invoke(prompt)
        return {"messages": [("ai", response.content.strip())]}

    def route_query(state: State):
        return {"academic": "academic_rag", "fee": "fee_rag"}.get(state["query_type"], "general")

    # ---------- graph ----------
    graph = StateGraph(State)
    graph.add_node("classifier", classifier_node)
    graph.add_node("academic_rag", academic_rag_node)
    graph.add_node("fee_rag", fee_rag_node)
    graph.add_node("general", general_node)
    graph.add_node("response", response_node)

    graph.add_edge(START, "classifier")
    graph.add_conditional_edges("classifier", route_query)
    graph.add_edge("academic_rag", "response")
    graph.add_edge("fee_rag", "response")
    graph.add_edge("general", "response")
    graph.add_edge("response", END)

    return graph.compile()


def ask(app, programme: str, question: str) -> dict:
    """Runs one question through the graph. Returns answer, route and the retrieved context."""
    result = app.invoke({"programme": programme, "messages": [("human", question)]})
    return {
        "answer": result["messages"][-1].content,
        "route": result.get("query_type", "general"),
        "context": result.get("retrieved_context", ""),
    }