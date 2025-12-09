from core import ask_smartSAT_multi
from mongo import query_satellite_data
from llm_adapter import generate_with_llm
from rag_adapter import query_with_rag


def ask_with_graph_llm(query):
    print("Step 1: Calling Core SmartSAT...")
    core_response = ask_smartSAT_multi(query)
    print(f"Core response: {core_response[:50]}...")

    print("Step 2: Querying MongoDB...")
    graph_context = ""
    try:
        results = query_satellite_data(limit=5)
        if results:
            graph_context = "\n".join(
                f"Satellite {record.get('sat_name', 'Unknown')} has sensor {record.get('sensor_name', 'Unknown')}."
                for record in results
            )
        else:
            graph_context = "No satellite data found in database."
        print("MongoDB query successful")
    except Exception as e:
        print(f"MongoDB query failed: {e}")
        graph_context = "(Database connection failed)"
    
    print("Step 3: calling RAG...")
    rag_context = query_with_rag(query)
    print(f"RAG context length: {len(rag_context)}")

    combined_prompt = (
        f"Database context:\n{graph_context}\n"
        f"SmartSAT data response:\n{core_response}\n"
        f"Retrieved external context via RAG:\n{rag_context}\n"
        f"User query:\n{query}\n"
        "Answer the question based on all above."
    )
    
    print("Step 4: Generating with LLM...")
    llm_output = generate_with_llm(combined_prompt)
    print("LLM generation complete")
    return llm_output
