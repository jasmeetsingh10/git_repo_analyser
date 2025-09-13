import streamlit as st
import os
import subprocess
import time

# --- Page Configuration ---
st.set_page_config(
    page_title="AutoDoc Pro AI Analyst",
    page_icon="🤖",
    layout="wide"
)

# --- UI Elements ---
st.title("AutoDoc Pro 🤖")
st.markdown("Your AI-Powered Project Analyst. Enter a public GitHub repository or a local project path to generate a comprehensive analysis.")

source_type = st.radio(
    "Select the source of your project:",
    ('GitHub URL', 'Local Path'),
    horizontal=True,
    label_visibility="collapsed"
)

if source_type == 'GitHub URL':
    source_input = st.text_input("Enter the GitHub repository URL:", placeholder="[https://github.com/user/repository.git](https://github.com/user/repository.git)")
else:
    source_input = st.text_input("Enter the full local path to your project:", placeholder="C:\\Users\\YourUser\\path\\to\\project")

analyze_button = st.button("Analyze Project")

# --- Backend Logic ---
if analyze_button:
    if not source_input:
        st.error("Please enter a source URL or path.")
    else:
        ANALYSIS_OUTPUT_DIR = "./project_analysis"

        with st.spinner(f"Analyzing '{source_input}'... This may take a minute or two for large projects."):
            try:
                # Force the subprocess to run in UTF-8 mode to handle special characters
                command = [
                    "python",
                    "-X", "utf8",
                    "agent.py",
                    source_input,
                    'github' if source_type == 'GitHub URL' else 'local',
                    "-o", ANALYSIS_OUTPUT_DIR
                ]

                result = subprocess.run(
                    command,
                    capture_output=True,
                    text=True,
                    check=True,
                    encoding='utf-8'
                )

                st.success("Analysis complete!")
                
                readme_path = os.path.join(ANALYSIS_OUTPUT_DIR, "README.md")
                report_path = os.path.join(ANALYSIS_OUTPUT_DIR, "REPORT.md")

                readme_content = ""
                if os.path.exists(readme_path):
                    with open(readme_path, "r", encoding="utf-8") as f:
                        readme_content = f.read()

                report_content = ""
                if os.path.exists(report_path):
                    with open(report_path, "r", encoding="utf-8") as f:
                        report_content = f.read()

                col1, col2 = st.columns(2)

                with col1:
                    st.header("Project Overview (README)")
                    st.markdown(readme_content, unsafe_allow_html=True)

                with col2:
                    st.header("Technical Report")
                    st.markdown(report_content, unsafe_allow_html=True)

            except subprocess.CalledProcessError as e:
                st.error("The analysis failed. See the error details from the agent below:")
                st.code(e.stdout, language='bash')
                st.code(e.stderr, language='bash')
            except Exception as e:
                st.error(f"An unexpected error occurred while running the app: {str(e)}")