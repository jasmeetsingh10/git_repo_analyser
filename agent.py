import os
import argparse
import shutil
import time
import json
import re
from git import Repo, exc

from ai_connector import generate_project_summary, get_library_descriptions_batch, infer_system_requirements

# Helper functions (handle_remove_readonly, robust_rmtree, get_file_tree) remain the same
def handle_remove_readonly(func, path, exc_info):
    import stat
    if not os.access(path, os.W_OK):
        os.chmod(path, stat.S_IWUSR)
        func(path)
    else:
        raise

def robust_rmtree(path, max_retries=5, delay_s=0.5):
    for i in range(max_retries):
        try:
            shutil.rmtree(path, onerror=handle_remove_readonly)
            return
        except OSError as e:
            print(f"   [Warning] Cleanup failed on attempt {i+1}/{max_retries}: {e}. Retrying...")
            time.sleep(delay_s)
    print(f"   [Error] Could not remove directory {path} after {max_retries} attempts.")

def get_file_tree(path):
    tree_str = ""
    for root, dirs, files in os.walk(path):
        if '.git' in dirs: dirs.remove('.git')
        level = root.replace(path, '').count(os.sep)
        indent = ' ' * 4 * (level)
        tree_str += f"{indent}{os.path.basename(root)}/\n"
        sub_indent = ' ' * 4 * (level + 1)
        for f in files:
            tree_str += f"{sub_indent}{f}\n"
    return tree_str

# --- ANALYSIS FUNCTIONS ---

def find_requirements_files(path):
    # This function remains the same
    requirements = {}
    for root, dirs, files in os.walk(path):
        if 'requirements.txt' in files and 'python' not in requirements:
            req_py_path = os.path.join(root, 'requirements.txt')
            with open(req_py_path, 'r', encoding='utf-8') as f:
                content = f.read()
                libs = [line.split('==')[0].split('>')[0].split('<')[0].strip() for line in content.splitlines() if line.strip() and not line.startswith('#')]
                requirements['python'] = {'libs': libs}
        if 'package.json' in files and 'javascript' not in requirements:
            req_js_path = os.path.join(root, 'package.json')
            with open(req_js_path, 'r', encoding='utf-8') as f:
                try:
                    data = json.load(f)
                    deps = data.get('dependencies', {})
                    dev_deps = data.get('devDependencies', {})
                    requirements['javascript'] = {'libs': list(deps.keys()) + list(dev_deps.keys())}
                except json.JSONDecodeError:
                    continue
    return requirements

def find_gradle_dependencies(path):
    # This function remains the same
    dependencies = set()
    gradle_pattern = re.compile(r'(?:implementation|api|testImplementation|androidTestImplementation)[\s(][\'"]([a-zA-Z0-9.\-_:]+)[\'"]\)?')
    for root, dirs, files in os.walk(path):
        if '.git' in dirs: dirs.remove('.git')
        for file in files:
            if file.endswith(('build.gradle', 'build.gradle.kts')):
                try:
                    with open(os.path.join(root, file), 'r', encoding='utf-8') as f:
                        for match in gradle_pattern.finditer(f.read()):
                            dependencies.add(match.group(1))
                except Exception:
                    continue
    if dependencies:
        return {'java/kotlin (gradle)': {'libs': sorted(list(dependencies))}}
    return {}

# --- NEW FUNCTION TO GATHER CONTEXT FOR THE AI FALLBACK ---
def get_source_code_snippets(path, max_files=7, lines_per_file=30):
    """Gathers snippets from the top of various source code files for AI analysis."""
    snippets = []
    files_sampled = 0
    source_extensions = ('.py', '.js', '.ts', '.java', '.kt', '.go', '.rs', '.php', '.rb')
    for root, dirs, files in os.walk(path):
        if '.git' in dirs: dirs.remove('.git')
        if files_sampled >= max_files: break
        for file in files:
            if file.endswith(source_extensions):
                try:
                    file_path = os.path.join(root, file)
                    with open(file_path, 'r', encoding='utf-8') as f:
                        header = [next(f) for _ in range(lines_per_file)]
                    snippets.append(f"--- Content of {file} ---\n{''.join(header)}\n")
                    files_sampled += 1
                    if files_sampled >= max_files: break
                except (IOError, StopIteration, UnicodeDecodeError):
                    continue
    return "\n".join(snippets)

def find_api_endpoints(path):
    # This function remains the same
    endpoints = set()
    url_pattern = re.compile(r'https?://[^\s\'"]+')
    for root, dirs, files in os.walk(path):
        if '.git' in dirs: dirs.remove('.git')
        for file in files:
            if file.endswith(('.py', '.js', '.java', '.ts', '.go', '.json', '.yml', '.xml')):
                try:
                    with open(os.path.join(root, file), 'r', encoding='utf-8') as f:
                        for match in url_pattern.finditer(f.read()):
                            url = match.group(0)
                            if any(x in url for x in ['schema.org', 'w3.org', 'xml.org', 'apache.org']):
                                continue
                            endpoints.add(url)
                except Exception:
                    continue
    return sorted(list(endpoints))

def get_important_file_contents(path):
    # This function remains the same
    important_files = [ "README.md", "pom.xml", "package.json", "requirements.txt", "build.gradle", "settings.gradle", "MainActivity.java", "index.html", "main.py", "build.gradle.kts" ]
    content_str = ""
    for root, dirs, files in os.walk(path):
        if '.git' in dirs: dirs.remove('.git')
        for file in files:
            if file in important_files:
                try:
                    with open(os.path.join(root, file), 'r', encoding='utf-8') as f:
                        content_str += f"--- Content of {file} ---\n{f.read()}\n\n"
                except Exception:
                    pass
    return content_str

# --- Documentation Generators ---

def generate_readme(project_name, ai_summary_data, requirements, file_tree, output_dir):
    # This function remains the same
    readme_path = os.path.join(output_dir, "README.md")
    with open(readme_path, 'w', encoding='utf-8') as f:
        f.write(f"# {ai_summary_data.get('title', project_name.capitalize())} - Project Overview\n\n")
        f.write("This document was automatically generated by the AutoDoc Pro AI agent.\n\n")
        f.write("## 1. Project Summary\n\n")
        f.write(f"{ai_summary_data.get('summary', 'Summary not available.')}\n\n")
        f.write("## 2. Key Features\n\n")
        features = ai_summary_data.get('features', [])
        if features:
            for feature in features:
                f.write(f"- {feature}\n")
        else: f.write("No key features were identified.\n")
        f.write("\n")
        f.write("## 3. System Requirements\n\n")
        if requirements:
            for lang, data in requirements.items():
                f.write(f"### {lang.replace('(gradle)', '').strip().capitalize()}")
                if '(AI-Inferred)' in lang:
                    f.write(" (AI-Inferred from source code)\n")
                elif '(gradle)' in lang:
                    f.write(" (Detected from Gradle file)\n")
                else:
                    f.write(" Dependencies\n")

                if data.get('libs'):
                    f.write("```\n")
                    for lib in data['libs']:
                        f.write(f"- {lib}\n")
                    f.write("```\n")
        else:
            f.write("Could not determine system requirements from project files.\n\n")
        f.write("## 4. File and Folder Structure\n\n")
        f.write("```\n")
        f.write(file_tree)
        f.write("```\n\n")
    print(f"[OK] Successfully generated project README: {readme_path}")

def generate_report(requirements, api_endpoints, output_dir):
    # This function remains the same
    report_path = os.path.join(output_dir, "REPORT.md")
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write("# Technical Analysis Report\n\n")
        f.write("## 1. Tools and Libraries Used\n\n")
        if requirements:
            all_libs, lang_map = [], {}
            for lang, data in requirements.items():
                libs = data.get('libs', [])
                all_libs.extend(libs)
                lang_name = lang.split(' ')[0]
                for lib in libs:
                    lang_map[lib] = lang_name

            if all_libs:
                print(f"  -> Getting AI descriptions for {len(all_libs)} libraries...")
                descriptions = get_library_descriptions_batch(all_libs, "software")
                f.write("| Library Name | Language | Primary Use & Problem Solved |\n")
                f.write("|--------------|----------|------------------------------|\n")
                for lib, desc in descriptions.items():
                    f.write(f"| `{lib}` | {lang_map.get(lib, 'N/A').capitalize()} | {desc} |\n")
                f.write("\n")
        else:
            f.write("No dependencies were found to analyze.\n\n")
        f.write("## 2. Detected API Usage\n\n")
        if api_endpoints:
            f.write("The following potential API endpoints were found in the source code:\n\n```\n")
            for endpoint in api_endpoints:
                f.write(f"- {endpoint}\n")
            f.write("```\n")
        else:
            f.write("No direct API endpoints were found in the source code.\n")
    print(f"[OK] Successfully generated technical REPORT: {report_path}")

# --- Main Controller ---
def main():
    parser = argparse.ArgumentParser(description="AutoDoc Pro: An AI-powered project analyst.")
    parser.add_argument("source", help="Path to the local project directory OR a public Git repository URL.")
    parser.add_argument("source_type", choices=['github', 'local'], help="The type of the source ('github' or 'local').")
    parser.add_argument("-o", "--output_dir", default="./project_analysis", help="The directory to save the generated files.")
    args = parser.parse_args()

    source_path = args.source
    # ... (Cloning logic remains the same)
    temp_dir = "./temp_repo_for_analysis"
    repo = None
    if args.source_type == 'github':
        project_name = args.source.split('/')[-1].replace('.git', '')
        print(f"Cloning repository '{project_name}' from: {args.source}")
        try:
            if os.path.exists(temp_dir): robust_rmtree(temp_dir)
            repo = Repo.clone_from(args.source, temp_dir)
            source_path = temp_dir
        except exc.GitCommandError as e:
            print(f"Error: Could not clone repository. Details: {e}"); return
    else:
        project_name = os.path.basename(source_path)
        if not os.path.isdir(source_path):
            print(f"Error: The path '{source_path}' is not a valid directory."); return

    print("\n--- Starting Project Analysis ---")
    print("  -> Building file tree...")
    file_tree = get_file_tree(source_path)
    
    # --- REWRITTEN WORKFLOW FOR DEPENDENCY DETECTION ---
    print("  -> Analyzing dependencies...")
    requirements = {}
    requirements.update(find_requirements_files(source_path))
    requirements.update(find_gradle_dependencies(source_path))
    
    # AI-powered fallback if no specific files were found
    if not requirements:
        print("     No standard dependency files found. Analyzing source code with AI...")
        code_snippets = get_source_code_snippets(source_path)
        if code_snippets:
            inferred_req_data = infer_system_requirements(code_snippets)
            if inferred_req_data and inferred_req_data.get('dependencies'):
                lang_key = f"{inferred_req_data.get('language', 'Inferred')} (AI-Inferred)"
                requirements[lang_key] = {'libs': inferred_req_data.get('dependencies')}
        else:
            print("     Could not find source code files to analyze with AI.")
            
    if requirements:
        for lang, data in requirements.items():
            print(f"     Found {len(data.get('libs', []))} dependencies for: {lang}")
    else:
        print("     No dependencies found.")
    
    print("  -> Reading important files for general context...")
    context_content = get_important_file_contents(source_path)
    print("  -> Generating AI project summary...")
    ai_summary = generate_project_summary(context_content, file_tree)
    print("  -> Scanning code for API endpoints...")
    api_endpoints = find_api_endpoints(source_path)
    if api_endpoints:
        print(f"     Found {len(api_endpoints)} potential API endpoints.")
    else:
        print("     No API endpoints found.")
    
    print("\n--- Analysis Complete. Generating Files ---")
    if not os.path.exists(args.output_dir): os.makedirs(args.output_dir)
    generate_readme(project_name, ai_summary, requirements, file_tree, args.output_dir)
    generate_report(requirements, api_endpoints, args.output_dir)

    if repo: repo.close()
    if os.path.exists(temp_dir): robust_rmtree(temp_dir)
    print("\nTemporary repository cleaned up.")

if __name__ == "__main__":
    main()