import os
import gradio as gr
import fitz  # PyMuPDF
import requests
from google.generativeai import GenerativeModel, configure
from dotenv import load_dotenv

load_dotenv()
# ✅ Set your Gemini API Key
GEMINI_API = os.getenv("GEMINI_API")
RAPID_API = os.getenv("RAPID_API")
configure(api_key=GEMINI_API)
model = GenerativeModel("gemini-2.0-flash")

# 📄 Extract text from various resume formats
def extract_resume_text(file):
    name = file.name.lower()

    if name.endswith(".pdf"):
        with fitz.open(file.name) as doc:
            text = "\n".join(page.get_text() for page in doc)
        return text

    return "❗ Unsupported file type."

# ✅ Resume Review
def analyze_resume(resume_file):
    if resume_file is None:
        return "❗ Please upload a resume."

    resume_text = extract_resume_text(resume_file)

    prompt = f"""
You are a professional resume reviewer.
Below is a resume:
{resume_text}

Please give your feedback using this structure:

🔹 ATS Score(0-100) :based on 
Customization,Spelling and Grammar, 
Summary Statement, Measurable Results, 
Word Choice, Formatting, Optimal Length,
Contact Information, Comprehensiveness

🔹 STRENGTHS  
- List 2–3 strengths.

🔹 WEAKNESSES / MISSING AREAS  
- Point out 2–3 weaknesses or missing details.

🔹 SUGGESTIONS FOR IMPROVEMENT  
- Write 2–4 direct suggestions using action verbs (Add, Improve, Fix).
"""
    response = model.generate_content(prompt)
    return response.text.strip()

# ✅ Generate Interview Questions
def generate_interview_questions(resume_file):
    if resume_file is None:
        return "❗ Please upload a resume."

    resume_text = extract_resume_text(resume_file)

    prompt = f"""
You are an expert technical interviewer and career coach.
Below is a resume:
{resume_text}

Your task is to:
1. Analyze the resume and detect:
   - Candidate's total experience (in years)
   - Key technical skills
   - Projects or domains mentioned

2. Based on your analysis, generate personalized interview questions:

🔹 Experience Level: X Years  
🔹 Skills: A, B, C  
🔹 Projects Mentioned: P1, P2

🔧 Technical Questions
1. ...

💼 Project/Domain-Specific Questions
1. ...

🧠 Design/System/Leadership (for 4+ years only)
1. ...

🧍 Behavioral or Scenario-Based Questions
1. ...
"""
    response = model.generate_content(prompt)
    return response.text.strip()

# ✅ Job Search
def find_jobs(resume_file, location):
    if resume_file is None:
        return "❗ Please upload a resume."
    if not location.strip():
        return "❗ Please enter a location."

    resume_text = extract_resume_text(resume_file)

    prompt = f"Extract 3 job-related keywords (skills or roles) from this resume (comma-separated only):\n{resume_text}"
    keywords_response = model.generate_content(prompt)
    keywords = keywords_response.text.strip().replace("\n", ", ")

    job_apis = [
        {
            "name": "JSearch",
            "url": "https://jsearch.p.rapidapi.com/search",
            "host": "jsearch.p.rapidapi.com",
            "key": RAPID_API,
            "params": {"query": f"{keywords} in {location}", "page": "1", "num_pages": "1", "country": "in"}
        }
    ]

    for api in job_apis:
        try:
            response = requests.get(
                api["url"],
                headers={
                    "X-RapidAPI-Key": api["key"],
                    "X-RapidAPI-Host": api["host"]
                },
                params=api["params"]
            )
            response.raise_for_status()
            data = response.json()

            jobs = data.get("data") or data.get("jobs")
            if not jobs:
                continue

            job_list = "\n\n".join([
                f"**{job.get('employer_name', job.get('company', 'Unknown'))}**\n"
                f"🔹 Title: {job.get('job_title', job.get('title', 'N/A'))}\n"
                f"📍 Location: {job.get('job_city', job.get('location', location))}\n"
                f"💰 Salary: {job.get('job_min_salary', '')} - {job.get('job_max_salary', '')} {job.get('job_salary_currency', '')}\n"
                f"🔗 [Apply Here]({job.get('job_apply_link', job.get('url', '#'))})"
                for job in jobs[:5]
            ])
            return f"✅ Jobs from **{api['name']}** (Keywords: `{keywords}`, Location: `{location}`)\n\n{job_list}"

        except Exception:
            continue

    return "❌ There is an issue. Failed to find jobs, Please try again later."

# ✅ Screen Multiple Resumes
def screen_multiple_resumes(resume_files, skill_input):
    if not resume_files or not skill_input.strip():
        return "❌ Please upload resumes and enter required skills."

    all_results = []

    for idx, resume in enumerate(resume_files, start=1):
        try:
            resume_text = extract_resume_text(resume)
            if resume_text.startswith("❌") or not resume_text.strip():
                all_results.append(
                    f"""📝 Resume {idx}
⚠️ Resume is empty or text could not be extracted.
- Summary: Not available.
- Matched Skills: None.
- Missing Skills: {skill_input.strip()}
- Match Score: 0
- Verdict: Not Shortlisted"""
                )
                continue

            prompt = f"""
You are an AI assistant helping a recruiter screen resumes. 
The recruiter is looking for the following skills: {skill_input.strip()}.

Your task:
1. Read the resume content.
2. Check whether the candidate has the required skills.
3. Return a one liner summary of the candidate.
4. Indicate if the resume is a good match or not, with a score from 0 to 100.

Please respond in the following format:
- Candidate Name:
- Summary:
- Experience
- Matched Skills:
- Missing Skills:
- Match Score:
- Verdict (Shortlisted / Not Shortlisted):

Resume:
{resume_text}
"""
            response = model.generate_content(prompt)
            content = response.text.strip() if hasattr(response, "text") else "❌ Unexpected response format."
            all_results.append(f"🔹📝 Resume {idx}\n{content}")

        except Exception as e:
            all_results.append(f"🔹📝 Resume {idx}\n❌ Error processing this resume: {e}")

    return "\n\n---\n\n".join(all_results)

# Custom CSS for beautiful styling
custom_css = """
/* Main container styling */
.gradio-container {
    max-width: 1200px;
    margin: 0 auto;
    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
}

/* Header styling */
.main-header {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
    padding: 2rem;
    text-align: center;
    border-radius: 15px;
    margin-bottom: 2rem;
    box-shadow: 0 10px 30px rgba(0,0,0,0.2);
}

.main-header h1 {
    font-size: 2.5rem;
    margin: 0;
    font-weight: 700;
    text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
}

.main-header p {
    font-size: 1.2rem;
    margin: 0.5rem 0 0 0;
    opacity: 0.9;
}

/* Tab styling */
.tab-nav {
    background: white;
    border-radius: 10px;
    box-shadow: 0 4px 15px rgba(0,0,0,0.1);
    overflow: hidden;
    margin-bottom: 1rem;
}

/* Button styling */
.custom-button {
    background: linear-gradient(45deg, #ff6b6b, #ffa500);
    border: none;
    color: white;
    padding: 12px 24px;
    border-radius: 25px;
    font-weight: 600;
    transition: all 0.3s ease;
    box-shadow: 0 4px 15px rgba(255,107,107,0.3);
}

.custom-button:hover {
    transform: translateY(-2px);
    box-shadow: 0 6px 20px rgba(255,107,107,0.4);
}

.analyze-btn {
    background: linear-gradient(45deg, #4CAF50, #45a049) !important;
}

.interview-btn {
    background: linear-gradient(45deg, #2196F3, #1976D2) !important;
}

.job-btn {
    background: linear-gradient(45deg, #FF9800, #F57C00) !important;
}

.screen-btn {
    background: linear-gradient(45deg, #9C27B0, #7B1FA2) !important;
}

/* Input field styling */
.input-field {
    border: 2px solid #E3F2FD;
    border-radius: 10px;
    padding: 12px;
    transition: all 0.3s ease;
    background: white;
}

.input-field:focus {
    border-color: #2196F3;
    box-shadow: 0 0 10px rgba(33,150,243,0.2);
}

/* File upload styling */
.file-upload {
    border: 2px dashed #E3F2FD;
    border-radius: 15px;
    padding: 2rem;
    text-align: center;
    background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
    transition: all 0.3s ease;
}

.file-upload:hover {
    border-color: #2196F3;
    background: linear-gradient(135deg, #e3f2fd 0%, #bbdefb 100%);
}

/* Output styling */
.output-container {
    background: white;
    border-radius: 15px;
    padding: 1.5rem;
    box-shadow: 0 4px 20px rgba(0,0,0,0.1);
    border-left: 5px solid #4CAF50;
}

/* Card styling for sections */
.feature-card {
    background: white;
    border-radius: 15px;
    padding: 1.5rem;
    margin: 1rem 0;
    box-shadow: 0 4px 20px rgba(0,0,0,0.1);
    border-top: 4px solid #667eea;
    transition: transform 0.3s ease;
}

.feature-card:hover {
    transform: translateY(-5px);
}

/* Responsive design */
@media (max-width: 768px) {
    .main-header h1 {
        font-size: 2rem;
    }
    
    .main-header p {
        font-size: 1rem;
    }
    
    .custom-button {
        padding: 10px 20px;
        font-size: 0.9rem;
    }
}

/* Loading animation */
@keyframes pulse {
    0% { opacity: 1; }
    50% { opacity: 0.5; }
    100% { opacity: 1; }
}

.loading {
    animation: pulse 2s infinite;
}

/* Success/Error styling */
.success {
    color: #4CAF50;
    background: #E8F5E8;
    padding: 1rem;
    border-radius: 10px;
    border-left: 4px solid #4CAF50;
}

.error {
    color: #f44336;
    background: #FFEBEE;
    padding: 1rem;
    border-radius: 10px;
    border-left: 4px solid #f44336;
}

/* Tab content styling */
.tab-content {
    padding: 2rem;
    background: white;
    border-radius: 0 0 15px 15px;
    box-shadow: 0 4px 20px rgba(0,0,0,0.1);
}

/* Row styling */
.button-row {
    display: flex;
    gap: 1rem;
    margin: 1rem 0;
    flex-wrap: wrap;
}

/* Icon styling */
.icon {
    font-size: 1.2em;
    margin-right: 0.5rem;
}
"""

# 🧠 Gradio UI with custom CSS
with gr.Blocks(css=custom_css, title="Career Mate") as demo:
    
    # Header
    gr.HTML("""
    <div class="main-header">
        <h1>🚀 Career Mate</h1>
        <p>AI-Powered Resume Analysis, Interview Prep & Job Search Platform</p>
    </div>
    """)

    with gr.Tab("📄 Resume Analyzer & Interview", elem_classes="tab-content"):
        gr.HTML("""
        <div class="feature-card">
            <h2>📊 Resume Analysis & Career Tools</h2>
            <p>Upload your resume to get comprehensive feedback, generate interview questions, and find matching job opportunities.</p>
        </div>
        """)
        
        with gr.Row():
            with gr.Column(scale=1):
                resume_file = gr.File(
                    label="📄 Upload Resume (PDF Only)", 
                    file_types=[".pdf"],
                    elem_classes="file-upload"
                )
            with gr.Column(scale=1):
                location_input = gr.Textbox(
                    label="🌍 Job Location", 
                    placeholder="e.g., Bangalore, Remote, Indore",
                    elem_classes="input-field"
                )
    
        with gr.Row(elem_classes="button-row"):
            btn_analyze = gr.Button("📋 Resume Review", elem_classes="custom-button analyze-btn")
            btn_questions = gr.Button("❓ Interview Questions", elem_classes="custom-button interview-btn")
            btn_jobs = gr.Button("💼 Job Search", elem_classes="custom-button job-btn")

        output = gr.Markdown(elem_classes="output-container")

        btn_analyze.click(fn=analyze_resume, inputs=[resume_file], outputs=output)
        btn_questions.click(fn=generate_interview_questions, inputs=[resume_file], outputs=output)
        btn_jobs.click(fn=find_jobs, inputs=[resume_file, location_input], outputs=output)

    with gr.Tab("📂 For Recruiters", elem_classes="tab-content"):
        gr.HTML("""
        <div class="feature-card">
            <h2>🎯 Bulk Resume Screening</h2>
            <p>Upload multiple resumes and automatically screen candidates based on required skills and experience.</p>
        </div>
        """)
        
        with gr.Row():
            with gr.Column(scale=1):
                resume_files = gr.Files(
                    label="📄 Upload Multiple Resumes (PDF Only)", 
                    file_types=[".pdf"],
                    elem_classes="file-upload"
                )
            with gr.Column(scale=1):
                skill_input = gr.Textbox(
                    label="🔍 Required Skills", 
                    placeholder="React, HTML, CSS, JavaScript, Python",
                    elem_classes="input-field"
                )
        
        btn_screen = gr.Button("🧠 Start Screening Process", elem_classes="custom-button screen-btn")
        
        screen_output = gr.Textbox(
            label="📋 Screening Results", 
            lines=25,
            elem_classes="output-container"
        )

        btn_screen.click(fn=screen_multiple_resumes, inputs=[resume_files, skill_input], outputs=screen_output)

    # Footer
    gr.HTML("""
    <div style="text-align: center; padding: 2rem; color: #666; border-top: 1px solid #eee; margin-top: 2rem;">
        <p>🤖 Powered by AI Technology | Built with ❤️ for Career Success</p>
    </div>
    """)

# 🚀 Launch
if __name__ == "__main__":
    demo.launch(debug=True, share=True)