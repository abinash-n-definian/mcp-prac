"""
FastMCP Leave Management Server (With 5 Employees)

This server manages employee leave requests using an in-memory database.

Capabilities:
- List employees
- Apply for leave
- Approve leave
- List leave requests
- Retrieve leave by ID
- Generate leave status email prompt

IMPORTANT RULES:
- Only valid emp_id values can apply for leave.
- Leave status can be: Pending, Approved.
- Dates must be provided in ISO format: YYYY-MM-DD.
- approve_leave should only be used for existing Pending requests.

Run:
    uv run leave_management_server.py
"""

from mcp.server.fastmcp import FastMCP
from typing import Dict, List
from datetime import datetime
import uuid

mcp = FastMCP("LeaveManagement", json_response=True)

# -----------------------
# In-Memory Employees DB
# -----------------------

employees_db: Dict[str, Dict] = {
    "EMP001": {"emp_id": "EMP001", "name": "Alice Johnson", "department": "HR"},
    "EMP002": {"emp_id": "EMP002", "name": "Bob Smith", "department": "Engineering"},
    "EMP003": {"emp_id": "EMP003", "name": "Charlie Brown", "department": "Finance"},
    "EMP004": {"emp_id": "EMP004", "name": "Diana Prince", "department": "Marketing"},
    "EMP005": {"emp_id": "EMP005", "name": "Ethan Hunt", "department": "Operations"},
}

leave_db: Dict[str, Dict] = {}

# -----------------------
# TOOLS
# -----------------------

@mcp.tool()
def list_employees() -> List[Dict]:
    """
    Retrieve all employees in the system.

    Use this tool:
    - When you need to know valid emp_id values.
    - Before applying for leave if emp_id is unknown.

    Returns:
        List of employee objects:
        {
            "emp_id": str,
            "name": str,
            "department": str
        }
    """
    return list(employees_db.values())


@mcp.tool()
def apply_leave(emp_id: str, start_date: str, end_date: str, reason: str) -> Dict:
    """
    Create a new leave request for an employee.

    Use this tool:
    - When an employee wants to request leave.
    - Only after confirming the emp_id exists.

    Parameters:
        emp_id (str): Must be one of the existing employee IDs.
        start_date (str): Leave start date in YYYY-MM-DD format.
        end_date (str): Leave end date in YYYY-MM-DD format.
        reason (str): Clear explanation for leave.

    Business Rules:
        - emp_id must exist in the employee database.
        - Dates must be valid ISO format.
        - A new leave is created with status = "Pending".

    Returns:
        Leave object:
        {
            "leave_id": str,
            "emp_id": str,
            "employee_name": str,
            "department": str,
            "start_date": str,
            "end_date": str,
            "reason": str,
            "status": "Pending",
            "applied_at": str (ISO timestamp)
        }

    Returns error:
        {"error": "Employee not found"}
    """

    if emp_id not in employees_db:
        return {"error": "Employee not found"}

    leave_id = str(uuid.uuid4())

    leave_request = {
        "leave_id": leave_id,
        "emp_id": emp_id,
        "employee_name": employees_db[emp_id]["name"],
        "department": employees_db[emp_id]["department"],
        "start_date": start_date,
        "end_date": end_date,
        "reason": reason,
        "status": "Pending",
        "applied_at": datetime.utcnow().isoformat()
    }

    leave_db[leave_id] = leave_request
    return leave_request


@mcp.tool()
def approve_leave(leave_id: str) -> Dict:
    """
    Approve an existing leave request.

    Use this tool:
    - Only when a leave request exists.
    - Only when the leave status is currently "Pending".

    Parameters:
        leave_id (str): Unique identifier of the leave request.

    Business Rules:
        - Leave must exist.
        - Status will be updated to "Approved".
        - approved_at timestamp will be added.

    Returns:
        Updated leave object.

    Returns error:
        {"error": "Leave request not found"}
    """

    if leave_id not in leave_db:
        return {"error": "Leave request not found"}

    leave_db[leave_id]["status"] = "Approved"
    leave_db[leave_id]["approved_at"] = datetime.utcnow().isoformat()
    return leave_db[leave_id]


@mcp.tool()
def list_leaves(emp_id: str = None, status: str = None) -> List[Dict]:
    """
    Retrieve leave requests.

    Use this tool:
    - To see all leave requests.
    - To filter by employee.
    - To filter by status (Pending or Approved).

    Optional Parameters:
        emp_id (str): Filter leaves for specific employee.
        status (str): Filter by leave status.

    Returns:
        List of leave objects.
    """

    leaves = list(leave_db.values())

    if emp_id:
        leaves = [l for l in leaves if l["emp_id"] == emp_id]

    if status:
        leaves = [l for l in leaves if l["status"] == status]

    return leaves


# -----------------------
# RESOURCE
# -----------------------

@mcp.resource("leave://{leave_id}")
def get_leave(leave_id: str) -> Dict:
    """
    Retrieve a specific leave request by ID.

    Use when:
    - You already have a leave_id.
    - You need the full leave details.

    Returns:
        Leave object if found.

    Returns error:
        {"error": "Leave request not found"}
    """
    return leave_db.get(leave_id, {"error": "Leave request not found"})


# -----------------------
# PROMPT
# -----------------------

@mcp.prompt()
def generate_leave_email(emp_id: str, status: str) -> str:
    """
    Generate an email prompt regarding leave status.

    Use this prompt:
    - After leave approval or rejection.
    - When drafting HR communication.

    Parameters:
        emp_id (str): Employee identifier.
        status (str): Expected values: Approved, Rejected, Pending.

    Returns:
        A detailed instruction prompt for generating a professional email.
    """

    if emp_id not in employees_db:
        return "Employee not found."

    employee_name = employees_db[emp_id]["name"]

    if status.lower() == "approved":
        return f"Write a professional email informing {employee_name} that their leave request has been approved."
    elif status.lower() == "rejected":
        return f"Write a polite email informing {employee_name} that their leave request has been rejected."
    else:
        return f"Write a professional update email to {employee_name} regarding their leave request."


# if __name__ == "__main__":
#     mcp.run(transport="streamable-http")

if __name__ == "__main__":
    print("Starting Leave MCP Server...")
    mcp.run()