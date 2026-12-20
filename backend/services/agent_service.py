from typing import TypedDict

from langgraph.graph import StateGraph, START, END
from langchain_core.messages import SystemMessage, HumanMessage

from services.ai_service import get_groq_model, SYSTEM_PROMPT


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
    human_escalation
    general

    Instructions:

    - Appointment booking, cancellation, rescheduling
      or appointment status questions: appointment.

    - Doctor names, specializations, doctor availability,
      available appointment slots or doctor schedules:
      doctor_info.

    - Patient records or personal patient details:
      patient_info.

    - Hospital facilities or healthcare services:
      healthcare_service.

    - Requests to speak to staff, complaints, billing
      problems or requests for human assistance:
      human_escalation.

    - Everything else: general.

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
        "human_escalation",
        "general",
    }

    intent = "general"

    for category in valid_categories:
        if detected == category:
            intent = category
            break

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

async def human_escalation(state: AgentState):

    return {
        "reply": (
            "Your request may need assistance from hospital staff. "
            "I cannot submit or assign a staff request through "
            "this chat yet. Please contact the hospital reception "
            "or the appropriate department directly."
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


# =================================
# WORKFLOW ROUTING
# =================================

def route_after_safety(state: AgentState):

    if state.get("is_emergency"):
        return "emergency"

    return "continue"


def route_after_intent(state: AgentState):

    if state.get("intent") == "human_escalation":
        return "human"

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
        "general": "generate_response",
    }
)

workflow.add_edge("emergency_response", END)
workflow.add_edge("human_escalation", END)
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

    doctor_slots = doctor_slots or []

    result = await agent.ainvoke({

        "message": message.strip(),

        "healthcare_services": healthcare_services or [],

        "doctors": doctors or [],

        "doctor_slots": doctor_slots

    })

    print("DEBUG - LangGraph response:", result["reply"])

    return result["reply"]