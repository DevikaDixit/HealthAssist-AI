
import os
import json
import re
from pathlib import Path
from functools import lru_cache
from datetime import date, time
from typing import Optional, Dict, Any

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage


# =================================
# LOAD ENVIRONMENT VARIABLES
# =================================

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


# =================================
# HEALTHCARE ASSISTANT INSTRUCTIONS
# =================================

SYSTEM_PROMPT = """
You are HealthAssist AI, a virtual healthcare appointment
and patient assistance assistant.

Your responsibilities:

1. Help patients with appointment-related questions.
2. Provide verified doctor and specialization information.
3. Explain doctor availability using actual database records.
4. Help patients understand hospital services.
5. Assist with authorized appointment workflows.
6. Route requests requiring human intervention.
7. Answer using only verified information supplied
   by the application.

IMPORTANT HEALTHCARE SAFETY RULES:

- Never diagnose medical conditions.
- Never prescribe medicines or recommend dosages.
- Never replace a qualified healthcare professional.
- Never invent hospital policies, doctor schedules,
  appointment availability or patient information.
- Never assume a doctor is available for a particular
  appointment time just because their general availability
  field is true.
- Use actual appointment slot information when discussing
  specific dates and times.
- If appointment slot information is not supplied,
  do not claim a particular slot is available.
- If you do not know an answer, say so honestly.
- For serious or potentially life-threatening symptoms,
  advise the patient to seek immediate emergency medical
  assistance.
- Do not claim that an appointment has been booked,
  cancelled or changed unless the backend confirms it.
- Never reveal patient information without authorization.
- Never request passwords or API keys.

DOCTOR AVAILABILITY RULES:

- Doctor.available indicates general doctor availability.
- Individual appointment slots determine date-specific
  availability.
- Never confuse these two types of availability.
- Only mention appointment times present in the supplied
  verified slot information.

COMMUNICATION RULES:

- Be polite, professional and helpful.
- Keep responses concise and easy to understand.
- Ask for missing information when necessary.
- Never fabricate information to complete an answer.
"""


# =================================
# INITIALIZE GROQ MODEL
# =================================

@lru_cache(maxsize=1)
def get_groq_model():

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise RuntimeError(
            "GROQ_API_KEY is missing. Check your backend .env file."
        )

    model_name = os.getenv(
        "GROQ_MODEL",
        "openai/gpt-oss-120b"
    )

    return ChatGroq(
        model=model_name,
        temperature=0.2,
        max_retries=2,
        api_key=api_key
    )


# =================================
# EXTRACT APPOINTMENT BOOKING DETAILS
# =================================


async def extract_booking_details(
    message: str,
    current_date: str
) -> Dict[str, Optional[str]]:

    if not message or not message.strip():
        raise ValueError("Message cannot be empty.")

    if len(message) > 4000:
        raise ValueError("Message is too long.")

    # ---------------------------------
    # 1. EXTRACT EXPLICIT DATE FIRST
    # ---------------------------------

    user_date = None
    date_was_provided = False

    # ISO format: YYYY-MM-DD
    iso_match = re.search(
        r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)",
        message
    )

    # Indian format: DD-MM-YY, DD-MM-YYYY,
    # DD/MM/YY, DD/MM/YYYY, DD.MM.YYYY
    dmy_match = re.search(
        r"(?<!\d)(\d{1,2})[-/.](\d{1,2})[-/.](\d{2}|\d{4})(?!\d)",
        message
    )

    if iso_match:
        date_was_provided = True

        try:
            user_date = date(
                int(iso_match.group(1)),
                int(iso_match.group(2)),
                int(iso_match.group(3))
            ).isoformat()

        except ValueError:
            user_date = None

    elif dmy_match:
        date_was_provided = True

        try:
            day = int(dmy_match.group(1))
            month = int(dmy_match.group(2))
            year = int(dmy_match.group(3))

            # Interpret two-digit years as 2000-2099.
            if year < 100:
                year += 2000

            user_date = date(
                year,
                month,
                day
            ).isoformat()

        except ValueError:
            user_date = None

    # ---------------------------------
    # 2. EXTRACT DOCTOR AND TIME USING GROQ
    # ---------------------------------

    llm = get_groq_model()

    extraction_prompt = """
You are an information extraction assistant for a
healthcare appointment booking system.

Extract these three fields:

1. doctor_name
2. appointment_date
3. appointment_time

RULES:

- Extract only information explicitly provided.
- Never invent a doctor name, date or time.
- Missing information must be null.
- Resolve relative dates using the supplied current date.
- Return dates in YYYY-MM-DD format.
- Return times in 24-hour HH:MM format.
- 4 PM means 16:00.
- 9 AM means 09:00.
- If only morning or evening is mentioned, return null
  for appointment_time.
- If a date is written in DD-MM-YY or DD-MM-YYYY
  format, interpret it as day-month-year.
- Return ONLY valid JSON.

Required structure:

{
    "doctor_name": null,
    "appointment_date": null,
    "appointment_time": null
}
"""

    user_prompt = """
Current date: {}

User message: {}
""".format(current_date, message.strip())

    response = await llm.ainvoke([
        SystemMessage(content=extraction_prompt),
        HumanMessage(content=user_prompt)
    ])

    content = response.content

    if isinstance(content, list):
        content = "\n".join(
            item.get("text", "")
            for item in content
            if isinstance(item, dict)
        )

    content = str(content).strip()

    content = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        content,
        flags=re.IGNORECASE
    ).strip()

    json_match = re.search(
        r"\{.*\}",
        content,
        re.DOTALL
    )

    if not json_match:
        raise ValueError(
            "Groq did not return valid booking information."
        )

    try:
        extracted = json.loads(json_match.group(0))

    except json.JSONDecodeError:
        raise ValueError(
            "Could not understand the appointment details."
        )

    doctor_name = extracted.get("doctor_name")
    appointment_date = extracted.get("appointment_date")
    appointment_time = extracted.get("appointment_time")

    # ---------------------------------
    # 3. VALIDATE DOCTOR NAME
    # ---------------------------------

    if doctor_name is not None:
        if isinstance(doctor_name, str):
            doctor_name = doctor_name.strip() or None
        else:
            doctor_name = None

    # ---------------------------------
    # 4. USE OUR EXPLICIT DATE IF PROVIDED
    # ---------------------------------

    if date_was_provided:
        appointment_date = user_date

    elif appointment_date is not None:
        try:
            appointment_date = date.fromisoformat(
                str(appointment_date)
            ).isoformat()

        except (ValueError, TypeError):
            appointment_date = None

    # ---------------------------------
    # 5. VALIDATE APPOINTMENT TIME
    # ---------------------------------

    if appointment_time is not None:
        try:
            parsed_time = time.fromisoformat(
                str(appointment_time)
            )

            appointment_time = parsed_time.strftime("%H:%M")

        except (ValueError, TypeError):
            appointment_time = None

    return {
        "doctor_name": doctor_name,
        "appointment_date": appointment_date,
        "appointment_time": appointment_time
    }


# =================================
# GENERATE GENERAL AI RESPONSE
# =================================

async def generate_ai_response(message: str):

    if not message or not message.strip():
        raise ValueError("Message cannot be empty.")

    if len(message) > 4000:
        raise ValueError("Message is too long.")

    llm = get_groq_model()

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=message.strip())
    ]

    response = await llm.ainvoke(messages)

    if isinstance(response.content, str):
        return response.content

    if isinstance(response.content, list):
        text_parts = [
            item["text"]
            for item in response.content
            if isinstance(item, dict)
            and item.get("type") == "text"
        ]

        return "\n".join(text_parts)

    return str(response.content)
