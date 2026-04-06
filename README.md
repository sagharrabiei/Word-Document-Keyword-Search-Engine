# Word Document Keyword Search Engine

A desktop application for **extracting, indexing, and searching keywords from Word (.docx) documents** with an intuitive GUI and fast database-backed search.

---

## Overview

This project is a **Python-based desktop tool** that allows users to:

- Extract keywords from Word documents automatically  
- Store and index them in a local database  
- Perform **fast, partial keyword search**  
- Search both **keywords and structured sample codes**  
- Manage and browse documents through a user-friendly interface  

The application is designed for **efficient document analysis**, especially for Persian (Farsi) text with advanced normalization.

---

## Features

### File Management
- Import multiple '.docx' files
- Prevent duplicate file entries
- Open files directly from the app
- Delete files from the database (without deleting original files)

---

### Advanced Search
- Partial keyword matching  
- Combined search:
  - Keywords  
  - Sample codes  
- Real-time search support  
- Displays:
  - Matching keywords  
  - Match count  
  - Sample codes  

---

### Smart Text Processing
- Regex-based keyword extraction  
- Supports multiple formats:
  - Persian: *کلمات کلیدی، واژه‌های کلیدی*  
  - English: *Keywords*  
- Persian text normalization:
  - Handles different forms of writing characters
  - Removes half-spaces and formatting inconsistencies  

---

### Database System
- SQLite-based storage  
- Optimized with indexing for fast search  
- Stores:
  - File metadata  
  - Keywords  
  - Sample codes  

---

### GUI Interface
- Built with 'tkinter' and 'SQLite'
- Responsive layout  
- Table view with sorting and scrolling  
- Context menu actions (right-click):
  - Open file  
  - View keywords  
  - Copy file path  

---

## Architecture

project/
│
├── main.py # Entry point
├── gui.py # User interface (Tkinter)
├── database.py # Database management (SQLite)
├── word_parser.py # Word file parsing & keyword extraction


## How It Works

1. The user selects one or more Word (`.docx`) files  
2. The application extracts:
   - Keywords  
   - Sample codes  
3. Extracted data is stored in a local SQLite database  
4. The user can then:
   - Search keywords  
   - Filter results  
   - Open files directly from the interface  

---

## Example Use Cases

- Academic research (keyword extraction)  
- Document classification  
- Knowledge base creation  
- Searching large collections of reports  

---

## Technologies Used

- Python  
- Tkinter (GUI)  
- SQLite (Database)  
- python-docx (Word processing)  
- Regular Expressions (Regex for text parsing)  

---

## Key Highlights (Resume-Friendly)

- Designed and developed a **desktop search engine for Word documents**  
- Implemented **custom keyword extraction using regular expressions**  
- Built a **normalized Persian text processing pipeline**  
- Developed an **SQLite-based indexed search system** for fast querying  
- Created a full-featured **GUI application with file management capabilities**  

---

