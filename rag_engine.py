from retriever import retrieve
from prompts import build_prompt
from model_loader import generate

def rag_answer(query, role):
    results = retrieve(query, k=3)

    context = "\n\n".join([r["text"][:1500] for r in results])

    prompt = build_prompt(context, query, role)

    answer = generate(prompt)

    return {
        "answer": answer,
        "sources": results
    }

from retriever import find_similar_cases
from model_loader import generate

def analyze_case_similarity(case_text, role):
    results = find_similar_cases(case_text, k=3)

    combined_sections = ""

    for item in results:
        combined_sections += f"""
Rank {item['rank']}:
Act: {item['meta']['act']}
Section: {item['meta']['section']} – {item['meta']['heading']}
Provision:
{item['text'][:1200]}

--------------------------------
"""

    if role == "lawyer":
        instruction = """
You are an Indian legal research assistant.
For each ranked section, explain briefly (2-3 lines) why it is relevant to the case.
Use legal terminology.
Respond in structured format.
"""
    else:
        instruction = """
You are a legal assistant for a citizen.
For each ranked section, explain briefly (2-3 lines) how it relates to the case.
Use simple language.
"""

    prompt = f"""
{instruction}

Case Facts:
{case_text}

Legal Provisions:
{combined_sections}

Response:
"""

    explanation = generate(prompt)

    return {
        "analysis": explanation,
        "retrieved_sections": results
    }


def filter_relevant_sections(case_text, retrieved_sections):
    
    combined = ""
    
    for idx, item in enumerate(retrieved_sections):
        combined += f"""
Option {idx+1}:
Act: {item['meta']['act']}
Section: {item['meta']['section']}
Provision:
{item['text'][:800]}
--------------------------------
"""

    prompt = f"""
You are a legal expert.

Case Facts:
{case_text}

Below are retrieved legal provisions.

Identify which options are directly applicable to the case.
Return only the option numbers that are truly relevant.
If none are relevant, say NONE.

{combined}

Relevant Option Numbers:
"""

    response = generate(prompt)

    return response