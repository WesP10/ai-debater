from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from uuid import uuid4
import json
from models import SessionLocal, DebateSession
from dotenv import load_dotenv
import os
import google.generativeai as genai
import re

load_dotenv()

# Configure Google Generative AI
genai.configure(api_key=os.getenv('GOOGLE_API_KEY'))

# Set up models
powerful_model = genai.GenerativeModel('gemini-1.5-pro')  # More powerful for analysis
debate_model = genai.GenerativeModel('gemini-1.5-flash')  # Efficient for responses

app = FastAPI()

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # React dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def extract_json_from_response(text: str) -> str:
    """Extract JSON from markdown code blocks or raw text"""
    # Try to find JSON in code blocks first
    json_pattern = r'```(?:json)?\s*(\{.*?\})\s*```'
    match = re.search(json_pattern, text, re.DOTALL)
    if match:
        return match.group(1)
    
    # Try to find JSON without code blocks
    json_pattern = r'(\{.*?\})'
    match = re.search(json_pattern, text, re.DOTALL)
    if match:
        return match.group(1)
    
    return text

def generate_agent_prompts(question: str):
    prompt = f"""Analyze the following debate question and identify the top 2 most compelling positions/perspectives that could be debated:

Question: {question}

Instructions:
1. Identify 2-3 distinct viewpoints or positions on this topic
2. Select the 2 most interesting/debatable positions
3. Create concise role assignments (3-5 words each) for Agent A and Agent B
4. Create detailed debate prompts for each agent
5. The positions must be more than just "Pro" and "Con" - they should reflect real, opposing perspectives on the issue

Return a JSON object with this exact structure:
{{
    "agent_a_role": "Brief role description (3-5 words)",
    "agent_b_role": "Brief role description (3-5 words)", 
    "agent_a_prompt": "Detailed prompt for Agent A with their specific position and debate style",
    "agent_b_prompt": "Detailed prompt for Agent B with their specific position and debate style"
}}

Make sure the roles are clearly opposing and the prompts give each agent a distinct perspective to argue from."""
    
    try:
        print(f"DEBUG: Invoking powerful_model (gemini-1.5-pro)")
        print(f"DEBUG: Prompt length: {len(prompt)} characters")
        
        response = powerful_model.generate_content(prompt)
        print(f"DEBUG: Raw response type: {type(response)}")
        print(f"DEBUG: Raw response text: {response.text}")
        
        # Extract JSON from response (handle markdown formatting)
        content = extract_json_from_response(response.text)
        print(f"DEBUG: Extracted content: {content}")
        print(f"DEBUG: Content type: {type(content)}")
        
        # Parse the JSON response
        print("DEBUG: Attempting to parse JSON...")
        result = json.loads(content)
        print(f"DEBUG: Parsed JSON result: {result}")
        
        # Validate structure
        required_keys = ["agent_a_role", "agent_b_role", "agent_a_prompt", "agent_b_prompt"]
        missing_keys = [key for key in required_keys if key not in result]
        
        if not missing_keys:
            print("DEBUG: All required keys found, returning structured response")
            return {
                "roles": [result["agent_a_role"], result["agent_b_role"]],
                "prompts": [result["agent_a_prompt"], result["agent_b_prompt"]]
            }
        else:
            print(f"DEBUG: Missing keys: {missing_keys}")
            raise ValueError(f"Invalid response structure - missing keys: {missing_keys}")
            
    except json.JSONDecodeError as json_error:
        print(f"JSON Decode Error: {json_error}")
        print(f"Failed to parse content: {content}")
        # Fallback to simpler logic
        return {
            "roles": ["Pro Position", "Con Position"],
            "prompts": [
                f"Agent A: You are arguing FOR the position on: {question}. Present strong supporting arguments with evidence and logical reasoning.",
                f"Agent B: You are arguing AGAINST the position on: {question}. Present strong counterarguments and challenge the opposing viewpoint with evidence."
            ]
        }
    except Exception as e:
        print(f"Error generating prompts with powerful LLM: {e}")
        print(f"Exception type: {type(e)}")
        import traceback
        print(f"Full traceback: {traceback.format_exc()}")
        # Fallback to simpler logic
        return {
            "roles": ["Pro Position", "Con Position"],
            "prompts": [
                f"Agent A: You are arguing FOR the position on: {question}. Present strong supporting arguments with evidence and logical reasoning.",
                f"Agent B: You are arguing AGAINST the position on: {question}. Present strong counterarguments and challenge the opposing viewpoint with evidence."
            ]
        }

@app.get("/")
def read_root():
    return {"Hello": "World"}

@app.get("/test-ai")
def test_ai():
    """Test endpoint to debug AI functionality"""
    try:
        result = generate_agent_prompts("Should AI be regulated?")
        return {"success": True, "result": result}
    except Exception as e:
        import traceback
        return {"success": False, "error": str(e), "traceback": traceback.format_exc()}

@app.post("/summarize")
def summarize_text(request: dict):
    """Generate AI summary of text"""
    text = request.get("text", "")
    if not text.strip():
        raise HTTPException(status_code=400, detail="Text is required")
    
    try:
        summary_prompt = f"""Please provide a concise, engaging summary of the following text in 1-2 sentences. Keep it under 100 characters if possible:

Text: {text}

Summary:"""
        
        response = debate_model.generate_content(summary_prompt)
        summary = response.text.strip()
        
        # Ensure it's not too long
        if len(summary) > 150:
            summary = summary[:147] + "..."
            
        return {"summary": summary}
    except Exception as e:
        print(f"Summarization error: {e}")
        # Fallback to simple truncation
        fallback = text[:100] + "..." if len(text) > 100 else text
        return {"summary": fallback}

@app.post("/debate")
def create_debate(request: dict):
    question = request.get("question", "")
    if not question.strip():
        raise HTTPException(status_code=400, detail="Question is required")
    
    debate_id = str(uuid4())
    agent_data = generate_agent_prompts(question)
    
    db = SessionLocal()
    debate = DebateSession(
        id=debate_id, 
        question=question, 
        agents=json.dumps(agent_data["prompts"]), 
        turns=json.dumps([]), 
        status="active"
    )
    db.add(debate)
    db.commit()
    db.close()
    
    return {
        "debate_id": debate_id, 
        "agents": agent_data["prompts"],
        "agent_roles": agent_data["roles"]
    }

@app.post("/debate/{debate_id}/turn")
def take_turn(debate_id: str):
    db = SessionLocal()
    try:
        debate = db.query(DebateSession).filter(DebateSession.id == debate_id).first()
        if not debate:
            raise HTTPException(status_code=404, detail="Debate not found")
        
        agents = json.loads(debate.agents)
        turns = json.loads(debate.turns)
        
        # Check max turns
        max_turns = 10
        if len(turns) >= max_turns:
            debate.status = "completed"
            db.commit()
            return {"message": "Debate completed after max turns", "turns": turns, "status": "completed"}
        
        # Determine next agent (alternate starting with 0)
        next_agent = len(turns) % 2
        
        agent_prompt = agents[next_agent]
        question = debate.question
        
        # Build debate history
        history = "\n".join([f"Agent {t['agent']}: {t['response']}" for t in turns])
        
        # Create prompt for LLM
        full_prompt = f"{agent_prompt}\n\nDebate Question: {question}\n\nDebate History:\n{history}\n\nProvide your response as Agent {'A' if next_agent == 0 else 'B'}. Keep your response focused and clear:"
        
        try:
            response = debate_model.generate_content(full_prompt)
            content = response.text
            
            # Check for concession
            if "concede" in content.lower() or "i concede" in content.lower():
                debate.status = "completed"
            
            turns.append({"agent": next_agent, "response": content})
            debate.turns = json.dumps(turns)
            db.commit()
            
            return {"agent": next_agent, "response": content, "status": debate.status}
        except Exception as llm_error:
            print(f"LLM Error: {llm_error}")
            # Fallback response
            fallback_response = f"I apologize, but I'm having technical difficulties. Let me continue the debate: [Agent {next_agent} response placeholder]"
            turns.append({"agent": next_agent, "response": fallback_response})
            debate.turns = json.dumps(turns)
            db.commit()
            return {"agent": next_agent, "response": fallback_response, "status": debate.status}
            
    except Exception as e:
        print(f"Database Error: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")
    finally:
        db.close()

@app.put("/debate/{debate_id}/agents")
def update_agents(debate_id: str, agents: list[str]):
    if len(agents) != 2:
        raise HTTPException(status_code=400, detail="Must provide exactly 2 agents")
    
    db = SessionLocal()
    debate = db.query(DebateSession).filter(DebateSession.id == debate_id).first()
    if not debate:
        db.close()
        raise HTTPException(status_code=404, detail="Debate not found")
    
    debate.agents = json.dumps(agents)
    db.commit()
    db.close()
    return {"message": "Agents updated", "agents": agents}

@app.put("/debate/{debate_id}/turns/{turn_index}")
def update_turn(debate_id: str, turn_index: int, response: str):
    db = SessionLocal()
    debate = db.query(DebateSession).filter(DebateSession.id == debate_id).first()
    if not debate:
        db.close()
        raise HTTPException(status_code=404, detail="Debate not found")
    
    turns = json.loads(debate.turns)
    if turn_index < 0 or turn_index >= len(turns):
        db.close()
        raise HTTPException(status_code=400, detail="Invalid turn index")
    
    turns[turn_index]["response"] = response
    debate.turns = json.dumps(turns)
    db.commit()
    db.close()
    return {"message": "Turn updated", "turn_index": turn_index, "response": response}

# ...existing code...

# ...existing code...

@app.get("/session/{session_id}")
def get_session(session_id: str):
    db = SessionLocal()
    debate = db.query(DebateSession).filter(DebateSession.id == session_id).first()
    db.close()
    if not debate:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"question": debate.question, "agents": json.loads(debate.agents), "turns": json.loads(debate.turns), "status": debate.status}

@app.post("/session")
def create_session():
    session_id = str(uuid4())
    db = SessionLocal()
    debate = DebateSession(id=session_id, question="", agents=json.dumps([]), turns=json.dumps([]), status="created")
    db.add(debate)
    db.commit()
    db.close()
    return {"session_id": session_id}

@app.get("/agent")
def get_agents():
    return {"agents": ["Agent1", "Agent2"]}
