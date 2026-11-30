# FOREN-SCAN — Image OSINT Platform

**An Image Intelligence and Analysis Platform for Digital Investigation and Cybersecurity.**

FOREN-SCAN is a web-based Image OSINT platform developed using Python and Flask. It helps analyze digital images, extract metadata, identify potentially suspicious visual content, and generate structured investigation reports.

The platform combines API-powered image intelligence with local image metadata analysis to support digital investigation and cybersecurity research.

## Key Features

### 1. Image Content Moderation
- Nudity and suggestive content detection
- Weapons and violence detection
- Drugs, alcohol, and tobacco detection
- Gore and self-harm content detection
- Hate symbols and offensive content detection
- QR code and URL moderation

### 2. AI Image Detection
- AI-generated image detection
- Deepfake detection
- Model-based confidence scores

### 3. People and Identity Analysis
- Face detection and analysis
- Age-group estimation
- People counting
- Face presence analysis

### 4. Image Analysis
- Image classification
- Image quality assessment
- Brightness and contrast analysis
- Sharpness analysis
- Color analysis
- OCR (Optical Character Recognition)

### 5. EXIF Metadata Analysis
- Camera and device information
- Image date and time
- GPS coordinates (when available)
- Editing software information
- Image properties and technical details
- Image hash generation
- Raw EXIF metadata extraction

### 6. Investigation and Reporting
- User authentication and registration
- Interactive dashboard
- Scan history management
- User profile management
- Admin panel
- PDF report generation
- SQLite database integration

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web framework |
| SQLite | Database management |
| HTML5 | Frontend structure |
| CSS3 | User interface design |
| JavaScript | Frontend functionality |
| Sightengine API | Image intelligence and moderation |
| Pillow | Image processing and EXIF extraction |
| Requests | API communication |
| ReportLab | PDF report generation |
| Python-dotenv | Environment configuration |

## Project Structure

```text
FOREN-SCAN/
│
├── backend/
│   ├── services/
│   │   ├── ai_detection.py
│   │   ├── exif_metadata.py
│   │   ├── image_analysis.py
│   │   ├── moderation.py
│   │   ├── people.py
│   │   └── base.py
│   │
│   ├── admin.py
│   ├── auth.py
│   ├── config.py
│   ├── dashboard.py
│   ├── db.py
│   ├── exports.py
│   ├── history.py
│   ├── scan_api.py
│   └── security.py
│
├── static/
│   ├── css/
│   └── js/
│
├── templates/
│   ├── admin/
│   └── partials/
│
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
└── run.bat
```

## Installation and Setup

### Prerequisites

- Python 3.10 or above
- Git
- Internet connection
- Sightengine API credentials

### Step 1: Clone the Repository

```bash
git clone https://github.com/Destroyer361/FOREN-SCAN.git
```

### Step 2: Navigate to the Project Directory

```bash
cd FOREN-SCAN
```

### Step 3: Create a Virtual Environment

```bash
python -m venv venv
```

### Step 4: Activate the Virtual Environment

**Windows PowerShell:**

```powershell
.\venv\Scripts\Activate.ps1
```

### Step 5: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 6: Configure Environment Variables

Create a `.env` file in the project root directory using `.env.example` as a reference.

Add your Sightengine API credentials:

```env
SIGHTENGINE_API_USER=your_api_user
SIGHTENGINE_API_SECRET=your_api_secret
MAX_UPLOAD_MB=12
```

**Important:** Never upload your actual `.env` file or API credentials to GitHub.

### Step 7: Run the Application

```bash
python app.py
```

Alternatively, Windows users can run:

```bash
run.bat
```

### Step 8: Open in Browser

```text
http://127.0.0.1:5000
```

Register an account to start using the platform.

## Security Considerations

- Keep API credentials private.
- Never upload `.env`, database files, or secret keys.
- Use authorized images for testing and analysis.
- Protect sensitive investigation data.
- Secure API credentials and rotate them if exposed.

## Limitations

- Some detection models may require a paid API subscription.
- API-based analysis requires an internet connection.
- EXIF metadata may be missing or modified.
- AI detection results are estimates, not conclusive proof.
- Investigation findings should be independently verified.

## Future Scope

- Advanced image manipulation detection
- Copy-move forgery detection
- Enhanced forensic image comparison
- Improved investigation reporting
- Additional image intelligence capabilities

## Project Information

| Detail | Information |
|---|---|
| Project Name | FOREN-SCAN |
| Project Type | Image OSINT Platform |
| Backend | Python and Flask |
| Database | SQLite |
| Repository | [GitHub - FOREN-SCAN](https://github.com/Destroyer361/FOREN-SCAN) |

---

**FOREN-SCAN** is an academic and technical project developed for image intelligence, digital investigation, and cybersecurity learning purposes.
