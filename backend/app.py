import os
import json
from flask import Flask, request, jsonify
from recommender import PathRecommender

app = Flask(__name__)
recommender = PathRecommender()


@app.after_request
def after_request(response):
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
    response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
    return response


@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "status": "online",
        "message": "PathFinder Prototype AI Recommender API is active."
    })


@app.route("/api/courses", methods=["GET"])
def get_courses():
    return jsonify(recommender.courses)


@app.route("/api/profile", methods=["POST"])
def post_profile():
    data = request.json or {}
    goal = data.get("goal", "")
    level = data.get("level", "Beginner")
    interests = data.get("interests", [])
    completed = data.get("completed", [])

    if not goal:
        return jsonify({"error": "Goal is required"}), 400

    path = recommender.generate_path(
        goal=goal,
        experience_level=level,
        interests=interests,
        completed_courses=completed
    )

    # Compute quick stats
    total_courses = sum(len(m["courses"]) for m in path)
    total_hours = 0
    categories = {}
    for milestone in path:
        for c in milestone["courses"]:
            duration_str = c.get("duration", "4 weeks")
            weeks = 4
            hours_per_week = 4
            try:
                parts = duration_str.split()
                weeks = int(parts[0])
                if "hours/week" in duration_str:
                    subparts = parts[2].strip("()").split("-")
                    hours_per_week = int(subparts[-1])
            except Exception:
                pass
            total_hours += (weeks * hours_per_week)
            cat = c.get("category", "Other")
            categories[cat] = categories.get(cat, 0) + 1

    stats = {
        "totalCourses": total_courses,
        "completedCoursesCount": len(completed),
        "totalHours": total_hours,
        "categories": categories
    }

    return jsonify({
        "path": path,
        "stats": stats
    })


@app.route("/api/chat", methods=["POST"])
def post_chat():
    data = request.json or {}
    message = data.get("message", "").strip()
    profile = data.get("profile", {})

    goal = profile.get("goal", "")
    level = profile.get("level", "Beginner")
    interests = profile.get("interests", [])
    completed = profile.get("completed", [])

    if not message:
        return jsonify({"error": "Message is required"}), 400

    response_text = ""
    updated_path = None
    msg_lower = message.lower()

    if "why" in msg_lower or "explain" in msg_lower or "reason" in msg_lower:
        matched_course = None
        for c in recommender.courses:
            if c["title"].lower() in msg_lower:
                matched_course = c
                break

        if matched_course:
            exp = recommender.explain_recommendation(matched_course, goal, level, completed)
            response_text = (
                f"**{matched_course['title']}** was recommended for several reasons:\n\n"
                f"- **Core Logic**: {exp}\n"
                f"- **Duration**: It runs for {matched_course['duration']}.\n"
                f"- **Project Milestone**: You will build a hands-on project: *\"{matched_course['project']['title']}\"* ({matched_course['project']['description']}).\n"
                f"- **Key Skills**: You will master {', '.join(matched_course['skills'])}.\n\n"
                f"Does this make sense, or would you like to skip this course?"
            )
        else:
            response_text = (
                "I can explain why any specific course was recommended! Just ask me: "
                "\"*Why did you recommend SQL for Beginners?*\" or mention any course title."
            )
    elif "remove" in msg_lower or "skip" in msg_lower or "don't want" in msg_lower or "exclude" in msg_lower:
        matched_course = None
        for c in recommender.courses:
            if c["title"].lower() in msg_lower:
                matched_course = c
                break

        if matched_course:
            completed.append(matched_course["title"])
            response_text = (
                f"Understood! I have removed **{matched_course['title']}** from your active roadmap. "
                "I will regenerate your learning path now."
            )
            updated_path = recommender.generate_path(goal, level, interests, completed)
        else:
            response_text = (
                "To remove a specific course from your timeline, please mention its full name. For example: "
                "\"*Remove React.js Development from my path*\"."
            )
    elif "add" in msg_lower or "include" in msg_lower or "learn" in msg_lower:
        matched_course = None
        for c in recommender.courses:
            if c["title"].lower() in msg_lower:
                matched_course = c
                break

        if matched_course:
            if matched_course["title"] in completed:
                completed.remove(matched_course["title"])
            interests.append(matched_course["title"])
            response_text = (
                f"I've added **{matched_course['title']}** to your interests and prioritized it in your path. "
                "Let me update your roadmap."
            )
            updated_path = recommender.generate_path(goal, level, interests, completed)
        else:
            search_query = message.replace("add", "").replace("learn", "").replace("include", "").strip()
            matches = recommender.search_courses(search_query, top_k=2)
            if matches and matches[0][1] > 0.15:
                course_match = matches[0][0]
                interests.append(course_match["title"])
                response_text = (
                    f"I found **{course_match['title']}** which matches your request. I have added it to "
                    "your active recommendations."
                )
                updated_path = recommender.generate_path(goal, level, interests, completed)
            else:
                response_text = (
                    "I didn't find an exact course matching that name. Let me know if you meant one of the "
                    "courses from our directory, like *Python for Absolute Beginners* or *Git and GitHub Mastery*."
                )
    else:
        matches = recommender.search_courses(message, top_k=3)
        if matches and matches[0][1] > 0.15:
            course_list = [f"**{m[0]['title']}** ({m[0]['difficulty']})" for m in matches]
            response_text = (
                f"Based on your query, here are some relevant courses I can recommend:\n\n"
                f"- " + "\n- ".join(course_list) + "\n\n"
                f"Would you like to build these into your personalized roadmap? Just say \"*Add {matches[0][0]['title']}*\"!"
            )
        else:
            response_text = (
                f"I am your PathFinder learning assistant. I can help you customize your roadmap and understand your suggestions!\n\n"
                f"Here are some actions you can take:\n"
                f"- Ask: *\"Why did you recommend SQL for Beginners?\"*\n"
                f"- Ask: *\"How long is DevOps Practices and Tools?\"*\n"
                f"- Say: *\"Remove Blockchain Development from my path\"*\n"
                f"- Say: *\"Add Machine Learning Fundamentals to my profile\"*\n\n"
                f"Tell me more about what you want to achieve!"
            )

    return jsonify({
        "response": response_text,
        "path": updated_path,
        "completed": completed,
        "interests": interests
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
