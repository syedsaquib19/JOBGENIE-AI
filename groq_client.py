import os
import json
import time
from groq import Groq

def load_env():
    """
    Manually load environment variables from a .env file if it exists.
    """
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    if "=" in line:
                        key, val = line.split("=", 1)
                        os.environ[key.strip()] = val.strip()

# Load env variables on import
load_env()

def get_groq_client():
    """
    Retrieves the Groq API key and instantiates the client.
    """
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise ValueError(
            "GROQ_API_KEY environment variable is not set.\n"
            "Please either set it in your system environment or create a '.env' file "
            "in this directory containing:\n"
            "GROQ_API_KEY=your_actual_groq_api_key"
        )
    return Groq(api_key=api_key)

def evaluate_job_match(resume_text, job_title, job_company, job_description, model="llama-3.3-70b-versatile", attempt=1):
    """
    Sends the resume and job details to Groq LLM to determine match score and sheet data.
    Includes rate-limit fallback to 8B and exponential backoff retry for TPM.
    Returns: JSON object with score and Google Sheet metrics.
    """
    client = get_groq_client()
    
    system_prompt = (
        "You are an expert technical recruiter and AI talent matcher.\n"
        "Your task is to analyze the candidate's resume and a job description to perform two evaluations "
        "and return the result ONLY as a raw JSON object:\n"
        "1. Score the match on a scale of 0 to 10 (where 0 means no match at all, and 10 means a perfect match), "
        "and provide a brief 1-2 sentence explanation.\n"
        "2. Generate structured data to be recorded in a tracking sheet.\n\n"
        "CRITICAL RULE: The Match Score (both 0-10 and 0-100) must represent how well the candidate's original CV "
        "aligns with the job requirements based ONLY on existing skills, projects, experience, and qualifications "
        "present in the CV. Do not assume or extrapolate skills.\n\n"
        "You MUST respond ONLY with a raw JSON object. Do not wrap the JSON in markdown code blocks (like ```json), "
        "do not include any explanation or thinking tags outside the JSON, and do not include any introductory text. "
        "The JSON object must have exactly the following structure:\n"
        "{\n"
        '  "match_score_10": <integer from 0 to 10 (for terminal prints)>,\n'
        '  "explanation": "<1-2 sentences explaining why this score was given based on alignment between resume and job description>",\n'
        '  "job_title": "<exact job title extracted from the job description>",\n'
        '  "match_score": <integer from 0 to 100 representing CV alignment with requirements>,\n'
        '  "interview_prep_topics": [\n'
        '    "<topic 1>",\n'
        '    "<topic 2>"\n'
        '  ],\n'
        '  "acceptance_chance": <integer from 0 to 100 representing the estimated percentage chance of getting the job based on CV alignment and missing requirements>,\n'
        '  "application_status": "Applied"\n'
        "}"
    )
    
    user_prompt = f"""
Candidate's Resume Text:
{resume_text}

---

Job Details to Match:
Job Title: {job_title}
Company: {job_company}
Job Description:
{job_description}
"""

    try:
        chat_completion = client.chat.completions.create(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            model=model,
            response_format={"type": "json_object"},
            temperature=0.1,
        )
        
        response_text = chat_completion.choices[0].message.content.strip()
        result = json.loads(response_text)
        return result

    except Exception as e:
        err_msg = str(e).lower()
        if "rate_limit" in err_msg or "429" in err_msg:
            # If it's a TPD (tokens per day) limit on 70B, immediately fallback to 8B
            if "tpd" in err_msg and model == "llama-3.3-70b-versatile":
                print(f"      [Rate Limit TPD] Falling back to llama-3.1-8b-instant for evaluation...")
                return evaluate_job_match(resume_text, job_title, job_company, job_description, model="llama-3.1-8b-instant")
            
            # If it's a TPM (tokens per minute) limit or we've already fallen back to 8B, sleep and retry
            if attempt <= 4:
                sleep_time = attempt * 5
                print(f"      [Rate Limit TPM/API limit] Sleeping for {sleep_time}s and retrying (attempt {attempt}/4)...")
                time.sleep(sleep_time)
                return evaluate_job_match(resume_text, job_title, job_company, job_description, model=model, attempt=attempt+1)
        
        # Fallback return on final failure
        return {
            "match_score_10": 0,
            "explanation": f"Error calling Groq API: {str(e)}",
            "job_title": job_title,
            "match_score": 0,
            "interview_prep_topics": [],
            "acceptance_chance": 0,
            "application_status": "Applied"
        }

def generate_tailored_documents(resume_text, job_title, job_company, job_description, model="llama-3.3-70b-versatile", attempt=1):
    """
    Sends the resume and job details to Groq LLM to generate a tailored CV and Cover Letter.
    Includes rate-limit fallback to 8B and exponential backoff retry for TPM.
    """
    client = get_groq_client()
    
    system_prompt = (
        "You are an expert technical recruiter, resume writer, and career advisor. "
        "Your task is to tailor the candidate's CV and write a customized Cover Letter for a specific job posting, "
        "making them highly optimized for ATS and recruiter relevance.\n\n"
        "CRITICAL INSTRUCTIONS - FACTUAL ACCURACY IS MANDATORY:\n"
        "1. You must ONLY use skills, experience, certifications, and details that are explicitly present in the candidate's original CV. "
        "Do not invent, infer, assume, exaggerate, or add any experience, skill, project, certification, achievement, internship, "
        "responsibility, metric, publication, or qualification that is not in the original CV.\n"
        "2. If the job description requires technologies or skills the candidate does NOT have in their original CV "
        "(e.g., Python, AWS, Docker, LangChain), DO NOT ADD THEM. Keep the CV restricted to what they actually know: Java, JavaScript, "
        "SQL, HTML, CSS, React.js, Tailwind CSS, Node.js, Express.js, REST APIs, MySQL, MongoDB, Git, GitHub, Excel, Postman, VS Code. "
        "Instead, emphasize their solid computer science foundation, algorithms skill (NPTEL certification), and full-stack web development "
        "experience using JavaScript/React/Node/Express/MongoDB, showing their capacity to learn new frameworks quickly.\n"
        "3. Rephrase, reorganize, and emphasize existing details to match the keywords and goals of the job description. "
        "For example, if the job description mentions APIs, database management, and UI design, emphasize those elements of SageKart.\n"
        "4. DO NOT invent work history, roles, or internships. The candidate is a B.Tech student graduating in 2027 with NO work experience, "
        "so the resume sections must remain: Professional Summary, Technical Skills, Projects, Education, Certifications, Soft Skills.\n"
        "5. The Cover Letter must only mention projects, technologies, and achievements verifiably present in the original CV. "
        "Address it to the 'Hiring Manager' or 'Hiring Team at [Company]'.\n\n"
        "You MUST respond ONLY with a raw JSON object. Do not include markdown code block syntax (like ```json), "
        "do not include introductory/concluding text, and do not include thinking tags. The JSON must match the following structure:\n"
        "{\n"
        '  "cv": {\n'
        '    "name": "SYED SAQUIB",\n'
        '    "contact": {\n'
        '      "email": "Syedsaquib121@gmail.com",\n'
        '      "phone": "6204567257",\n'
        '      "location": "Bhopal, Madhya Pradesh - 462022",\n'
        '      "linkedin": "www.linkedin.com/in/syed-saquib-94218b291",\n'
        '      "github": "https://github.com/syedsaquib19"\n'
        '    },\n'
        '    "professional_summary": "<1-paragraph tailored summary emphasizing relevant technical base and project strengths>",\n'
        '    "technical_skills": {\n'
        '      "Languages": ["Java", "JavaScript", "SQL"],\n'
        '      "Frontend": ["HTML", "CSS", "React.js", "Tailwind CSS"],\n'
        '      "Backend & APIs": ["Node.js", "Express.js", "REST APIs"],\n'
        '      "Databases": ["MySQL", "MongoDB"],\n'
        '      "Tools & Platforms": ["Git", "GitHub", "Excel", "Postman", "VS CODE"],\n'
        '      "Core Concepts": ["Data Structures & Algorithms (DSA)", "OOPs", "DBMS", "Operating Systems (OS)", "Computer Networks (CN)"]\n'
        '    },\n'
        '    "projects": [\n'
        '      {\n'
        '        "name": "SageKart | Student-to-Student Campus Marketplace",\n'
        '        "tech_stack": "HTML, CSS, JavaScript, Node.js, Express.js, MongoDB, JWT, Vercel, Render",\n'
        '        "bullet_points": [\n'
        '          "<tailored bullet point 1 focusing on full-stack development details>",\n'
        '          "<tailored bullet point 2 focusing on APIs/database integration>",\n'
        '          "<tailored bullet point 3 focusing on user authentication/JWT>",\n'
        '          "<tailored bullet point 4 focusing on UI responsiveness/Tailwind>",\n'
        '          "<tailored bullet point 5 focusing on deployment/Vercel/Render>",\n'
        '          "<tailored bullet point 6 focusing on problem-solving or impact>"\n'
        '        ]\n'
        '      }\n'
        '    ],\n'
        '    "education": [\n'
        '      {\n'
        '        "degree": "B.Tech - Computer Science & Information Technology (CSIT)",\n'
        '        "institution": "Sagar Institute of Research and Technology, Bhopal",\n'
        '        "duration": "2023 - 2027"\n'
        '      }\n'
        '    ],\n'
        '    "certifications": [\n'
        '      "Fundamental Algorithms: Design and Analysis - NPTEL (2026)"\n'
        '    ],\n'
        '    "soft_skills": [\n'
        '      "Problem Solving",\n'
        '      "Teamwork & Collaboration",\n'
        '      "Adaptability",\n'
        '      "Analytical thinking",\n'
        '      "Communication"\n'
        '    ]\n'
        '  },\n'
        '  "cover_letter": {\n'
        '    "recipient_name": "Hiring Manager",\n'
        '    "company": "<Target Company Name>",\n'
        '    "job_title": "<Target Job Title>",\n'
        '    "body": "<Cover Letter text separated by double-newlines. Structure it into opening interest, academic background/technical skills, project highlight (SageKart), and a closing expressing adaptability and eagerness to learn target tech. Do not invent any skills.>"\n'
        '  }\n'
        "}"
    )
    
    user_prompt = f"""
Candidate's Original Resume Text:
{resume_text}

---

Target Job:
Job Title: {job_title}
Company: {job_company}
Job Description:
{job_description}
"""

    try:
        chat_completion = client.chat.completions.create(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            model=model,
            response_format={"type": "json_object"},
            temperature=0.2,
        )
        
        response_text = chat_completion.choices[0].message.content.strip()
        return json.loads(response_text)
    except Exception as e:
        err_msg = str(e).lower()
        if "rate_limit" in err_msg or "429" in err_msg:
            # If it's a TPD limit on 70B, immediately fallback to 8B
            if "tpd" in err_msg and model == "llama-3.3-70b-versatile":
                print(f"   [Rate Limit TPD] Falling back to llama-3.1-8b-instant for tailoring...")
                return generate_tailored_documents(resume_text, job_title, job_company, job_description, model="llama-3.1-8b-instant")
            
            # If it's a TPM limit or we are already on 8B, sleep and retry
            if attempt <= 4:
                sleep_time = attempt * 5
                print(f"   [Rate Limit TPM/API limit] Sleeping for {sleep_time}s and retrying (attempt {attempt}/4)...")
                time.sleep(sleep_time)
                return generate_tailored_documents(resume_text, job_title, job_company, job_description, model=model, attempt=attempt+1)
        raise e
