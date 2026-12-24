import csv
from pathlib import Path

OUT_PATH = Path("data/courses_catalog.csv")

SEMESTERS = [
    ("1st Semester", "Beginner"),
    ("2nd Semester", "Beginner"),
    ("3rd Semester", "Intermediate"),
    ("4th Semester", "Intermediate"),
    ("5th Semester", "Intermediate"),
    ("6th Semester", "Advanced"),
    ("7th Semester", "Advanced"),
    ("8th Semester", "Advanced"),
]

# Har degree ka prefix aur 8 semesters ke liye alag topic banks (har semester mein 8 unique courses)
DEGREES = {
    "Computer Science": ("CS", [
        "Programming Fundamentals", "Discrete Structures", "Digital Logic", "Calculus & Geometry",
        "Intro to Computing", "Communication Skills", "Linear Algebra", "Applied Physics",
        "Object Oriented Programming", "Data Structures", "Computer Organization", "Probability & Stats",
        "Database Systems", "Software Engineering", "Operating Systems", "Computer Networks",
        "Design & Analysis of Algorithms", "Theory of Automata", "Web Technologies", "Human Computer Interaction",
        "Artificial Intelligence", "Information Security", "Compiler Construction", "Parallel Computing",
        "Machine Learning", "Data Mining", "Cloud Computing", "Mobile App Development",
        "Distributed Systems", "Deep Learning", "Natural Language Processing", "Computer Vision",
        "Blockchain Fundamentals", "DevOps Practices", "Internet of Things", "Big Data Analytics",
        "Embedded Systems", "Software Project Management", "Quantum Computing Intro", "Cyber Defense",
        "Game Development", "Graphics & Visualization", "Advanced Databases", "Network Security",
        "Microservices Architecture", "Ethical Hacking", "Edge Computing", "Research Methodology",
        "Reinforcement Learning", "MLOps & Deployment", "Formal Methods", "High Performance Computing",
        "Digital Forensics", "System Administration", "UI/UX Engineering", "Enterprise Architecture",
        "Wireless Networks", "Bioinformatics Computing", "Capstone Project I", "Capstone Project II",
        "Tech Entrepreneurship", "Professional Ethics", "Semantic Web", "Autonomous Systems",
    ]),
    "Software Engineering": ("SE", [
        "Software Fundamentals", "Programming Basics", "Discrete Math", "Intro to IT",
        "Technical Writing", "Calculus I", "Digital Systems", "English Composition",
        "OOP & Design", "Data Structures & Algos", "Requirements Engineering", "Database Engineering",
        "Operating Systems", "Computer Networks", "Software Design & Architecture", "Web Engineering",
        "Software Testing & QA", "Human Factors in SE", "Agile Methodologies", "Probability & Stats",
        "Software Construction", "Formal Specification", "Information Security", "Mobile Engineering",
        "DevOps & CI/CD", "Cloud Native Apps", "Software Project Mgmt", "UI/UX Prototyping",
        "Software Metrics", "Data Engineering", "Applied Machine Learning", "Microservices Design",
        "Secure Software Engineering", "API Engineering", "Performance Engineering", "Distributed Computing",
        "Release Management", "Site Reliability Eng", "Game Software Dev", "Embedded Software",
        "Software Maintenance", "Verification & Validation", "Design Patterns Lab", "Enterprise Software",
        "Automated Testing", "Cloud Security", "Product Management", "Research Methods",
        "AI Systems Engineering", "Container Orchestration", "Domain Driven Design", "Data Privacy & GDPR",
        "Accessibility Engineering", "Legacy Modernization", "FinTech Software", "HealthTech Systems",
        "Open Source Governance", "Technical Leadership", "Capstone Project I", "Capstone Project II",
        "Software Economics", "IT Law & Ethics", "Green Software Eng", "Startup Engineering",
    ]),
    "Electrical Engineering": ("EE", [
        "Fundamentals of Electrical Eng", "Applied Physics", "Calculus & Analytical Geom", "Workshop Practice",
        "Engineering Drawing", "Intro to Computing", "English Composition", "Linear Algebra",
        "Circuit Analysis I", "Electronic Devices", "Digital Logic Design", "Differential Equations",
        "Circuit Analysis II", "Signals & Systems", "Multivariable Calculus", "Programming for Engineers",
        "Electro-Mechanical Systems", "Electromagnetic Theory", "Probability & Random Vars", "Analog Electronics",
        "Microprocessors & Interfacing", "Instrumentation & Measurements", "Communication Systems", "Numerical Analysis",
        "Power Distribution", "Control Systems", "Digital Signal Processing", "Power Electronics",
        "Embedded Systems Design", "RF & Microwave Eng", "Electrical Machines I", "Electrical Machines II",
        "High Voltage Engineering", "Renewable Energy Systems", "VLSI Design", "Optical Communications",
        "Wireless & Mobile Comm", "Robotics & Automation", "Smart Grid Technologies", "PCB Design & Prototyping",
        "FPGA Architecture", "Industrial Electronics", "Antenna Engineering", "Biomedical Instrumentation",
        "Power System Analysis", "Power System Protection", "PLC & SCADA", "Electric Vehicles",
        "IoT Hardware Design", "Audio & Acoustic Eng", "Nanoelectronics", "Solid State Devices",
        "Photovoltaics", "Energy Storage Systems", "Satellite Communications", "Radar Systems",
        "Filter Design", "Mechatronics Lab", "Final Year Project I", "Final Year Project II",
        "Engineering Management", "Safety & Standards", "Tech Entrepreneurship", "Professional Ethics",
    ]),
    "Mechanical Engineering": ("ME", [
        "Engineering Mechanics", "Workshop Technology", "Calculus I", "Engineering Drawing & CAD",
        "Applied Physics", "Intro to Computing", "Technical Communication", "Chemistry for Engineers",
        "Statics", "Thermodynamics I", "Engineering Materials", "Linear Algebra",
        "Dynamics", "Thermodynamics II", "Manufacturing Processes I", "Fluid Mechanics I",
        "Mechanics of Materials I", "Mechanics of Materials II", "Machine Design I", "Differential Equations",
        "Fluid Mechanics II", "Manufacturing Processes II", "Numerical Methods", "Electrical Technology",
        "Heat & Mass Transfer", "Machine Design II", "Theory of Machines", "Measurements & Control",
        "Metrology & QA", "Internal Combustion Engines", "Refrigeration & HVAC", "Mechanical Vibrations",
        "Finite Element Analysis", "CAD/CAM & CNC", "Robotics & Mechatronics", "Turbomachinery",
        "Gas Dynamics", "Renewable Thermal Energy", "Composite Materials", "Automotive Engineering",
        "Industrial Automation", "Operations Research", "Hydraulics & Pneumatics", "Tribology",
        "Additive Manufacturing", "Non-Destructive Testing", "Power Plant Engineering", "Aerodynamics",
        "Computational Fluid Dynamics", "Fracture Mechanics", "Welding Technology", "Energy Auditing",
        "Supply Chain for Engineers", "Plant Maintenance", "Micro-Electro-Mechanical Sys", "Biomechanics",
        "Acoustic Engineering", "Project Management", "Final Year Project I", "Final Year Project II",
        "Safety Engineering", "Industrial Economics", "Entrepreneurship", "Engineering Ethics",
    ]),
    "Biology": ("BIO", [
        "Introductory Biology", "General Chemistry", "Cell Biology", "Plant Diversity",
        "Animal Diversity", "Basic Mathematics", "English Composition", "Lab Safety & Techniques",
        "Genetics & Heredity", "Microbiology I", "Biochemistry I", "Organic Chemistry",
        "Ecology & Environment", "Biostatistics", "Molecular Biology I", "Mycology & Phycology",
        "Microbiology II", "Biochemistry II", "Immunology", "Evolutionary Biology",
        "Plant Physiology", "Animal Physiology", "Developmental Biology", "Virology",
        "Molecular Biology II", "Bioinformatics I", "Genomics & Proteomics", "Biotechnology Basics",
        "Parasitology", "Entomology", "Soil & Agricultural Bio", "Environmental Toxicology",
        "Bioinformatics II", "Recombinant DNA Tech", "Enzyme Kinetics", "Clinical Diagnostics",
        "Marine Biology", "Conservation Biology", "Neurobiology", "Endocrinology",
        "Plant Pathology", "Animal Behavior", "Cancer Biology", "Stem Cell Biology",
        "Industrial Microbiology", "Food Biotechnology", "Bioethics & Biosafety", "Research Methodology",
        "Synthetic Biology", "Epigenetics", "Systems Biology", "Pharmacology Basics",
        "Epidemiology", "Nanobiotechnology", "Agricultural Genomics", "Wildlife Management",
        "Biodiversity Assessment", "Scientific Writing", "Research Project I", "Research Project II",
        "Bio-entrepreneurship", "Global Health Issues", "Climate & Ecosystems", "Field Biology Seminar",
    ]),
    "Business & Finance": ("FIN", [
        "Principles of Accounting", "Intro to Business", "Business Mathematics", "Microeconomics",
        "Business Communication", "IT for Business", "Principles of Management", "English Composition",
        "Financial Accounting", "Macroeconomics", "Business Statistics", "Marketing Principles",
        "Cost Accounting", "Organizational Behavior", "Commercial Law", "E-Commerce Basics",
        "Corporate Finance", "Managerial Accounting", "Financial Markets & Banking", "Taxation Basics",
        "Human Resource Mgmt", "Supply Chain Mgmt", "Auditing & Assurance", "Quantitative Methods",
        "Investment Analysis", "Portfolio Management", "Financial Risk Mgmt", "Econometrics",
        "Islamic Banking", "International Finance", "Business Ethics", "Operations Management",
        "Strategic Valuation & M&A", "Derivatives & Hedging", "Fixed Income Securities", "Corporate Governance",
        "FinTech & Digital Payments", "Behavioral Finance", "Financial Modeling", "Credit Analysis",
        "Treasury Management", "Project Finance", "Private Equity & VC", "Global Trade Finance",
        "Public Finance", "Insurance & Risk", "Real Estate Finance", "Research Methodology",
        "Algorithmic Trading", "ESG & Sustainable Finance", "Forensic Accounting", "Wealth Management",
        "Mergers & Restructuring", "International Taxation", "Data Analytics for Finance", "Strategic Management",
        "Digital Marketing", "Entrepreneurship", "Capstone Project I", "Capstone Project II",
        "Leadership & Negotiation", "Crisis Management", "Central Banking Policy", "Financial Seminar",
    ]),
    "Law": ("LAW", [
        "Introduction to Legal Systems", "Legal English", "Political Science", "Sociology of Law",
        "Islamic Jurisprudence I", "Constitutional History", "Philosophy of Law", "Legal Research Skills",
        "Constitutional Law I", "Law of Contract I", "Law of Torts I", "Criminal Law I",
        "Islamic Jurisprudence II", "Legal Writing & Drafting", "History of Courts", "Economics for Lawyers",
        "Constitutional Law II", "Law of Contract II", "Law of Torts II", "Criminal Law II",
        "Property Law I", "Equity & Trusts", "Administrative Law", "Family Law I",
        "Property Law II", "Family Law II", "Corporate Law I", "Public International Law",
        "Law of Evidence I", "Civil Procedure I", "Criminal Procedure I", "Human Rights Law",
        "Corporate Law II", "Law of Evidence II", "Civil Procedure II", "Criminal Procedure II",
        "Intellectual Property Law", "Taxation Law", "Labor & Employment Law", "Environmental Law",
        "Cyber & Tech Law", "Banking & Finance Law", "Arbitration & ADR", "Competition Law",
        "Maritime Law", "Media & Defamation Law", "Refugee & Migration Law", "Moot Court Practice I",
        "International Trade Law", "Consumer Protection Law", "Medical Jurisprudence", "Energy & Mining Law",
        "Insurance Law", "Election Law", "Forensic Evidence", "Legal Ethics & Conduct",
        "Mergers & Acquisitions Law", "Data Privacy Law", "Moot Court Practice II", "Clinical Legal Aid",
        "Drafting Pleadings", "Conveyancing Practice", "Research Thesis I", "Research Thesis II",
    ]),
    "Psychology": ("PSY", [
        "Introduction to Psychology", "History of Psychology", "Biology for Psychologists", "Sociology Basics",
        "English Composition", "Computer Applications", "Ethics in Social Science", "Critical Thinking",
        "Cognitive Psychology", "Developmental Psychology I", "Social Psychology I", "Research Methods I",
        "Personality Theories", "Experimental Psychology", "Statistics in Psychology I", "Educational Psychology",
        "Developmental Psychology II", "Social Psychology II", "Research Methods II", "Statistics in Psychology II",
        "Abnormal Psychology I", "Psychological Assessment I", "Neuropsychology", "Health Psychology",
        "Abnormal Psychology II", "Psychological Assessment II", "Clinical Psychology", "Counseling Skills",
        "Organizational Psychology", "Positive Psychology", "Environmental Psychology", "Cross-Cultural Psych",
        "Behavioral Neuroscience", "Forensic Psychology", "Sports Psychology", "Psychopharmacology",
        "Industrial Psychology", "Consumer Psychology", "Gender Psychology", "Child Psychopathology",
        "Family & Marriage Therapy", "CBT Foundations", "Trauma & Crisis Psych", "Addiction Studies",
        "Psychometrics", "Qualitative Research", "Community Psychology", "Aging & Gerontology",
        "Sleep & Dream Studies", "Applied Behavior Analysis", "Rehabilitation Psych", "Media Psychology",
        "Clinical Practicum I", "Clinical Practicum II", "Group Therapy", "School Counseling",
        "Neuroimaging Basics", "Mental Health Policy", "Thesis / Research I", "Thesis / Research II",
        "Career Counseling", "Stress Management", "Telepsychology", "Professional Seminar",
    ]),
    "Architecture": ("ARCH", [
        "Design Studio I", "Architectural Drawing I", "History of Architecture I", "Basic Design & Form",
        "Visual Arts & Sketching", "Building Materials I", "Mathematics for Arch", "English Composition",
        "Design Studio II", "Architectural Drawing II", "History of Architecture II", "Model Making",
        "Building Materials II", "Statics for Architects", "Digital Drafting (CAD)", "Environmental Studies",
        "Design Studio III", "Building Construction I", "Structures I", "History of Arch III",
        "Climate & Architecture", "Surveying & Leveling", "3D Modeling Basics", "Landscape Design I",
        "Design Studio IV", "Building Construction II", "Structures II", "Urban Design I",
        "Acoustics & Lighting", "Plumbing & Water Supply", "BIM Fundamentals", "Interior Architecture",
        "Design Studio V", "Building Construction III", "Structures III", "Urban Design II",
        "HVAC & Mechanical Sys", "Electrical Services", "Sustainable Design", "Working Drawings",
        "Design Studio VI", "Landscape Design II", "Heritage Conservation", "Housing & Settlements",
        "Quantity Surveying", "Building Codes & Bylaws", "Parametric Design", "Research Methods",
        "Design Studio VII", "Urban Planning", "Adaptive Reuse", "Energy Efficient Buildings",
        "Construction Management", "Specifications & Contracts", "Smart Cities", "Architectural Criticism",
        "Architectural Thesis I", "Architectural Thesis II", "Professional Practice", "Real Estate Dev",
        "Project Feasibility", "Disaster Resilient Design", "Exhibition & Portfolio", "Ethics in Architecture",
    ]),
}

rows = []
for degree, (prefix, titles) in DEGREES.items():
    idx = 0
    for sem_num, (sem_name, level) in enumerate(SEMESTERS, start=1):
        for c_num in range(1, 9):  # 8 courses per semester
            title = titles[idx]
            idx += 1
            cid = f"{prefix}{sem_num}0{c_num}"
            ch = 4 if c_num == 8 else 3
            prereq = f"{prefix}{sem_num-1}0{c_num}" if sem_num > 1 and c_num <= 2 else ""
            seats_total = 60
            seats_taken = 35 + (c_num * 2) % 15
            rows.append([
                cid, cid, degree, sem_name, title, level,
                "basics analysis", "theory practical problem solving",
                seats_total, seats_taken, prereq,
                f"{prefix.lower()} sem{sem_num}",
                f"{title} for {degree} ({sem_name})",
                ch,
            ])

OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
with OUT_PATH.open("w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow([
        "course_id", "code", "degree", "semester", "title", "level",
        "skills_required", "skills_covered", "seats_total", "seats_taken",
        "prereq_codes", "tags", "description", "credit_hours",
    ])
    writer.writerows(rows)

print(f"Done! {len(rows)} courses saved to {OUT_PATH}")