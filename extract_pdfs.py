import os
import zipfile
import shutil
from pathlib import Path

def extract_pdfs_from_zips():
    """Extract all PDF files from ZIP archives and move them to pdf_files folder"""
    
    source_folder = "Реестр ГТД 09 (01-29.09)"
    target_folder = "pdf_files"
    
    # Create target folder if it doesn't exist
    os.makedirs(target_folder, exist_ok=True)

    # If PDFs already exist in target folder, skip extraction
    existing_pdfs = [p for p in Path(target_folder).glob("*.pdf")]
    if existing_pdfs:
        print(f"Found {len(existing_pdfs)} PDF(s) in '{target_folder}'. Skipping ZIP extraction.")
        return True
    
    if not os.path.exists(source_folder):
        print(f"Source folder '{source_folder}' not found!")
        return False
    
    extracted_count = 0
    
    # Find all ZIP files in the source folder
    for zip_file in Path(source_folder).glob("*.zip"):
        print(f"Processing: {zip_file.name}")
        
        try:
            with zipfile.ZipFile(zip_file, 'r') as zip_ref:
                # Extract all PDF files from the ZIP
                for file_info in zip_ref.filelist:
                    if file_info.filename.lower().endswith('.pdf'):
                        # Extract to a temporary location first
                        zip_ref.extract(file_info, "temp_extract")
                        
                        # Move to pdf_files folder with a unique name
                        source_path = os.path.join("temp_extract", file_info.filename)
                        filename = os.path.basename(file_info.filename)
                        
                        # If file already exists, add a number suffix
                        counter = 1
                        base_name, ext = os.path.splitext(filename)
                        target_path = os.path.join(target_folder, filename)
                        
                        while os.path.exists(target_path):
                            target_path = os.path.join(target_folder, f"{base_name}_{counter}{ext}")
                            counter += 1
                        
                        shutil.move(source_path, target_path)
                        print(f"  Extracted: {os.path.basename(target_path)}")
                        extracted_count += 1
                        
        except Exception as e:
            print(f"Error processing {zip_file.name}: {e}")
    
    # Clean up temporary extraction folder
    if os.path.exists("temp_extract"):
        shutil.rmtree("temp_extract")
    
    print(f"\nExtraction complete! {extracted_count} PDF files moved to '{target_folder}' folder.")
    return extracted_count > 0

if __name__ == "__main__":
    extract_pdfs_from_zips()
