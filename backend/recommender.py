import os
import json
import numpy as np

try:
    from sentence_transformers import SentenceTransformer
    use_sentence_transformers = True
except ImportError:
    use_sentence_transformers = False

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class PathRecommender:
    def __init__(self):
        self.db_path = os.path.join(os.path.dirname(__file__), "courses_db.json")
        self.courses = []
        self.load_courses()

        self.model = None
        self.vectorizer = None
        self.course_vectors = None
        self.initialized = False

        self.init_recommender()

    def load_courses(self):
        if os.path.exists(self.db_path):
            with open(self.db_path, "r", encoding="utf-8") as f:
                self.courses = json.load(f)
        else:
            print("Warning: courses_db.json not found. Database must be generated first.")

    def init_recommender(self):
        if not self.courses:
            return

        self.search_texts = []
        for c in self.courses:
            reviews_text = " ".join(c.get("reviews", []))
            skills_text = " ".join(c.get("skills", []))
            combined = f"{c['title']} {c['category']} {c['difficulty']} {c['description']} {skills_text} {reviews_text}"
            self.search_texts.append(combined)

        use_embeddings = os.environ.get("USE_EMBEDDINGS") == "1"
        if use_embeddings:
            try:
                print("Initializing SentenceTransformer('all-MiniLM-L6-v2')...")
                from sentence_transformers import SentenceTransformer
                self.model = SentenceTransformer('all-MiniLM-L6-v2')
                self.course_vectors = self.model.encode(self.search_texts, show_progress_bar=False)
                self.initialized = True
                print("SentenceTransformer loaded successfully.")
            except Exception as e:
                print(f"SentenceTransformer load failed ({e}). Falling back to TF-IDF Vectorizer.")
                self.model = None

        if not self.initialized:
            print("Initializing scikit-learn TfidfVectorizer...")
            self.vectorizer = TfidfVectorizer(stop_words='english')
            self.course_vectors = self.vectorizer.fit_transform(self.search_texts)
            self.initialized = True
            print("TF-IDF Vectorizer loaded successfully.")

    def search_courses(self, query, top_k=5):
        if not self.initialized or not self.courses:
            return []

        if self.model is not None:
            query_vector = self.model.encode([query], show_progress_bar=False)
            similarities = cosine_similarity(query_vector, self.course_vectors)[0]
        else:
            query_vector = self.vectorizer.transform([query])
            similarities = cosine_similarity(query_vector, self.course_vectors)[0]

        top_indices = np.argsort(similarities)[::-1]
        results = []
        for idx in top_indices:
            if len(results) >= top_k:
                break
            score = float(similarities[idx])
            results.append((self.courses[idx], score))

        return results

    def generate_path(self, goal, experience_level="Beginner", interests=[], completed_courses=[]):
        query = f"{goal} " + " ".join(interests)
        search_results = self.search_courses(query, top_k=6)

        selected_titles = {item[0]['title'] for item in search_results}
        all_selected = set(selected_titles)
        to_check = list(selected_titles)
        visited = set()
        course_map = {c['title']: c for c in self.courses}

        while to_check:
            current = to_check.pop(0)
            if current in visited:
                continue
            visited.add(current)

            course_info = course_map.get(current)
            if course_info:
                prereqs = course_info.get("prerequisites", [])
                for p in prereqs:
                    if p not in all_selected:
                        all_selected.add(p)
                        to_check.append(p)

        active_titles = all_selected - set(completed_courses)
        if not active_titles:
            return []

        sorted_path = []
        visited_sort = set()
        temp_stack = set()

        def topo_sort(title):
            if title in visited_sort:
                return
            if title in temp_stack:
                return
            temp_stack.add(title)

            course_info = course_map.get(title)
            if course_info:
                for prereq in course_info.get("prerequisites", []):
                    if prereq in active_titles:
                        topo_sort(prereq)

            temp_stack.remove(title)
            visited_sort.add(title)
            sorted_path.append(title)

        for title in active_titles:
            topo_sort(title)

        final_courses = [course_map[title] for title in sorted_path if title in course_map]
        m1_courses = []
        m2_courses = []
        m3_courses = []

        for c in final_courses:
            if c['difficulty'] == "Beginner":
                m1_courses.append(c)
            elif c['difficulty'] == "Intermediate":
                m2_courses.append(c)
            else:
                m3_courses.append(c)

        all_categorized = []
        if m1_courses:
            all_categorized.append({
                "id": 1,
                "name": "Phase 1: Core Foundations",
                "description": "Establish basic syntax, tooling, and introductory concepts.",
                "courses": m1_courses
            })
        if m2_courses:
            all_categorized.append({
                "id": len(all_categorized) + 1,
                "name": "Phase 2: Architectural Patterns & Design",
                "description": "Deepen core capabilities, build intermediate projects, and connect backend/frontend systems.",
                "courses": m2_courses
            })
        if m3_courses:
            all_categorized.append({
                "id": len(all_categorized) + 1,
                "name": "Phase 3: Deep Customization & Capstone Project",
                "description": "Incorporate advanced patterns, performance tuning, scale infrastructure, and complete a final capstone.",
                "courses": m3_courses
            })

        if len(all_categorized) == 1:
            single_list = all_categorized[0]["courses"]
            n = len(single_list)
            if n > 3:
                all_categorized = [
                    {
                        "id": 1,
                        "name": "Phase 1: Essential Concepts",
                        "description": "Initial setup and fundamental modules.",
                        "courses": single_list[:n // 2]
                    },
                    {
                        "id": 2,
                        "name": "Phase 2: Core Project Implementation",
                        "description": "Comprehensive implementation and final deliverables.",
                        "courses": single_list[n // 2:]
                    }
                ]

        for milestone in all_categorized:
            for c in milestone["courses"]:
                c["explanation"] = self.explain_recommendation(c, goal, experience_level, completed_courses)
                c["status"] = "Not Started"

        return all_categorized

    def explain_recommendation(self, course, goal, experience_level, completed_courses):
        title = course["title"]
        category = course["category"]
        difficulty = course["difficulty"]

        reasons = []
        if any(w in goal.lower() for w in course["title"].lower().split()):
            reasons.append(f"Directly matches your interest in '{title}' as specified in your goal.")

        if difficulty == "Beginner" and experience_level == "Beginner":
            reasons.append("Tailored for beginners to build foundational knowledge without prerequisites.")
        elif difficulty == "Advanced" and experience_level == "Advanced":
            reasons.append("Aims to stretch your existing advanced skills and build production-grade architectures.")
        elif difficulty == "Advanced":
            reasons.append("Prepares you for expert-level design and scalable industry standards.")

        if category == "Frontend Development":
            reasons.append("Essential for creating high-fidelity, interactive, and responsive user interfaces.")
        elif category == "Backend Development":
            reasons.append("Critical for building secure, scalable database adapters, servers, and business logic APIs.")
        elif category == "Machine Learning & AI":
            reasons.append("Builds essential mathematical modeling and AI training framework capabilities.")
        elif category == "Databases & Data Engineering":
            reasons.append("Supports data storing, caching, ETL pipelines, and high-performance querying.")
        elif category == "DevOps & Cloud":
            reasons.append("Helps orchestrate deployments, configure CI/CD infrastructure, and secure cloud pipelines.")

        prereqs = course.get("prerequisites", [])
        if prereqs:
            completed_prereqs = [p for p in prereqs if p in completed_courses]
            missing_prereqs = [p for p in prereqs if p not in completed_courses]
            if completed_prereqs:
                reasons.append(f"Leverages your completed foundation in: {', '.join(completed_prereqs)}.")
            if missing_prereqs:
                reasons.append(f"Acts as a logical next step after you complete {', '.join(missing_prereqs)}.")

        if "project" in course:
            reasons.append(f"Features a hands-on project: '{course['project']['title']}' to test your skills in practice.")

        explanation = " " + " ".join(reasons)
        return explanation.strip()


if __name__ == "__main__":
    recommender = PathRecommender()
    print("\nTesting recommender with goal: 'I want to build web applications with React and Node'")
    path = recommender.generate_path("I want to build web applications with React and Node", "Beginner")
    for m in path:
        print(f"\n{m['name']} - {m['description']}")
        for c in m['courses']:
            print(f"  - {c['title']} ({c['difficulty']})")
