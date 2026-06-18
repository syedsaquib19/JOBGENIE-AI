import os
import sys
import json
import re
from pypdf import PdfReader
from groq_client import evaluate_job_match, generate_tailored_documents
from doc_generators import (
    generate_cv_docx,
    generate_cv_pdf,
    generate_cl_docx,
    generate_cl_pdf
)
from sheet_manager import append_to_google_sheet

# Ensure terminal output supports UTF-8 to prevent encoding crashes on Windows (e.g. from emojis in resume/description)
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

def extract_text_from_pdf(pdf_path):
    """
    Extracts text content from a PDF file using pypdf.
    """
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"PDF file not found at: {pdf_path}")
    
    print(f"Reading and extracting text from: {os.path.basename(pdf_path)}...")
    reader = PdfReader(pdf_path)
    text = ""
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text += page_text + "\n"
    
    if not text.strip():
        raise ValueError("No text could be extracted from the PDF. Is it scanned or empty?")
    
    print(f"Successfully extracted {len(text)} characters of text from the resume.\n")
    return text

def sanitize_folder_name(company, title):
    """
    Creates an ATS-friendly, OS-safe folder name by combining company and title,
    replacing spaces/hyphens with underscores, and removing special characters.
    """
    # Combine company and title
    combined = f"{company}_{title}"
    # Remove any character that is not alphanumeric, space, underscore, or hyphen
    cleaned = re.sub(r'[^a-zA-Z0-9\s_\-]', '', combined)
    # Replace spaces, hyphens, and multiple underscores with a single underscore
    cleaned = re.sub(r'[\s\-]+', '_', cleaned)
    cleaned = re.sub(r'_+', '_', cleaned)
    # Strip any leading or trailing underscores
    return cleaned.strip('_')

def main():
    resume_filename = "Syed Saquib Resume.pdf"
    jobs_filename = "linkedin_ai_engineer_jobs.json"
    outputs_base_dir = "Outputs"
    google_sheet_id = "1zhIAh5s0mcVmvTqIj4VRrkMZotrPqvT0utyfLdDmR6I"
    
    # 1. Check for Groq API Key
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        print("=" * 60)
        print("ERROR: GROQ_API_KEY environment variable is not set!")
        print("Please either:")
        print("  a) Run: $env:GROQ_API_KEY='your_api_key_here' in your PowerShell terminal before running this script.")
        print("  b) Create a '.env' file in this folder with the content: GROQ_API_KEY=your_api_key_here")
        print("=" * 60)
        sys.exit(1)
        
    # 2. Extract text from PDF resume
    try:
        resume_text = extract_text_from_pdf(resume_filename)
    except Exception as e:
        print(f"Error reading resume: {e}")
        sys.exit(1)

    # 3. Load Job Details
    if not os.path.exists(jobs_filename):
        print(f"Error: Job details JSON file not found at: {jobs_filename}")
        sys.exit(1)
        
    try:
        with open(jobs_filename, "r", encoding="utf-8") as f:
            jobs = json.load(f)
    except Exception as e:
        print(f"Error parsing {jobs_filename}: {e}")
        sys.exit(1)

    if not isinstance(jobs, list):
        print(f"Error: Expected a list of jobs in {jobs_filename}, got {type(jobs)}")
        sys.exit(1)

    print(f"Found {len(jobs)} jobs to process.\n")
    print("Beginning matching evaluation, sheet updates, and document tailoring pipeline...")
    print("=" * 70)

    good_matches = []
    all_results = []

    # 4. Loop over jobs, evaluate, update Google Sheets, and generate tailored documents
    for idx, job in enumerate(jobs, start=1):
        title = job.get("title", "Unknown Title")
        company = job.get("company", "Unknown Company")
        description = job.get("description", "")
        
        print(f"\n[{idx}/{len(jobs)}] PROCESSING: '{title}' at '{company}'")
        print("-" * 50)
        
        # A. Evaluate match score and extract sheet metrics
        print("   Evaluating match and generating sheet insights...")
        match_data = evaluate_job_match(resume_text, title, company, description)
        
        score_10 = match_data.get("match_score_10", 0)
        match_explanation = match_data.get("explanation", "")
        print(f"   Match Score: {score_10}/10")
        print(f"   Reason: {match_explanation}")
        
        is_good_match = score_10 > 6
        if is_good_match:
            print(f"   🎉 MATCH! Score is above 6. Job Title: {title}")
            good_matches.append((title, company, score_10))
            
        # B. Send details to Google Sheet
        print("   Appending record to Google Sheet...")
        append_to_google_sheet(google_sheet_id, match_data)
            
        # C. Prepare Output Directory
        folder_name = sanitize_folder_name(company, title)
        job_output_dir = os.path.join(outputs_base_dir, folder_name)
        
        print(f"   Generating tailored documents inside: {job_output_dir}...")
        
        try:
            # D. Call LLM to generate tailored contents
            doc_data = generate_tailored_documents(resume_text, title, company, description)
            
            # Extract structures
            cv_data = doc_data.get("cv", {})
            cl_data = doc_data.get("cover_letter", {})
            
            # E. Output DOCX and PDF CVs
            cv_docx_path = os.path.join(job_output_dir, "tailored_cv.docx")
            cv_pdf_path = os.path.join(job_output_dir, "tailored_cv.pdf")
            generate_cv_docx(cv_data, cv_docx_path)
            generate_cv_pdf(cv_data, cv_pdf_path)
            
            # F. Output DOCX and PDF Cover Letters
            cl_docx_path = os.path.join(job_output_dir, "cover_letter.docx")
            cl_pdf_path = os.path.join(job_output_dir, "cover_letter.pdf")
            generate_cl_docx(cl_data, cl_docx_path)
            generate_cl_pdf(cl_data, cl_pdf_path)
            
            print("   ✅ Successfully generated: tailored_cv.docx, tailored_cv.pdf, cover_letter.docx, cover_letter.pdf")
            status_msg = "Docs Generated Successfully"
        except Exception as e:
            print(f"   ❌ ERROR generating documents: {e}")
            status_msg = f"Failed: {str(e)}"
            
        all_results.append({
            "title": title,
            "company": company,
            "score": score_10,
            "status": status_msg
        })
        
        print("-" * 50)

    # 5. Final Terminal Print Summary
    print("\n" + "=" * 75)
    print("                           PIPELINE RUN SUMMARY")
    print("=" * 75)
    print(f"{'Job Title (Company)':<50} | {'Score':<5} | {'Status':<20}")
    print("-" * 75)
    
    for res in all_results:
        display_name = f"{res['title']} ({res['company']})"
        if len(display_name) > 48:
            display_name = display_name[:45] + "..."
            
        try:
            print(f"{display_name:<50} | {res['score']}/10 | {res['status']}")
        except UnicodeEncodeError:
            clean_display = display_name.encode('ascii', 'ignore').decode('ascii')
            print(f"{clean_display:<50} | {res['score']}/10 | {res['status']}")
            
    print("=" * 75)
    
    if good_matches:
        print(f"\nGood Matches (Score > 6):")
        for title, company, score in good_matches:
            print(f"  - {title} ({company}) - Score: {score}/10")
    else:
        print("\nNo jobs scored above a 6/10.")
    print("=" * 75)

if __name__ == "__main__":
    main()
