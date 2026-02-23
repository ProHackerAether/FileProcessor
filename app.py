import streamlit as st
import google.generativeai as genai
import os
import shutil
import zipfile
import tempfile
import subprocess
import re
from datetime import datetime

# --- Completely Rewritten Precoded Systems (Strict & Modern Syntax) ---
PRECODED_SYSTEMS = [
    # Web Scraping
    {"name": "Web Scraper: Download Images", "prompt": "Scrape URL: [INSERT URL HERE]. Use `requests` and `BeautifulSoup`. Find all <img> tags, extract the 'src', download the images, and save them directly to output_dir. Ignore SVGs."},
    {"name": "Web Scraper: Download PDFs", "prompt": "Scrape URL: [INSERT URL HERE]. Use `requests` and `BeautifulSoup`. Find all <a> tags where 'href' ends in '.pdf', download them, and save them to output_dir."},
    {"name": "Web Scraper: Download Images & PDFs", "prompt": "Scrape URL: [INSERT URL HERE]. Use `requests` and `BeautifulSoup`. Download all valid images (jpg, png) and PDFs found on the page and save them to output_dir."},
    
    # PDF Tools 
    {"name": "PDF: Merge", "prompt": "Use `pypdf.PdfWriter`. Iterate through all PDFs in input_dir alphabetically. Append them to the writer. Finally, write the output to a single 'merged.pdf' in output_dir using `with open(..., 'wb') as f:` to prevent corruption."},
    {"name": "PDF: Split into Single Pages", "prompt": "Use `pypdf.PdfReader` and `pypdf.PdfWriter`. For every PDF in input_dir, iterate through its pages. Save each page as a separate PDF in output_dir named 'original_filename_page_X.pdf'."},
    {"name": "PDF: Extract Specific Pages", "prompt": "Extract pages [INSERT PAGE NUMBERS (0-indexed), e.g., 0, 2, 4] from the PDFs in input_dir. Use `pypdf.PdfReader` and `pypdf.PdfWriter` to save the extracted pages as 'extracted.pdf' in output_dir."},
    {"name": "PDF: Remove Pages", "prompt": "Remove pages [INSERT PAGE NUMBERS (0-indexed), e.g., 1, 3] from the PDFs in input_dir. Use `pypdf.PdfReader` and `pypdf.PdfWriter` to save the remaining pages to output_dir."},
    {"name": "PDF: Compress", "prompt": "Use `fitz` (PyMuPDF). Open each PDF in input_dir, and save it to output_dir using `doc.save(output_path, garbage=4, deflate=True)`. Close the doc."},
    {"name": "PDF: PDF to JPG", "prompt": "Use `pdf2image.convert_from_path`. Convert each PDF in input_dir to images. Save each image to output_dir as 'filename_page_X.jpg'."},
    {"name": "PDF: JPG to PDF", "prompt": "Use `PIL.Image`. Open all JPGs in input_dir, convert them to 'RGB'. Save them as a single 'merged_images.pdf' in output_dir using `first_image.save(..., save_all=True, append_images=[rest_of_images])`."},
    {"name": "PDF: PDF to Word", "prompt": "Use `pdf2docx.Converter`. Convert each PDF in input_dir to a .docx file and save it in output_dir."},
    {"name": "PDF: Word to PDF", "prompt": "Use `docx2pdf.convert`. Convert each .docx file in input_dir to a .pdf file and save it in output_dir."},
    {"name": "PDF: PDF to Excel", "prompt": "Use `pdfplumber.open()`. Extract tables from the PDF in input_dir. Convert the tables to a pandas DataFrame and save as 'extracted_tables.xlsx' in output_dir using `df.to_excel()`."},
    {"name": "PDF: Rotate Pages", "prompt": "Use `pypdf.PdfReader` and `pypdf.PdfWriter`. Rotate every page of the PDFs in input_dir by 90 degrees clockwise (`page.rotate(90)`). Save to output_dir."},
    {"name": "PDF: Add Watermark", "prompt": "Use `reportlab` to create a temporary PDF with the text 'CONFIDENTIAL'. Then use `pypdf.PdfWriter` to merge this watermark page onto every page of the PDFs in input_dir. Save to output_dir."},
    {"name": "PDF: Protect (Encrypt)", "prompt": "Use `pypdf.PdfWriter`. Read the PDF, append pages to the writer, call `writer.encrypt('[INSERT PASSWORD]')`, and save it to output_dir."},
    {"name": "PDF: Unlock (Decrypt)", "prompt": "Use `pypdf.PdfReader`. Call `reader.decrypt('[INSERT PASSWORD]')`. Use `PdfWriter` to save the decrypted file to output_dir."},

    # Image Tasks
    {"name": "Image: Convert PNG to JPG", "prompt": "Use `PIL.Image`. Open all PNGs in input_dir, convert to 'RGB', and save as JPGs in output_dir."},
    {"name": "Image: Resize (50%)", "prompt": "Use `PIL.Image`. Open all images, calculate 50% width and height, use `img.resize()`, and save to output_dir."},
    {"name": "Image: Grayscale", "prompt": "Use `PIL.Image`. Open all images, convert using `img.convert('L')`, and save to output_dir."},
    {"name": "Image: Remove Background", "prompt": "Use `rembg.remove`. Read each image in input_dir as bytes, pass through `remove()`, and write bytes to output_dir as PNG."},
    {"name": "Image: Create Thumbnail Grid", "prompt": "Use `PIL.Image`. Create a blank canvas, paste all images from input_dir into a grid layout, and save as 'grid.jpg' in output_dir."},
    
    # Video Tasks
    {"name": "Video: Extract Audio", "prompt": "Use `from moviepy.editor import VideoFileClip`. Load the MP4 from input_dir, extract audio, and use `audio.write_audiofile()` to save as MP3 in output_dir."},
    {"name": "Video: Create GIF", "prompt": "Use `from moviepy.editor import VideoFileClip`. Load the video, use `clip.subclip(0, 5)`, and save using `write_gif()` to output_dir."},
    {"name": "Video: Extract Frames (1 fps)", "prompt": "Use `cv2` (OpenCV). Read the video from input_dir, calculate the frame rate, and save 1 frame per second as a JPG to output_dir."},
    
    # Audio Tasks
    {"name": "Audio: Convert to WAV", "prompt": "Use `from pydub import AudioSegment`. Load MP3/M4A from input_dir, and export as WAV to output_dir."},
    {"name": "Audio: Combine Files", "prompt": "Use `from pydub import AudioSegment`. Concatenate all audio files in input_dir using the `+` operator, and export as 'combined.mp3' to output_dir."},
    
    # Document/File Tasks
    {"name": "File: Batch Rename with Date", "prompt": "Use `os` and `shutil.copy()`. Copy all files from input_dir to output_dir, prepending today's date (YYYY-MM-DD) to the filename."},
    {"name": "File: CSV to Excel", "prompt": "Use `pandas.read_csv()`. Read the CSV from input_dir and save using `to_excel()` to output_dir."},
    {"name": "File: Excel to CSV", "prompt": "Use `pandas.read_excel()`. Read the Excel file from input_dir and save using `to_csv(index=False)` to output_dir."},
    {"name": "File: Zip All Contents", "prompt": "Use `zipfile.ZipFile`. Zip all contents of input_dir and save the resulting '.zip' file directly inside output_dir."},
    {"name": "File: Unzip and Flatten", "prompt": "Use `zipfile.ZipFile`. Extract all files from the zip in input_dir, ignoring folder structures, and save flat files directly to output_dir."}
]

# --- State Management ---
if "my_systems" not in st.session_state:
    st.session_state.my_systems = []
if "prompt_input" not in st.session_state:
    st.session_state.prompt_input = ""
if "uploader_key" not in st.session_state:
    st.session_state.uploader_key = 0
if "api_key_cache" not in st.session_state:
    # Attempt to load from Streamlit Secrets first; fallback to empty string
    st.session_state.api_key_cache = st.secrets.get("GEMINI_API_KEY", "")

def load_precoded():
    selected = st.session_state.sys_selector
    if selected != "-- Custom (Type your own) --":
        prompt_val = next(s["prompt"] for s in PRECODED_SYSTEMS if s["name"] == selected)
        st.session_state.prompt_input = prompt_val
    else:
        st.session_state.prompt_input = ""

def load_my_system(prompt_val):
    st.session_state.prompt_input = prompt_val

# --- Helpers ---
def extract_python_code(text):
    match = re.search(r'```python\n(.*?)\n```', text, re.DOTALL)
    if match:
        return match.group(1)
    return text

def zip_directory(folder_path, zip_path):
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, _, files in os.walk(folder_path):
            for file in files:
                file_path = os.path.join(root, file)
                zipf.write(file_path, os.path.relpath(file_path, folder_path))

# --- MOBILE UI SETUP ---
st.set_page_config(page_title="Universal File Processor", layout="centered", initial_sidebar_state="collapsed")

st.sidebar.title("Navigation")
page = st.sidebar.radio("Menu", ["Home", "My Systems"])

st.sidebar.divider()
st.sidebar.header("Settings")

# --- API KEY HANDLING ---
api_key_input = st.sidebar.text_input(
    "Gemini API Key", 
    value=st.session_state.api_key_cache, 
    type="password",
    placeholder="Enter once per session..."
)

# Update cache if user types a new key
if api_key_input:
    st.session_state.api_key_cache = api_key_input

# Assign the cached key for processing
api_key = st.session_state.api_key_cache

# --- Page: Home ---
if page == "Home":
    st.title("📱 File Processor")
    
    selected_sys = st.selectbox(
        "Select Task", 
        ["-- Custom (Type your own) --"] + [s["name"] for s in PRECODED_SYSTEMS],
        key="sys_selector",
        on_change=load_precoded
    )

    user_prompt = st.text_area(
        "Requirements", 
        key="prompt_input",
        placeholder="Type custom requirements...",
        height=100
    )
    
    if selected_sys == "-- Custom (Type your own) --":
        custom_sys_name = st.text_input("Save System As:", value="My Custom System")

    st.write("### Upload Files")
    upload_mode = st.radio("Mode:", ["Files", "Folder"], horizontal=True)

    if upload_mode == "Files":
        uploaded_files = st.file_uploader(
            "Tap to select files", 
            accept_multiple_files=True,
            key=f"uploader_multi_{st.session_state.uploader_key}"
        )
    else:
        uploaded_files = st.file_uploader(
            "Tap to select folder", 
            accept_multiple_files="directory",
            key=f"uploader_dir_{st.session_state.uploader_key}"
        )

    # --- MOBILE BUTTON LAYOUT ---
    col1, col2 = st.columns(2)
    with col1:
        process_clicked = st.button("▶️ Process", type="primary", use_container_width=True)
    with col2:
        if uploaded_files:
            if st.button("🗑️ Clear", use_container_width=True):
                st.session_state.uploader_key += 1
                st.rerun()

    if process_clicked:
        if not api_key:
            st.error("Please enter your Gemini API Key in the sidebar.")
            st.stop()
        
        if not uploaded_files and "http" not in user_prompt:
            st.error("Please upload files or provide a URL in the requirements.")
            st.stop()
            
        if uploaded_files and len(uploaded_files) > 100:
            st.warning(f"You uploaded {len(uploaded_files)} files. Processing is capped at the first 100 files for stability.")
            uploaded_files = uploaded_files[:100]

        with st.spinner("Writing and executing code..."):
            with tempfile.TemporaryDirectory() as temp_dir:
                input_dir = os.path.join(temp_dir, "input")
                output_dir = os.path.join(temp_dir, "output")
                os.makedirs(input_dir)
                os.makedirs(output_dir)

                uploaded_filenames = []
                if uploaded_files:
                    for f in uploaded_files:
                        file_path = os.path.join(input_dir, f.name)
                        os.makedirs(os.path.dirname(file_path), exist_ok=True)
                        with open(file_path, "wb") as f_out:
                            f_out.write(f.getbuffer())
                        uploaded_filenames.append(f.name)

                genai.configure(api_key=api_key)
                model = genai.GenerativeModel('gemini-3-flash-preview')

                system_instruction = f"""
                You are an expert Python developer handling local file operations. 
                Write a complete, executable Python script to process files based on the user's request.
                
                CRITICAL ENVIRONMENT VARIABLES:
                - Input Directory: r"{input_dir}"
                - Output Directory: r"{output_dir}"
                - Files currently available in Input Directory: {uploaded_filenames}
                
                EXECUTION RULES:
                1. You must read files strictly from the Input Directory.
                2. You must save ALL processed files strictly to the Output Directory. 
                3. Do not use generic placeholders like 'input.pdf'. Use `os.listdir()` to dynamically read the files provided.
                4. For PDF tasks, prefer `pypdf`, `fitz` (PyMuPDF), or `pdfplumber`. DO NOT use the deprecated `PyPDF2`.
                5. Always close files cleanly after writing.
                
                Output ONLY valid Python code starting with imports. Do not include markdown formatting (no ```python).
                """

                try:
                    response = model.generate_content([system_instruction, "User Request: " + user_prompt])
                    generated_code = extract_python_code(response.text)
                    
                    script_path = os.path.join(temp_dir, "process_script.py")
                    with open(script_path, "w", encoding="utf-8") as script_file:
                        script_file.write(generated_code)

                    result = subprocess.run(["python", script_path], capture_output=True, text=True)
                    
                    if result.returncode != 0:
                        st.error("Execution Error. The AI generated invalid code or a library is missing.")
                        st.code(result.stderr, language="bash")
                        with st.expander("View Failed Python Code"):
                            st.code(generated_code, language="python")
                        st.stop()

                    output_files = os.listdir(output_dir)
                    if not output_files:
                        st.warning("The script executed successfully, but no files were saved to the output directory.")
                        st.code(result.stdout, language="bash")
                        with st.expander("View Generated Code"):
                            st.code(generated_code, language="python")
                        st.stop()

                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    zip_filename = f"processed_files_{timestamp}.zip"
                    zip_path = os.path.join(temp_dir, zip_filename)
                    
                    zip_directory(output_dir, zip_path)

                    with open(zip_path, "rb") as fp:
                        zip_data = fp.read()
                    
                    if selected_sys == "-- Custom (Type your own) --":
                        st.session_state.my_systems.append({
                            "name": custom_sys_name,
                            "prompt": user_prompt,
                            "code": generated_code
                        })
                        st.success("Processing complete! System saved.")
                    else:
                        st.success("Processing complete!")
                        
                    st.download_button(
                        label=f"⬇️ Download {zip_filename}",
                        data=zip_data,
                        file_name=zip_filename,
                        mime="application/zip",
                        type="primary",
                        use_container_width=True
                    )
                    
                    with st.expander("View Generated Code"):
                        st.code(generated_code, language="python")

                except Exception as e:
                    st.error(f"An API or System error occurred: {str(e)}")

# --- Page: My Systems ---
elif page == "My Systems":
    st.title("My Saved Systems")
    st.write("View and reload custom processing scripts.")
    
    if not st.session_state.my_systems:
        st.info("No custom systems saved yet. Run a custom prompt on the Home page to save it here!")
    else:
        for idx, sys in enumerate(st.session_state.my_systems):
            with st.expander(f"{idx+1}. {sys['name']}"):
                st.write("**Prompt:**", sys["prompt"])
                st.code(sys["code"], language="python")
                if st.button("Load into Home", key=f"load_{idx}", on_click=load_my_system, args=(sys["prompt"],), use_container_width=True):
                    st.success("Loaded! Navigate back to 'Home' to process new files.")