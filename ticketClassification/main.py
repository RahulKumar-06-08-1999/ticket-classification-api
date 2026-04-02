from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from utils.msg_utils import parse_msg, clean_text, get_prediction, get_departments, get_priorities, get_services
import logging
import extract_msg
import asyncio

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)
app = FastAPI(title="MSG File Classification API")
DATA_DIR = "./data"

# Load departments, priorities, and services when the app starts
DEPARTMENTS = get_departments(DATA_DIR)
PRIORITIES = get_priorities()
SERVICES = get_services()

# Replace this with the actual frontend URL
origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"message": "Welcome to the MSG File Classification API!"}

@app.post("/process-msg-file", response_model=dict)
async def process_msg_file(file: UploadFile = File(...)):
    """Process an uploaded .msg file and predict its department, priority, service, and solution."""
    try:
        logger.info(f"Received file: {file.filename}")
        # Parse the .msg file
        subject, body = parse_msg(file.file)
        logger.debug(f"Parsed subject: {subject}")
        logger.debug(f"Parsed body: {body}")

        ticket_text = clean_text(subject + ' ' + body)
        logger.debug(f"Cleaned ticket text: {ticket_text}")

        # Run predictions concurrently using asyncio
        department_task = asyncio.create_task(get_prediction(ticket_text, "department", DEPARTMENTS))
        priority_task = asyncio.create_task(get_prediction(ticket_text, "priority", PRIORITIES))
        service_task = asyncio.create_task(get_prediction(ticket_text, "service", SERVICES))
        solution_task = asyncio.create_task(get_prediction(ticket_text, "solution"))

        department, priority, service, solution = await asyncio.gather(
            department_task, priority_task, service_task, solution_task
        )

        logger.info(f"Predictions - Department: {department}, Priority: {priority}, Service: {service}, Solution: {solution}")

        return {
            "department": department,
            "priority": priority,
            "service": service,
            "solution": solution
        }
    except extract_msg.exceptions.InvalidFileFormatError:
        logger.error(f"Invalid .msg file: {file.filename}")
        raise HTTPException(status_code=400, detail="Invalid or unsupported .msg file")
    except Exception as e:
        logger.error(f"Error processing .msg file: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to process .msg file")

