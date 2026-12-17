
"""
Backend for the College Assistant:
LangGraph RAG pipeline with academic and fee routing.
"""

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


# ---------- State ----------

class State(TypedDict):
    programme: str
    messages: Annotated[list, add_messages]
    query_type: str
    retrieved_context: str


# ---------- Retriever ----------

def build_retriever(pdf_path: str, embeddings):

    document = PyPDFLoader(pdf_path).load()

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=100
    )

    chunks = splitter.split_documents(document)

    vectorstore = FAISS.from_documents(
        chunks,
        embeddings
    )

    return vectorstore.as_retriever(
        search_kwargs={"k": 4}
    )


# ---------- Build Graph ----------

def build_graph(
    academics_pdf: str = "academics_handbook.pdf",
    fee_pdf: str = "fee_structure.pdf",
):
    """
    Builds retrievers, LLM and LangGraph workflow.
    """

    print("Loading embedding model...")

    embeddings = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2"
    )

    print("Loading academic documents...")

    academic_retriever = build_retriever(
        academics_pdf,
        embeddings
    )

    print("Loading fee documents...")

    fee_retriever = build_retriever(
        fee_pdf,
        embeddings
    )

    print("Initializing Groq LLM...")

    llm = ChatGroq(
        model="openai/gpt-oss-120b",
        temperature=0.4
    )

    # ---------- Nodes ----------

    def classifier_node(state: State) -> dict:

        last_message = state["messages"][-1].content

        prompt = (
            "Classify the following student query into exactly one category: "
            "'academic', 'fee', or 'general'.\n\n"

            "Use 'academic' for questions about attendance, exams, grading, "
            "credits, promotion, course structure, summer training, "
            "or degree requirements.\n"

            "Use 'fee' for questions about tuition, payment, refund, "
            "late charges, scholarships, or any money-related topic.\n"

            "Use 'general' for greetings, casual talk, or anything "
            "not related to college rules or fees.\n\n"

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

    # ---------- Academic RAG Node ----------

    def academic_rag_node(state: State) -> dict:

        docs = academic_retriever.invoke(
            state["messages"][-1].content
        )

        context = "\n\n".join(
            d.page_content for d in docs
        )

        return {"retrieved_context": context}

    # ---------- Fee RAG Node ----------

    def fee_rag_node(state: State) -> dict:

        docs = fee_retriever.invoke(
            state["messages"][-1].content
        )

        context = "\n\n".join(
            d.page_content for d in docs
        )

        return {"retrieved_context": context}

    # ---------- General Node ----------

    def general_node(state: State) -> dict:

        return {
            "retrieved_context": "NO_RETRIEVAL_NEEDED"
        }

    # ---------- Response Node ----------

    def response_node(state: State) -> dict:

        query = state["messages"][-1].content

        programme = state.get(
            "programme",
            "Unknown"
        )

        context = state["retrieved_context"]

        if context == "NO_RETRIEVAL_NEEDED":

            prompt = (
                f"You are a friendly college assistant "
                f"talking to a {programme} student. "

                "Answer this question using your own general knowledge:\n\n"

                f"{query}"
            )

        else:

            prompt = (
                f"You are a college assistant helping a {programme} student. "

                "Use the following context from the official college "
                "documents to answer the question accurately. "

                f"If the context mentions specific figures for different "
                f"programmes, highlight the one relevant to {programme} "
                "if possible.\n\n"

                f"Context:\n{context}\n\n"

                f"Question: {query}\n\n"

                "Give a clear, friendly, and precise answer. "
                "If the answer is not available in the context, "
                "clearly say that the official documents do not "
                "provide sufficient information."
            )

        response = llm.invoke(prompt)

        return {
            "messages": [
                ("ai", response.content.strip())
            ]
        }

    # ---------- Conditional Routing ----------

    def route_query(state: State):

        return {
            "academic": "academic_rag",
            "fee": "fee_rag"
        }.get(
            state["query_type"],
            "general"
        )

    # ---------- Graph Construction ----------

    graph = StateGraph(State)

    graph.add_node("classifier", classifier_node)
    graph.add_node("academic_rag", academic_rag_node)
    graph.add_node("fee_rag", fee_rag_node)
    graph.add_node("general", general_node)
    graph.add_node("response", response_node)

    graph.add_edge(START, "classifier")

    graph.add_conditional_edges(
        "classifier",
        route_query
    )

    graph.add_edge("academic_rag", "response")
    graph.add_edge("fee_rag", "response")
    graph.add_edge("general", "response")

    graph.add_edge("response", END)

    return graph.compile()


# ---------- Ask Function ----------

def ask(app, programme: str, question: str) -> dict:

    result = app.invoke({
        "programme": programme,
        "messages": [
            ("human", question)
        ]
    })

    return {
        "answer": result["messages"][-1].content,
        "route": result.get("query_type", "general"),
        "context": result.get("retrieved_context", "")
    }


# ---------- Main Execution ----------

if __name__ == "__main__":

    print("\nInitializing College Assistant...\n")

    try:

        app = build_graph()

        print("\nCollege Assistant is ready!")

        programme = input(
            "\nEnter your programme: "
        )

        while True:

            question = input(
                "\nAsk your question (type 'exit' to quit): "
            ).strip()

            if question.lower() == "exit":
                print("\nGoodbye!")
                break

            if not question:
                print("Please enter a question.")
                continue

            try:

                result = ask(
                    app,
                    programme,
                    question
                )

                print("\nAssistant:", result["answer"])

                print(
                    "\nQuery category:",
                    result["route"]
                )

            except Exception as e:

                print("\nError processing question:", e)

    except Exception as e:

        print("\nFailed to initialize College Assistant:", e)
