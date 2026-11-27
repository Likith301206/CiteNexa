# CiteNexa – Intelligent Research Reference and Citation Management System

A full-stack academic reference and citation management platform built using Python, Flask, and SQLite that helps students and researchers generate, organize, manage, import, and export academic references in multiple citation formats.

<p align="center">

<img src="https://img.shields.io/badge/Python-3.x-blue?style=for-the-badge&logo=python">

<img src="https://img.shields.io/badge/Flask-Web_Framework-black?style=for-the-badge&logo=flask">

<img src="https://img.shields.io/badge/SQLite-Database-003B57?style=for-the-badge&logo=sqlite">

<img src="https://img.shields.io/badge/HTML5-Frontend-E34F26?style=for-the-badge&logo=html5&logoColor=white">

<img src="https://img.shields.io/badge/CSS3-Styling-1572B6?style=for-the-badge&logo=css3">

<img src="https://img.shields.io/badge/JavaScript-ES6-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black">

</p>

<p align="center">

<a href="https://github.com/Likith301206">
<img src="https://img.shields.io/badge/GitHub-Profile-181717?style=for-the-badge&logo=github">
</a>

<a href="https://www.linkedin.com/in/likith30/">
<img src="https://img.shields.io/badge/LinkedIn-Profile-0A66C2?style=for-the-badge&logo=linkedin">
</a>

<a href="https://likiths.vercel.app/">
<img src="https://img.shields.io/badge/Portfolio-Website-8A2BE2?style=for-the-badge&logo=googlechrome&logoColor=white">
</a>

</p>

---

## 📖 Overview

CiteNexa is a full-stack web application designed to simplify academic referencing and citation management for students, researchers, and academic professionals.

The platform allows users to generate citations in popular academic formats, save and organize references, retrieve publication details using DOI lookup, and export their research libraries into different file formats.

Instead of manually formatting references or using multiple tools to organize research sources, CiteNexa provides a centralized workspace for managing academic references efficiently.

---

## ❓ Problem Statement

Students and researchers often face difficulties when managing academic references.

Common challenges include:

- Manually formatting citations.
- Following different citation style guidelines.
- Organizing large numbers of research references.
- Finding and retrieving publication details.
- Managing duplicate references.
- Importing and exporting references between applications.
- Maintaining references for different research projects.

Manual citation management can be time-consuming and may result in inconsistent formatting and errors.

---

## 💡 Solution

CiteNexa provides an integrated reference management platform that enables users to:

- Generate citations automatically.
- Support multiple academic citation styles.
- Save and organize research references.
- Search, filter, and manage saved references.
- Retrieve publication information through DOI lookup.
- Import references using BibTeX and RIS formats.
- Export references into PDF, DOCX, TXT, and BibTeX formats.
- Maintain separate libraries for individual user accounts.

The objective is to make academic referencing easier, faster, and more organized.

---

## ✨ Core Features

### 👤 User Authentication

- Secure user registration and login.
- Password hashing for account security.
- Login using username or email.
- Change password functionality.
- Personalized dashboard for every user.
- User-specific reference management.
- Session-based authentication.

---

### 📊 Dashboard

- Display total saved references.
- Track generated citations.
- View citation style statistics.
- View source type statistics.
- Display recently added references.
- Access important application modules.

---

### 📝 Citation Generator

- Generate academic citations automatically.
- Supports multiple citation styles:
  - IEEE
  - APA 7
  - MLA 9
- Generate citations using publication information.
- Save generated citations to the reference library.

---

### 📚 Reference Management

- Save academic references.
- View all saved references.
- Edit existing reference details.
- Delete individual references.
- Search references by keywords.
- Filter references by citation style.
- Organize references using favorites.
- Add notes to saved references.
- Prevent duplicate reference entries.

---

### 🔎 DOI Lookup

- Retrieve publication information using a DOI.
- Integrate with the Crossref API.
- Automatically populate available publication details.
- Reduce manual data entry.
- Simplify academic reference creation.

---

### 📥 Reference Import

- Import references using BibTeX files.
- Import references using RIS files.
- Automatically process imported reference information.
- Detect duplicate references.
- Display import success and skipped reference counts.

---

### 📤 Reference Export

Export your research library into multiple formats:

- PDF – Professionally formatted reference document.
- DOCX – Editable Microsoft Word document.
- TXT – Plain text reference file.
- BibTeX – Reference data for academic tools.

---

### ⚙️ Account Settings

- View registered account information.
- Change account password.
- Verify current password before updating.
- Validate new password requirements.
- Maintain account-specific settings.

---

## 🛠️ Tech Stack

### Backend
- Python
- Flask
- Flask-SQLAlchemy

### Frontend
- HTML5
- CSS3
- JavaScript
- Jinja2 Templates

### Database
- SQLite
- SQLAlchemy ORM

### Security
- Werkzeug Password Hashing
- Session Management
- User Authentication
- User-specific Data Access

### APIs and Integrations
- Crossref API for DOI-based publication lookup.

### File Processing and Export
- ReportLab – PDF generation.
- python-docx – Microsoft Word document generation.
- BibTeX and RIS parsing.

### Development Tools
- Visual Studio Code
- Git
- GitHub
- PowerShell

---

## 🏗️ System Workflow

```mermaid
flowchart TD

A([👤 User]) --> B[🔐 Register / Login]

B --> C[📊 Dashboard]

C --> D[📝 Citation Generator]
C --> E[📚 Reference Management]
C --> F[🔎 DOI Lookup]
C --> G[📥 Import References]
C --> H[📤 Export References]
C --> I[⚙️ Account Settings]

D --> J[(SQLite Database)]
E --> J
F --> K[Crossref API]
K --> D
G --> J
H --> J
I --> J

J --> L[📖 Organized Research Library]

L --> M([🎓 Academic Reference Management])
```

---

## 📂 Project Structure

```text
CiteNexa/
│
├── static/
│   └── css/
│       └── style.css
│
├── templates/
│   ├── index.html
│   ├── generate.html
│   ├── references.html
│   ├── settings.html
│   ├── login.html
│   └── register.html
│
├── app.py
├── requirements.txt
├── citenexa.db
└── README.md
```

*Note: The structure above represents the main application files. Additional templates, static assets, and local database files may be present in your working project.*

---

## 🗄️ Database Design

CiteNexa uses SQLite as its database to store user accounts and academic reference information.

### Main Database Tables

**1. User Management**

Stores user account information.

- User ID
- Username
- Email
- Password Hash
- Account Creation Date

**2. Reference Management**

Stores academic publication and citation details.

- Reference ID
- User ID
- Source Type
- Citation Style
- Author
- Title
- Publication Year
- Publisher
- DOI
- URL
- Journal
- Volume
- Issue
- Pages
- Notes
- Favorite Status
- Creation Date

### Database Relationships

- One user can manage multiple references.
- Each reference belongs to a specific user.
- User-specific queries maintain separate reference libraries.

---

## ⚙️ Installation

### 1. Clone the Repository

```bash
git clone https://github.com/Likith301206/CiteNexa.git
```

### 2. Navigate to the Project Directory

```bash
cd CiteNexa
```

### 3. Create a Virtual Environment

```bash
python -m venv venv
```

### 4. Activate the Virtual Environment

For Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

### 6. Run the Application

```bash
python app.py
```

### 7. Open in Browser

```text
http://127.0.0.1:5000
```

Register an account and start managing your academic references using CiteNexa.

---

## 🚀 Future Roadmap

The following enhancements can be considered for future versions:

- 📚 Additional citation styles such as Chicago and Harvard.
- 🔗 Integration with more academic publication databases.
- 📄 Direct reference extraction from uploaded PDF research papers.
- ☁️ Cloud-based reference synchronization.
- 👥 Reference sharing and collaborative research libraries.
- 📊 Advanced reference analytics.
- 📱 Improved mobile experience.
- 🔐 Google and institutional account authentication.
- 📖 Integration with academic writing applications.

---

## 📚 What I Learned

Developing CiteNexa helped me strengthen my understanding of:

- Full-Stack Web Development.
- Python Programming.
- Flask Framework.
- Database Design using SQLite.
- SQLAlchemy ORM.
- User Authentication and Session Management.
- Password Hashing and Security.
- REST API Integration.
- CRUD Operations.
- File Import and Export Processing.
- PDF and DOCX Generation.
- Frontend Development using HTML, CSS, and JavaScript.
- Git and GitHub.
- Software Architecture and Problem Solving.

---

## 🎯 Why CiteNexa?

CiteNexa was developed with a simple vision:

> **Make academic referencing simpler by bringing citation generation, reference organization, DOI lookup, and research library management together in one platform.**

The application reduces the effort involved in manually formatting and organizing academic references while providing users with a centralized workspace for their research activities.

---

## 🤝 Contributing

Contributions, ideas, and suggestions are welcome.

If you would like to improve CiteNexa:

1. Fork the repository.
2. Create a new feature branch.
3. Commit your changes.
4. Push your branch.
5. Open a Pull Request.

---

## 👨‍💻 Author

**Likith S**

Computer Science Engineering Student

💼 LinkedIn: https://www.linkedin.com/in/likith30/

💻 GitHub: https://github.com/Likith301206

🌐 Portfolio: https://likiths.vercel.app/

⭐ Passionate about Software Development, Full-Stack Development, and building practical software solutions.

---

<p align="center">

**CiteNexa – Simplifying Academic Research, One Citation at a Time.**

</p>