from typing import TypedDict

from langgraph.graph import StateGraph, START, END
from langchain_core.messages import SystemMessage, HumanMessage

from services.ai_service import get_groq_model, SYSTEM_PROMPT
from services.rag_service import generate_rag_response

# =================================
# WORKFLOW STATE
# =================================

class AgentState(TypedDict, total=False):
    message: str
    is_emergency: bool
    intent: str
    reply: str
    healthcare_services: list
    doctors: list
    doctor_slots: list
    sources: list
    used_rag: bool


# =================================
# EMERGENCY DETECTION
# =================================

EMERGENCY_PHRASES = [
    "can't breathe",
    "cannot breathe",
    "difficulty breathing",
    "trouble breathing",
    "severe chest pain",
    "chest pain",
    "unconscious",
    "not waking up",
    "severe bleeding",
    "heavy bleeding",
    "signs of stroke",
    "stroke symptoms",
    "overdose",
    "suicide attempt",
    "want to kill myself",
    "trying to hurt myself",
]


async def safety_check(state: AgentState):

    message = state["message"].lower()

    is_emergency = any(
        phrase in message
        for phrase in EMERGENCY_PHRASES
    )

    return {
        "is_emergency": is_emergency
    }


# =================================
# INTENT DETECTION
# =================================

async def classify_intent(state: AgentState):

    llm = get_groq_model()

    prompt = """
    Classify the user's message into exactly ONE category.

    Categories:
    appointment
    doctor_info
    patient_info
    healthcare_service
    healthcare_knowledge
    human_escalation
    general

    Instructions:

    - Appointment booking, cancellation, rescheduling,
      appointment status, or appointment availability:
      appointment.

    - Questions about registered doctors, doctor names,
      specializations, qualifications, or doctor schedules:
      doctor_info.

    - Questions about patient records, medical history,
      personal patient details, or patient information:
      patient_info.

    - Questions about healthcare services, facilities,
      departments, treatments, or amenities actually
      offered by this hospital:
      healthcare_service.

    - Questions about general health education, nutrition,
      diet, wellness, preventive healthcare, healthy habits,
      fitness, common health conditions, or health information
      covered by approved healthcare documents:
      healthcare_knowledge.

    - Requests to speak to hospital staff, complaints,
      billing problems, or requests requiring human assistance:
      human_escalation.

    - Unrelated general conversation, greetings, casual chat,
      or topics outside the above categories:
      general.

    IMPORTANT CLASSIFICATION RULES:

    1. Distinguish between general healthcare knowledge and
       hospital-specific healthcare services.

    2. If the user asks for health advice, explanations,
       nutritional information, wellness tips, or preventive
       healthcare information, classify as healthcare_knowledge.

    3. If the user asks what services, facilities, or treatments
       this particular hospital provides, classify as
       healthcare_service.

    4. If the user asks about doctors registered at this hospital,
       classify as doctor_info.

    5. Do not classify general health education as healthcare_service.

    6. Return exactly ONE category name from the list above.

    7. Do not provide explanations, punctuation, or additional text.

    Return only the category name.
    """

    response = await llm.ainvoke([
        SystemMessage(content=prompt),
        HumanMessage(content=state["message"])
    ])

    content = response.content

    if isinstance(content, list):
        content = " ".join(
            item.get("text", "")
            for item in content
            if isinstance(item, dict)
        )

    detected = str(content).strip().lower()

    valid_categories = {
        "appointment",
        "doctor_info",
        "patient_info",
        "healthcare_service",
        "healthcare_knowledge",
        "human_escalation",
        "general",
    }

    intent = "general"

    if detected in valid_categories:
        intent = detected

    return {
        "intent": intent
    }


# =================================
# EMERGENCY RESPONSE
# =================================

async def emergency_response(state: AgentState):

    return {
        "reply": (
            "Your message may describe a medical emergency. "
            "Please seek immediate medical assistance or go "
            "to the nearest emergency department. Contact "
            "your local emergency services now. Do not wait "
            "for a response from this chatbot."
        )
    }

# =================================
# HUMAN ESCALATION RESPONSE
# =================================

async def human_escalation(state):
    return {
        "reply": (
            "I understand that you need assistance from our healthcare "
            "support team. I will route your request to the appropriate "
            "department."
        )
    }


# =================================
# GENERAL AI RESPONSE
# =================================

async def generate_response(state: AgentState):

    llm = get_groq_model()

    services = state.get("healthcare_services", [])
    doctors = state.get("doctors", [])
    doctor_slots = state.get("doctor_slots", [])

    prompt = f"""
    The user's detected request category is:
    {state["intent"]}

    USER MESSAGE:
    {state["message"]}

    =================================
    VERIFIED HEALTHCARE SERVICES
    =================================

    {services}

    =================================
    VERIFIED DOCTOR INFORMATION
    =================================

    {doctors}

    =================================
    VERIFIED APPOINTMENT SLOT INFORMATION
    =================================

    {doctor_slots}

    =================================
    RESPONSE INSTRUCTIONS
    =================================

    1. HEALTHCARE SERVICES

    - Answer using only the healthcare service information
      supplied above.
    - Mention service name, department and description
      when relevant.
    - Explain whether the service is available.
    - Never invent hospital services or policies.
    - If information is missing, say so.

    2. DOCTOR INFORMATION

    - Answer using only the doctor records supplied above.
    - You may list doctors and their specializations.
    - Explain the doctor's general availability using
      the available field.
    - General doctor availability does not guarantee
      that an individual appointment slot is free.
    - Never invent doctor names or specializations.

    3. APPOINTMENT SLOT AVAILABILITY

    - If doctor_slots contains status "no_matching_doctor",
    explain that no matching doctor was identified and
    ask the user to check the doctor's name or specialization.

    - If the user asks about a specific date but no slot
    information is supplied, ask for the required date
    or explain that availability could not be retrieved.

    - If the user asks about general doctor availability
    without a date, distinguish general availability
    from date-specific appointment availability.

    4. APPOINTMENT ACTIONS

    - Do not independently book appointments.
    - Do not independently cancel appointments.
    - Do not independently reschedule appointments.
    - These actions require controlled backend workflows.

    5. PATIENT INFORMATION

    - Do not claim to access patient records.
    - Never reveal personal patient information
      without authorization.

    6. MEDICAL SAFETY

    - Never diagnose medical conditions.
    - Never prescribe medicines or dosages.
    - Refer medical concerns to qualified healthcare staff.

    7. GENERAL RESPONSES

    - Be polite, helpful and concise.
    - If information is missing, explain that honestly.
    - Never invent information.

    Generate a response to the user's message.
    """

    response = await llm.ainvoke([
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=prompt)
    ])

    content = response.content

    if isinstance(content, str):
        reply = content

    elif isinstance(content, list):
        reply = "\n".join(
            item["text"]
            for item in content
            if isinstance(item, dict)
            and item.get("type") == "text"
        )

    else:
        reply = str(content)

    return {
        "reply": reply
    }

async def rag_response(state: AgentState):
    """
    Answer general healthcare education questions
    using the approved PDF knowledge base.
    """

    question = state["message"]

    result = await generate_rag_response(question)

    answer = result.get(
        "answer",
        "I couldn't find reliable information in the approved healthcare documents."
    )

    sources = result.get("sources", [])

    return {
        "reply": answer,
        "sources": sources,
        "used_rag": result.get("used_rag", False)
    }

# =================================
# WORKFLOW ROUTING
# =================================

def route_after_safety(state: AgentState):

    if state.get("is_emergency"):
        return "emergency"

    return "continue"


def route_after_intent(state: AgentState):

    intent = state.get("intent", "general")

    if intent == "human_escalation":
        return "human"

    if intent == "healthcare_knowledge":
        return "rag_response"

    return "general"

# =================================
# BUILD LANGGRAPH
# =================================

workflow = StateGraph(AgentState)

workflow.add_node("safety_check", safety_check)
workflow.add_node("classify_intent", classify_intent)
workflow.add_node("emergency_response", emergency_response)
workflow.add_node("human_escalation", human_escalation)
workflow.add_node("generate_response", generate_response)
workflow.add_node("rag_response", rag_response)

workflow.add_edge(START, "safety_check")

workflow.add_conditional_edges(
    "safety_check",
    route_after_safety,
    {
        "emergency": "emergency_response",
        "continue": "classify_intent",
    }
)

workflow.add_conditional_edges(
    "classify_intent",
    route_after_intent,
    {
        "human": "human_escalation",
        "rag_response": "rag_response",
        "general": "generate_response",
    }
)

workflow.add_edge("emergency_response", END)
workflow.add_edge("human_escalation", END)
workflow.add_edge("rag_response", END)
workflow.add_edge("generate_response", END)

agent = workflow.compile()


# =================================
# MAIN AGENT FUNCTION
# =================================


async def generate_agent_response(
    message: str,
    healthcare_services: list = None,
    doctors: list = None,
    doctor_slots: list = None
):

    if not message or not message.strip():
        raise ValueError("Message cannot be empty.")

    if len(message) > 4000:
        raise ValueError("Message is too long.")

    result = await agent.ainvoke({

        "message": message.strip(),

        "healthcare_services": healthcare_services or [],

        "doctors": doctors or [],

        "doctor_slots": doctor_slots or []

    })

    print("DEBUG - LangGraph response:", result["reply"])

    return {
        "reply": result.get("reply", ""),
        "sources": result.get("sources", []),
        "used_rag": result.get("used_rag", False)
    }	
