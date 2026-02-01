import json
import os
from typing import Optional
from mcp.server.fastmcp import FastMCP
from dotenv import load_dotenv

load_dotenv()

server = FastMCP("Interview Agent with Tools")

# Load questions from JSON
with open("questions.json", "r") as f:
    questions_db = json.load(f).get("questions", [])

# Initialize OpenAI
from openai import OpenAI
openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


# ==================== TOOL 1: SEARCH QUESTIONS ==================== Coded by deveshauti 
@server.tool()
async def search_questions(query: str, limit: int = 5) -> str:
    """Search for interview questions by keyword"""
    results = []
    query_lower = query.lower()
    
    for q in questions_db:
        if (query_lower in q["question"].lower() or
            query_lower in q.get("company", "").lower() or
            query_lower in q.get("job_role", "").lower()):
            results.append(q)
            if len(results) >= limit:
                break
    
    if not results:
        results = questions_db[:limit]
    
    return json.dumps({
        "status": "success",
        "tool": "search_questions",
        "query": query,
        "count": len(results),
        "results": results
    })


# ==================== TOOL 2: FILTER QUESTIONS ====================coded by deveshauti
@server.tool()
async def filter_questions(
    company: Optional[str] = None,
    job_role: Optional[str] = None,
    difficulty: Optional[str] = None
) -> str:
    """Filter questions by company, role, or difficulty"""
    results = questions_db
    
    if company:
        results = [q for q in results if q.get("company", "").lower() == company.lower()]
    if job_role:
        results = [q for q in results if q.get("job_role", "").lower() == job_role.lower()]
    if difficulty:
        results = [q for q in results if q.get("difficulty", "").lower() == difficulty.lower()]
    
    return json.dumps({
        "status": "success",
        "tool": "filter_questions",
        "filters": {"company": company, "job_role": job_role, "difficulty": difficulty},
        "count": len(results),
        "results": results
    })


# ==================== TOOL 3: GENERATE QUESTIONS ====================coded by priyanka abhang
@server.tool()
async def generate_questions(company: str, job_role: str, count: int = 3) -> str:
    """Generate new interview questions for a company and role"""
    prompt = f"Generate {count} unique interview questions for {company} {job_role} position. Make them specific and realistic."
    
    response = openai_client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=1500
    )
    
    generated = response.choices[0].message.content
    
    return json.dumps({
        "status": "success",
        "tool": "generate_questions",
        "company": company,
        "job_role": job_role,
        "count": count,
        "questions": generated
    })


# ==================== TOOL 4: GENERATE ANSWERS ==================== coded by priyanka abhang
@server.tool()
async def generate_answers(questions: list[str], job_role: str) -> str:
    """Generate detailed answers and tips for interview questions"""
    q_text = "\n".join([f"{i+1}. {q}" for i, q in enumerate(questions[:5])])
    
    prompt = f"""Provide detailed answers and preparation tips for these interview questions:

{q_text}

For each question provide:
1. Answer (2-3 sentences)
2. Key points
3. Example
4. Preparation tips

Job Role: {job_role}"""
    
    response = openai_client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=2000
    )
    
    answers = response.choices[0].message.content
    
    return json.dumps({
        "status": "success",
        "tool": "generate_answers",
        "job_role": job_role,
        "question_count": len(questions),
        "answers": answers
    })


# ==================== TOOL 5: GET COMPANIES ==================== coded by aditya nimbalkar
@server.tool()
async def get_companies() -> str:
    """Get list of all companies in database"""
    companies = sorted(list(set([q.get("company") for q in questions_db if q.get("company")])))
    
    return json.dumps({
        "status": "success",
        "tool": "get_companies",
        "companies": companies,
        "total": len(companies)
    })


# ==================== TOOL 6: GET STATS ==================== coded by aditya nimbalkar
@server.tool()
async def get_stats() -> str:
    """Get statistics about the question database"""
    stats = {
        "total_questions": len(questions_db),
        "unique_companies": len(set([q.get("company") for q in questions_db])),
        "by_difficulty": {
            "easy": len([q for q in questions_db if q.get("difficulty") == "easy"]),
            "medium": len([q for q in questions_db if q.get("difficulty") == "medium"]),
            "hard": len([q for q in questions_db if q.get("difficulty") == "hard"])
        },
        "by_type": {
            "technical": len([q for q in questions_db if q.get("interview_type") == "technical"]),
            "behavioral": len([q for q in questions_db if q.get("interview_type") == "behavioral"]),
            "hr": len([q for q in questions_db if q.get("interview_type") == "hr"])
        }
    }
    
    return json.dumps({
        "status": "success",
        "tool": "get_stats",
        "stats": stats
    })


# ==================== AGENT: ORCHESTRATES THE 6 TOOLS ====================

async def agent_run(user_query: str) -> str:
    """Agent that decides which tools to use based on user query"""
    query_lower = user_query.lower()
    response_text = ""
    
    # Decision 1: Check if user wants stats
    if "stats" in query_lower or "statistics" in query_lower or "summary" in query_lower:
        stats_result = await get_stats()
        stats_data = json.loads(stats_result)
        response_text += f"📊 Database Statistics:\n{json.dumps(stats_data['stats'], indent=2)}\n\n"
    
    # Decision 2: Check if user wants companies
    if "companies" in query_lower or "company list" in query_lower:
        companies_result = await get_companies()
        companies_data = json.loads(companies_result)
        response_text += f"🏢 Available Companies:\n{', '.join(companies_data['companies'])}\n\n"
    
    # Decision 3: Check if user wants to generate
    if "generate" in query_lower or "create" in query_lower:
        company = "Google"
        role = "Backend Engineer"
        
        for comp in ["google", "microsoft", "amazon", "facebook", "netflix"]:
            if comp in query_lower:
                company = comp.capitalize()
                break
        
        if "data" in query_lower:
            role = "Data Engineer"
        elif "frontend" in query_lower:
            role = "Frontend Engineer"
        elif "devops" in query_lower:
            role = "DevOps Engineer"
        
        gen_result = await generate_questions(company, role, count=3)
        gen_data = json.loads(gen_result)
        response_text += f"🎯 Generated Questions for {company} {role}:\n{gen_data['questions']}\n\n"
    
    # Decision 4: Check if user wants answers/tips
    if "answer" in query_lower or "tips" in query_lower or "prepare" in query_lower:
        search_query = query_lower.replace("answer", "").replace("tips", "").replace("prepare", "")
        search_result = await search_questions(search_query or "interview", limit=3)
        search_data = json.loads(search_result)
        
        if search_data["results"]:
            questions = [q["question"] for q in search_data["results"]]
            role = search_data["results"][0].get("job_role", "Software Engineer")
            
            answers_result = await generate_answers(questions, role)
            answers_data = json.loads(answers_result)
            response_text += f"💡 Answers & Tips:\n{answers_data['answers']}\n\n"
    
    # Decision 5: Check if filtering is requested
    if "filter" in query_lower or "difficulty" in query_lower:
        company = None
        difficulty = None
        
        if "google" in query_lower:
            company = "Google"
        elif "microsoft" in query_lower:
            company = "Microsoft"
        elif "amazon" in query_lower:
            company = "Amazon"
        
        if "hard" in query_lower:
            difficulty = "hard"
        elif "medium" in query_lower:
            difficulty = "medium"
        elif "easy" in query_lower:
            difficulty = "easy"
        
        filter_result = await filter_questions(company=company, difficulty=difficulty)
        filter_data = json.loads(filter_result)
        response_text += f"🔍 Filtered Results ({filter_data['count']} found):\n"
        for q in filter_data["results"][:3]:
            response_text += f"- {q['question']}\n"
        response_text += "\n"
    
    # Decision 6: Default to search
    if not response_text or "search" in query_lower:
        search_result = await search_questions(user_query, limit=5)
        search_data = json.loads(search_result)
        response_text += f"🔎 Search Results for '{user_query}' ({search_data['count']} found):\n"
        for q in search_data["results"]:
            response_text += f"- {q['question']} ({q['company']} - {q['difficulty']})\n"
    
    return json.dumps({
        "status": "success",
        "user_query": user_query,
        "agent_response": response_text.strip(),
        "tools_used": ["search_questions", "filter_questions", "generate_questions", "generate_answers", "get_companies", "get_stats"]
    })


# ==================== MAIN AGENT TOOL ====================

@server.tool()
async def interview_agent(query: str) -> str:
    """Main AI Agent - Uses all 6 tools intelligently based on your query"""
    return await agent_run(query)


def main():
    print(f"[OK] Loaded {len(questions_db)} questions")
    print("[OK] 6 Tools Available")
    print("[OK] Agentic AI Ready!")
    server.run()


if __name__ == "__main__":
    main()