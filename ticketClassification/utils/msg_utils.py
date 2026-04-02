import re
import os
import extract_msg
from typing import List, Tuple
import ollama
from fastapi import HTTPException
import logging
import asyncio

logger = logging.getLogger(__name__)

def parse_msg(file) -> Tuple[str, str]:
    """Parse an .msg file to extract subject and body."""
    msg = extract_msg.Message(file)
    subject = msg.subject if msg.subject else ""
    body = msg.body if msg.body else ""
    return subject, body

def clean_text(text: str) -> str:
    """Clean text by removing noise like signatures and special characters."""
    # Remove common signature lines
    signature_patterns = ["best regards", "sincerely", "thank you", "sent from my"]
    lines = text.split('\n')
    cleaned_lines = [line for line in lines if not any(pattern in line.lower() for pattern in signature_patterns)]
    text = ' '.join(cleaned_lines)
    # Remove URLs and phone numbers
    text = re.sub(r'http\S+|www\S+|[\d-]{10,}', '', text)
    # Remove special characters and lowercase
    return re.sub(r'\W+', ' ', text).lower().strip()

def get_departments(data_dir: str) -> List[str]:
    """Get list of department names from the data directory, ensuring consistency."""
    departments = [name for name in os.listdir(data_dir) if os.path.isdir(os.path.join(data_dir, name))]
    # Normalize department names (e.g., replace hyphens with spaces)
    return [name.replace('-', ' ') for name in departments]

def get_priorities() -> List[str]:
    """Return hardcoded list of priority levels."""
    return ["high", "medium", "low"]

def get_services() -> List[str]:
    """Return hardcoded list of service types."""
    return [
        "Account Support",
        "Refund Request",
        "Technical Assistance",
        "Campaign Support",
        "Order Tracking",
        "Product Inquiry"
    ]

def create_prompt(ticket_text: str, options: List[str], task: str) -> str:
    """Create a prompt for Ollama based on the task (department, priority, service, or solution)."""
    instruction = {
        "department": f"Classify the following ticket into one of these departments: {', '.join(options)}. If it’s about technical issues like computers, software, or networks, it’s likely IT Support or Technical Support.",
        "priority": f"Classify the urgency of the following ticket as one of these priorities: {', '.join(options)}.",
        "service": f"Classify the following ticket into one of these service types: {', '.join(options)}.",
        "solution": "Provide a concise solution or next step for the following ticket."
    }[task]

    formatting_note = {
        "department": "Return ONLY the exact department name.",
        "priority": "Return ONLY the priority level in lowercase.",
        "service": "Return ONLY the exact service type.",
        "solution": "Return ONLY the solution as a single sentence."
    }[task]

    examples = {
        "department": """Examples:
- "Action Required: Payment Discrepancy Found" -> Billing and Payments
- "Your Refund Has Been Processed" -> Billing and Payments
- "Failed Payment Attempt" -> Billing and Payments
- "Collaboration is so much easier with Microsoft Teams" -> IT Support
- "Don’t Miss Out, GenAI Intensive Course With Google!" -> Customer Service""",
        "priority": """Examples:
- "System down" -> high
- "Minor glitch" -> medium
- "Feature request" -> low""",
        "service": """Examples:
- "Laptop crashed" -> Technical Assistance
- "Payment dispute" -> Refund Request
- "Password reset" -> Account Support""",
        "solution": """Examples:
- "Laptop crashed" -> "Escalate to IT for troubleshooting."
- "Payment dispute" -> "Refer to billing team."""
    }[task]

    return f"""
You are a customer support assistant.
{instruction}
{formatting_note}

{examples}

Ticket: {ticket_text}
""".strip()

def ollama_predict(prompt: str) -> str:
    """Generate a prediction using the Ollama model."""
    try:
        response = ollama.generate(model='phi3', prompt=prompt)
        return response['response'].strip()
    except Exception as e:
        raise HTTPException(status_code=500, detail="Ollama inference failed.")

def clean_output(output: str, valid_options: List[str], ticket_text: str) -> str:
    """Clean the model's output and reclassify 'Other' if technical keywords are present."""
    cleaned = re.sub(r'[\n\-]+', ' ', output).strip()

    # If valid_options is None, skip matching logic
    if valid_options is None:
        return cleaned

    # If "Other" is predicted, check for IT Support keywords
    if cleaned == "Other":
        it_support_keywords = ["computer", "software", "hardware", "network", "wifi", "login", "password", "install", "update", "crash", "error", "teams"]
        if any(keyword in ticket_text.lower() for keyword in it_support_keywords):
            return "IT Support" if "IT Support" in valid_options else "Technical Support"

    # Match to valid options
    for option in valid_options:
        if option.lower() in cleaned.lower():
            return option
    return cleaned

async def get_prediction(ticket_text: str, task: str, options: List[str] = None) -> str:
    """Get a validated prediction for department, priority, service, or solution."""
    prompt = create_prompt(ticket_text, options or [], task)
    prediction = await asyncio.to_thread(ollama_predict, prompt)
    prediction = clean_output(prediction, options if task != "solution" else None, ticket_text)

    if task in ["department", "service"]:
        if prediction not in options:
            logger.warning(f"Invalid {task}: '{prediction}', assigning to 'Other'")
            return "Other"
    elif task == "priority":
        prediction = prediction.lower()
        if prediction not in options:
            logger.warning(f"Invalid priority: '{prediction}', assigning to 'medium'")
            return "medium"
    return prediction