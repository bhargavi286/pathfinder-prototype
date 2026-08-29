import os
import json
import pandas as pd


def main():
    print("Starting database build...")

    # NOTE: update this path to point at your local train.csv (Coursera-style dataset
    # with 'Course' and 'Reviews' columns). Originally hardcoded to a Windows path.
    train_path = os.environ.get(
        "TRAIN_CSV_PATH",
        os.path.join(os.path.dirname(__file__), "train.csv")
    )

    if not os.path.exists(train_path):
        print(f"Error: Train dataset not found at {train_path}")
        print("Set TRAIN_CSV_PATH env var or place train.csv next to this script.")
        return

    print("Loading train.csv...")
    df = pd.read_csv(train_path)
    unique_courses = sorted(df['Course'].unique())
    print(f"Found {len(unique_courses)} unique courses.")

    prerequisites = {
        'React.js Development': ['JavaScript Fundamentals', 'Modern JavaScript ES6 Plus'],
        'Vue.js for Beginners': ['JavaScript Fundamentals'],
        'Angular Framework Essentials': ['TypeScript for Developers'],
        'TypeScript for Developers': ['JavaScript Fundamentals'],
        'Advanced Python Development': ['Python OOP Concepts'],
        'Python OOP Concepts': ['Python for Absolute Beginners'],
        'Python Programming Masterclass': ['Python for Absolute Beginners'],
        'Advanced Java and Spring Boot': ['Java Programming Basics'],
        'Node.js Backend Development': ['JavaScript Fundamentals'],
        'Flask API Development': ['Python for Absolute Beginners'],
        'Django Web Framework': ['Python OOP Concepts'],
        'Advanced SQL and Query Optimization': ['SQL for Beginners'],
        'PostgreSQL Database Design': ['SQL for Beginners'],
        'Database Performance Tuning': ['PostgreSQL Database Design'],
        'Data Analysis with Pandas': ['Python for Absolute Beginners'],
        'Data Engineering with Apache Spark': ['Python for Data Science'],
        'Data Visualization with Matplotlib': ['Python for Data Science'],
        'MLOps and Model Deployment': ['Machine Learning Fundamentals', 'Docker and Containerization'],
        'Machine Learning Fundamentals': ['Python for Data Science', 'Linear Algebra for Machine Learning', 'Probability and Statistics'],
        'Supervised Learning Algorithms': ['Machine Learning Fundamentals'],
        'Unsupervised Learning Techniques': ['Machine Learning Fundamentals'],
        'Deep Learning with PyTorch': ['Machine Learning Fundamentals'],
        'Deep Learning with TensorFlow': ['Machine Learning Fundamentals'],
        'Advanced Neural Networks': ['Deep Learning with TensorFlow'],
        'Computer Vision with OpenCV': ['Deep Learning with PyTorch'],
        'Natural Language Processing': ['Deep Learning with PyTorch'],
        'Generative AI and Prompt Engineering': ['Natural Language Processing'],
        'Transfer Learning and Fine-tuning': ['Deep Learning with PyTorch'],
        'Reinforcement Learning Basics': ['Linear Algebra for Machine Learning', 'Calculus for Data Science'],
        'AWS Solutions Architect': ['AWS Cloud Practitioner'],
        'Kubernetes Orchestration': ['Docker and Containerization'],
        'CI CD Pipeline Setup': ['Git and GitHub Mastery', 'Docker and Containerization'],
        'DevOps Practices and Tools': ['CI CD Pipeline Setup', 'Linux Command Line Essentials'],
        'Smart Contract Programming with Solidity': ['Blockchain Development'],
        'Embedded Systems Programming': ['C Plus Plus Programming Essentials'],
        'IoT with Raspberry Pi': ['Python Automation and Scripting', 'Embedded Systems Programming']
    }

    print("Grouping and processing reviews per course...")
    course_reviews = {}

    for name, group in df.groupby('Course'):
        sorted_group = group.assign(review_len=group['Reviews'].str.len()).sort_values(by='review_len', ascending=False)
        reviews_list = sorted_group['Reviews'].head(8).tolist()
        reviews_list = [str(r).strip() for r in reviews_list if isinstance(r, str) and len(str(r).strip()) > 10][:5]
        course_reviews[name] = reviews_list

    courses_db = []

    for course_name in unique_courses:
        category = "Backend Development"
        if any(w in course_name for w in ["HTML", "CSS", "Responsive", "React.js", "Vue.js", "Angular", "TypeScript"]):
            category = "Frontend Development"
        elif any(w in course_name for w in ["Android", "iOS", "Swift", "Flutter", "React Native"]):
            category = "Mobile App Development"
        elif any(w in course_name for w in ["SQL", "Database", "PostgreSQL", "MongoDB", "Redis", "ETL", "Warehouse", "Spark", "Kafka"]):
            category = "Databases & Data Engineering"
        elif any(w in course_name for w in ["TensorFlow", "PyTorch", "Deep Learning", "Neural", "MLOps", "Machine Learning", "CV", "OpenCV", "NLP", "Generative", "Prompt", "Reinforcement", "Transfer"]):
            category = "Machine Learning & AI"
        elif any(w in course_name for w in ["Cloud", "AWS", "Azure", "Google Cloud", "DevOps", "Docker", "Kubernetes", "CI CD"]):
            category = "DevOps & Cloud"
        elif any(w in course_name for w in ["Pandas", "Matplotlib", "Statistics", "Calculus", "Linear Algebra", "Tableau", "Power BI", "Exploratory Data", "Feature Engineering", "Hypothesis", "R"]):
            category = "Data Science & Analytics"
        elif any(w in course_name for w in ["Cybersecurity", "Hacking", "Blockchain", "Solidity", "IoT", "Raspberry", "Embedded", "Automation"]):
            category = "Cybersecurity & Emerging Tech"

        difficulty = "Intermediate"
        if any(w in course_name for w in ["Beginner", "Basics", "Fundamentals", "Absolute", "HTML", "CSS", "Git", "Linux", "SQL for Beginners", "Java Programming Basics"]):
            difficulty = "Beginner"
        elif any(w in course_name for w in ["Advanced", "Mastery", "Orchestration", "Deep Learning", "Neural Networks", "MLOps", "Tuning", "Solidity", "Expert", "Solutions Architect"]):
            difficulty = "Advanced"

        duration = "6 weeks (4-6 hours/week)"
        if difficulty == "Beginner":
            duration = "4 weeks (2-4 hours/week)"
        elif difficulty == "Advanced":
            duration = "8 weeks (6-8 hours/week)"

        desc = f"Master the core principles of {course_name}. This course covers foundational concepts, architectural patterns, practical applications, and best practices."

        skills_gained = [f"Core {course_name.split()[0]} principles", "Debugging & testing", "Real-world application deployment"]
        if category == "Frontend Development":
            skills_gained = ["Component state architecture", "Responsive layout design", "DOM manipulation", "Performance optimization"]
        elif category == "Backend Development":
            skills_gained = ["REST/GraphQL API design", "Server architecture", "Database integration", "Authentication & Security"]
        elif category == "Machine Learning & AI":
            skills_gained = ["Model training & validation", "Feature processing", "Deep neural network tuning", "Evaluation metrics analysis"]
        elif category == "Databases & Data Engineering":
            skills_gained = ["Data modeling & schema design", "SQL optimization", "Pipeline orchestration (ETL)", "High-throughput stream querying"]
        elif category == "DevOps & Cloud":
            skills_gained = ["Container orchestration", "Infrastructure as Code", "Continuous Integration pipelines", "Cloud services configuration"]

        proj_title = f"{course_name} Capstone"
        proj_desc = f"Design and develop a complete, production-ready system utilizing {course_name} to solve a real-world problem."

        if "React.js" in course_name:
            proj_title = "Dynamic E-Commerce Dashboard"
            proj_desc = "Build a responsive React application with state management, product filtering, and a live shopping cart interface."
        elif "TensorFlow" in course_name or "PyTorch" in course_name:
            proj_title = "Image Classification Service"
            proj_desc = "Train a deep convolutional neural network, optimize hyperparameters, and deploy it as an API endpoint."
        elif "Flask" in course_name or "Django" in course_name or "Node.js" in course_name:
            proj_title = "RESTful Collaboration Hub API"
            proj_desc = "Develop a secure web API supporting user authentication (JWT) and role-based access control."

        course_prereqs = prerequisites.get(course_name, [])
        courses_db.append({
            "title": course_name,
            "category": category,
            "difficulty": difficulty,
            "duration": duration,
            "description": desc,
            "skills": skills_gained,
            "prerequisites": course_prereqs,
            "project": {
                "title": proj_title,
                "description": proj_desc
            },
            "reviews": course_reviews.get(course_name, [])
        })

    output_path = os.path.join(os.path.dirname(__file__), "courses_db.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(courses_db, f, indent=2, ensure_ascii=False)

    print(f"Database build complete! Saved {len(courses_db)} courses to {output_path}")


if __name__ == "__main__":
    main()
