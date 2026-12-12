"""
Evaluation dataset: jobs + candidate resumes with HUMAN relevance labels.

IMPORTANT (integrity note): the human labels below were assigned by reading
the resumes and job descriptions only — before any model scores were seen.
The runner computes model scores independently and compares the ranking
induced by those scores against these labels. Do not edit labels after
seeing results; if you add new cases, label them before running.
"""

JOBS = [
    {
        "id": "backend_engineer",
        "title": "Backend Engineer",
        "description": (
            "We are looking for a backend engineer to build REST APIs in Python using FastAPI. "
            "Experience with PostgreSQL databases and Docker deployment is required. "
            "Knowledge of Redis caching and JWT authentication is a plus."
        ),
        "required_skills": ["Python", "FastAPI", "PostgreSQL", "Docker", "Redis", "REST API"],
    },
    {
        "id": "frontend_engineer",
        "title": "Frontend Engineer",
        "description": (
            "We need a frontend engineer to build responsive web applications with React and TypeScript. "
            "Experience integrating REST APIs into user interfaces is required. "
            "Familiarity with Vite and modern CSS is a plus."
        ),
        "required_skills": ["React", "TypeScript", "JavaScript", "REST API"],
    },
    {
        "id": "data_analyst",
        "title": "Data Analyst",
        "description": (
            "We are hiring a data analyst to analyse business datasets using Python and Pandas. "
            "Strong SQL skills and experience querying PostgreSQL are required. "
            "Creating reports and dashboards for stakeholders is part of the role."
        ),
        "required_skills": ["Python", "Pandas", "SQL", "PostgreSQL"],
    },
]

# Human relevance scale, assigned by reading text only:
#   3 = strong fit for this job
#   2 = partial / adjacent fit
#   1 = weak partial overlap
#   0 = irrelevant to this job
HUMAN_LABELS = {
    "backend_engineer": {
        "strong_backend": 3,
        "partial_backend": 1,
        "strong_frontend": 0,
        "strong_data": 1,
        "partial_frontend": 0,
        "irrelevant_ops": 0,
    },
    "frontend_engineer": {
        "strong_backend": 0,
        "partial_backend": 0,
        "strong_frontend": 3,
        "strong_data": 0,
        "partial_frontend": 2,
        "irrelevant_ops": 0,
    },
    "data_analyst": {
        "strong_backend": 1,
        "partial_backend": 1,
        "strong_frontend": 0,
        "strong_data": 3,
        "partial_frontend": 0,
        "irrelevant_ops": 0,
    },
}

CANDIDATES = [
    {
        "id": "strong_backend",
        "name": "Strong Backend",
        "resume_text": """
            Alex Sharma
            Backend Engineer with 3 years of experience building web services.
            Built REST APIs with Python and FastAPI serving thousands of daily requests.
            Designed PostgreSQL database schemas and wrote optimised SQL queries.
            Deployed services using Docker and Docker Compose.
            Added Redis caching to reduce database load on hot endpoints.
            Implemented JWT authentication and role-based access control.
            Skills: Python, FastAPI, PostgreSQL, Docker, Redis, REST API, SQL, Git.
        """,
    },
    {
        "id": "partial_backend",
        "name": "Partial Backend",
        "resume_text": """
            Sam Patel
            Junior developer interested in backend development.
            Wrote Python scripts for automating file processing and data cleanup.
            Completed tutorial projects with Django following online courses.
            Basic knowledge of SQL queries such as SELECT and WHERE clauses.
            Used Git for version control on personal projects.
            No production experience deploying web applications.
            Skills: Python, SQL, Git, Django.
        """,
    },
    {
        "id": "strong_frontend",
        "name": "Strong Frontend",
        "resume_text": """
            Priya Nair
            Frontend Engineer specialising in React and TypeScript applications.
            Built responsive dashboards with React, TypeScript and Vite.
            Integrated REST APIs into interactive user interfaces with JavaScript.
            Worked on state management, form validation and accessible components.
            Collaborated with designers on modern CSS layouts.
            Skills: React, TypeScript, JavaScript, REST API, Vite, CSS, Git.
        """,
    },
    {
        "id": "strong_data",
        "name": "Strong Data Analyst",
        "resume_text": """
            Rahul Verma
            Data Analyst with experience in Python, Pandas and NumPy.
            Performed data analysis on business datasets using Pandas and NumPy.
            Wrote complex SQL queries against PostgreSQL databases for reporting.
            Built dashboards and weekly reports for business stakeholders.
            Cleaned and transformed raw data pipelines in Python.
            Skills: Python, Pandas, NumPy, SQL, PostgreSQL, Data Analysis, Excel.
        """,
    },
    {
        "id": "partial_frontend",
        "name": "Partial Frontend",
        "resume_text": """
            Neha Gupta
            Web developer with experience in HTML, CSS and JavaScript.
            Built static websites and landing pages with HTML and CSS.
            Added interactive elements using JavaScript and jQuery.
            Completed a few small React tutorial projects with basic components.
            No experience with TypeScript or production frontend frameworks.
            Skills: HTML, CSS, JavaScript, React, jQuery.
        """,
    },
    {
        "id": "irrelevant_ops",
        "name": "Irrelevant (Operations)",
        "resume_text": """
            Arjun Mehta
            Operations Executive with strong organisation and communication skills.
            Coordinated vendor scheduling and office operations for a services firm.
            Provided customer support by phone and email.
            Prepared spreadsheets, presentations and meeting notes.
            Managed calendars, travel bookings and event logistics.
            Skills: Communication, Scheduling, Spreadsheets, Presentations.
        """,
    },
]
