"""Synthetic feedback generator for Student Feedback NLP System.
Generates 2,000+ realistic student feedback rows with:
- Text feedback with authentic educational terminology, slang, typos, and mixed clauses
- Faculty names (12 CSE professors)
- Course titles (10 CSE courses)
- Realistic 1-5 star ratings correlated with sentiment
- True sentiment labels (Positive ~40%, Negative ~35%, Neutral ~25%)

Saves output to data/synthetic_feedback.csv.
"""

from __future__ import annotations

import csv
import random
from pathlib import Path

# Paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
CSV_FILE = DATA_DIR / "synthetic_feedback.csv"

# Faculty Directory (12 CS Faculty members)
FACULTY_LIST = [
    "Dr. Alan Turing",
    "Dr. Grace Hopper",
    "Dr. Donald Knuth",
    "Dr. Ada Lovelace",
    "Dr. Barbara Liskov",
    "Dr. Tim Berners-Lee",
    "Dr. Linus Torvalds",
    "Dr. Claude Shannon",
    "Dr. Margaret Hamilton",
    "Dr. John von Neumann",
    "Dr. Dennis Ritchie",
    "Dr. Edsger Dijkstra",
]

# Course Directory (10 CSE Courses)
COURSES_LIST = [
    {"code": "CS101", "name": "Introduction to Programming & Problem Solving"},
    {"code": "CS201", "name": "Data Structures & Algorithms"},
    {"code": "CS202", "name": "Object-Oriented Software Engineering"},
    {"code": "CS301", "name": "Database Management Systems"},
    {"code": "CS302", "name": "Operating Systems & Systems Programming"},
    {"code": "CS303", "name": "Computer Networks & Protocols"},
    {"code": "CS401", "name": "Machine Learning & Data Mining"},
    {"code": "CS402", "name": "Cloud Computing & Distributed Systems"},
    {"code": "CS403", "name": "Cyber Security & Cryptography"},
    {"code": "CS404", "name": "Artificial Intelligence & Neural Networks"},
]

# Openers
OPENERS = [
    "Throughout the semester,",
    "In my honest opinion,",
    "To be completely frank,",
    "Honestly speaking,",
    "Regarding this course,",
    "Looking back at the semester,",
    "From my personal experience,",
    "All things considered,",
    "Overall,",
    "In general,",
    "To summarize my feedback,",
    "Speaking from personal experience,",
    "As a computer science student,",
    "Having completed all the coursework,",
    "My takeaway from this class is that",
    "",
]

# Intensifiers
INTENSIFIERS_POS = ["truly", "really", "extremely", "incredibly", "super", "very", "exceptionally"]
INTENSIFIERS_NEG = ["really", "extremely", "unbearably", "so", "terribly", "incredibly", "very"]

# Positive aspect phrases
POS_TEACHING = [
    "the professor explains complex concepts with remarkable clarity and patience.",
    "lectures were engaging, inspiring, and always kept everyone interested.",
    "the instructor was always approachable during office hours and answered every doubt.",
    "brilliant teaching style with crystal-clear slides and intuitive analogies.",
    "the teacher is very knowledgeable and genuinely cares about student understanding.",
]

POS_DIFFICULTY = [
    "the workload was well-paced and completely manageable throughout the term.",
    "the course difficulty was just right for developing solid problem solving skills.",
    "demanding yet thoroughly rewarding pace that helped us learn effectively.",
    "challenging concepts were broken down into step-by-step digestible milestones.",
]

POS_SYLLABUS = [
    "the syllabus content is modern, highly relevant to current industry standards.",
    "curriculum coverage was comprehensive and covered both theory and practical design.",
    "the topics selected for this module were cutting-edge and well-organized.",
    "course curriculum was well-structured with great reference materials.",
]

POS_EXPERIENCE = [
    "the hands-on coding assignments gave me tremendous confidence in my skills.",
    "working on the team project was an enriching and fun learning experience.",
    "I learned an immense amount of practical software engineering practices.",
    "great interactive sessions and practical labs that made concepts stick.",
]

POS_GRADING = [
    "the grading rubrics were transparent, fair, and accompanied by helpful feedback.",
    "exams accurately reflected the material taught in class without trick questions.",
    "quizzes and tests were very fair and evaluated conceptual clarity well.",
]

POS_FACILITIES = [
    "the computing lab facilities and server environment worked smoothly with zero issues.",
    "online portal resources, recorded sessions, and lecture notes were top notch.",
    "great lab infrastructure with modern software tools and fast systems.",
]

# Negative aspect phrases
NEG_TEACHING = [
    "the lectures were monotonous, boring, and basically just reading off slides.",
    "explanations were confusing, disorganized, and left students more lost than before.",
    "the professor was unapproachable, unresponsive to emails, and dismissed student questions.",
    "teaching felt rushed and poorly structured with very little engagement.",
    "the instructor was often unprepared and rushed through important theoretical proofs.",
]

NEG_DIFFICULTY = [
    "the course workload was brutally overwhelming with impossible deadlines.",
    "the fast-paced lectures made it virtually impossible to keep up with assignments.",
    "unreasonable difficulty spike after the midterm that stressed out the entire class.",
    "the pace was too fast and expectations were completely unrealistic.",
]

NEG_SYLLABUS = [
    "the syllabus is outdated, obsolete, and lacks modern real-world tools.",
    "curriculum material was far too theoretical with little practical relevance.",
    "topics were disjointed and the syllabus felt haphazardly thrown together.",
    "the content was dull, outdated, and barely covered any modern frameworks.",
]

NEG_EXPERIENCE = [
    "assignments felt like tedious busywork rather than meaningful learning.",
    "the projects had vague requirements and caused unnecessary confusion and frustration.",
    "the overall learning experience was disappointing and poorly guided.",
    "felt like a waste of time with little to no practical takeaways.",
]

NEG_GRADING = [
    "grading was arbitrary, harsh, and lacked any constructive feedback.",
    "the midterm and final exams were completely disconnected from lecture notes.",
    "the exam curve was brutal and scoring was unfairly strict on minor syntax errors.",
    "terrible grading policy with zero transparency on how marks were deducted.",
]

NEG_FACILITIES = [
    "the lab workstations suffered constant crashes and terrible network issues.",
    "facilities were disorganized, broken equipment in labs, and no portal recordings.",
    "the portal and submission server constantly threw errors during assignment uploads.",
]

# Neutral phrases
NEUTRAL_PHRASES = [
    "the course follows standard academic textbook structure at an average pace.",
    "it was an okay experience, neither exceptionally good nor bad.",
    "the lectures covered expected topics with routine slides and standard assignments.",
    "attendance is mandatory, and the syllabus is fairly typical for a CS department.",
    "the material requires steady reading every week to stay on track.",
    "some lectures were informative while others felt a bit repetitive.",
    "grading was standard and followed the syllabus guidelines closely.",
    "satisfactory course content with a standard level of difficulty.",
    "the textbook was required reading to pass the tests.",
    "average teaching pace with standard weekly lab sessions.",
    "fairly neutral impression; you get what you put into the coursework.",
    "the topics covered are basic fundamentals that every undergraduate must take.",
]

# Slang and natural informal connectors
SLANG_POS = ["hands down great course.", "tbh really loved this class.", "10/10 would take again.", "super helpful!"]
SLANG_NEG = ["tbh kinda regret taking this.", "total nightmare at finals.", "would not recommend.", "needs major overhaul."]
SLANG_NEU = ["tbh it is what it is.", "decent overall.", "pretty average.", "nothing special."]


def generate_positive_feedback() -> tuple[str, int]:
    opener = random.choice(OPENERS)
    intensifier = random.choice(INTENSIFIERS_POS)
    
    parts = []
    # Pick 2 or 3 positive aspects
    aspect_pools = [POS_TEACHING, POS_DIFFICULTY, POS_SYLLABUS, POS_EXPERIENCE, POS_GRADING, POS_FACILITIES]
    chosen_pools = random.sample(aspect_pools, k=random.choice([2, 3]))
    for pool in chosen_pools:
        phrase = random.choice(pool)
        # Occasionally insert intensifier
        if random.random() < 0.35 and not any(phrase.startswith(w) for w in ["the", "curriculum"]):
            phrase = f"{intensifier} {phrase}"
        parts.append(phrase)

    # Occasionally add a positive slang/ending
    if random.random() < 0.3:
        parts.append(random.choice(SLANG_POS))

    # Occasionally add a minor mixed clause that still leaves overall sentiment positive
    # (e.g. "Teaching was great, although the workload was quite demanding.")
    if random.random() < 0.2:
        parts.append("Although the workload was somewhat demanding, the overall experience was fantastic.")

    body = " ".join(p.strip() for p in parts if p.strip())
    full_text = f"{opener} {body}".strip() if opener else body
    
    # Positive rating: 4 or 5 stars (occasional 3)
    rating = random.choices([4, 5, 3], weights=[0.45, 0.50, 0.05])[0]
    return full_text, rating


def generate_negative_feedback() -> tuple[str, int]:
    opener = random.choice(OPENERS)
    intensifier = random.choice(INTENSIFIERS_NEG)
    
    parts = []
    # Pick 2 or 3 negative aspects
    aspect_pools = [NEG_TEACHING, NEG_DIFFICULTY, NEG_SYLLABUS, NEG_EXPERIENCE, NEG_GRADING, NEG_FACILITIES]
    chosen_pools = random.sample(aspect_pools, k=random.choice([2, 3]))
    for pool in chosen_pools:
        phrase = random.choice(pool)
        if random.random() < 0.35 and not any(phrase.startswith(w) for w in ["the", "curriculum"]):
            phrase = f"{intensifier} {phrase}"
        parts.append(phrase)

    # Occasionally add negative slang
    if random.random() < 0.3:
        parts.append(random.choice(SLANG_NEG))

    # Occasionally add a mixed contrast clause
    # (e.g. "The syllabus sounded interesting, but the disorganized lectures and harsh exams ruined it.")
    if random.random() < 0.2:
        parts.append("Even though the subject itself has potential, the poor execution made it frustrating.")

    body = " ".join(p.strip() for p in parts if p.strip())
    full_text = f"{opener} {body}".strip() if opener else body
    
    # Negative rating: 1 or 2 stars (occasional 3)
    rating = random.choices([1, 2, 3], weights=[0.48, 0.47, 0.05])[0]
    return full_text, rating


def generate_neutral_feedback() -> tuple[str, int]:
    opener = random.choice(OPENERS)
    
    # Combine 2 neutral phrases
    phrases = random.sample(NEUTRAL_PHRASES, k=2)
    parts = list(phrases)
    
    if random.random() < 0.25:
        parts.append(random.choice(SLANG_NEU))

    body = " ".join(p.strip() for p in parts if p.strip())
    full_text = f"{opener} {body}".strip() if opener else body
    
    # Neutral rating: predominantly 3 stars (occasional 2 or 4)
    rating = random.choices([3, 2, 4], weights=[0.80, 0.10, 0.10])[0]
    return full_text, rating


def generate_dataset(total_records: int = 2400) -> List[dict]:
    """Generate synthetic dataset with specified sentiment distribution:

    ~40% positive, ~35% negative, ~25% neutral.
    """
    random.seed(42)  # Deterministic seed for reproducible evaluation
    
    pos_count = int(total_records * 0.40)  # ~960
    neg_count = int(total_records * 0.35)  # ~840
    neu_count = total_records - pos_count - neg_count  # ~600

    records: List[dict] = []

    # Generate Positive
    for _ in range(pos_count):
        text, rating = generate_positive_feedback()
        course = random.choice(COURSES_LIST)
        faculty = random.choice(FACULTY_LIST)
        records.append({
            "text": text,
            "faculty": faculty,
            "course": f"{course['code']} - {course['name']}",
            "rating": rating,
            "true_label": "Positive",
        })

    # Generate Negative
    for _ in range(neg_count):
        text, rating = generate_negative_feedback()
        course = random.choice(COURSES_LIST)
        faculty = random.choice(FACULTY_LIST)
        records.append({
            "text": text,
            "faculty": faculty,
            "course": f"{course['code']} - {course['name']}",
            "rating": rating,
            "true_label": "Negative",
        })

    # Generate Neutral
    for _ in range(neu_count):
        text, rating = generate_neutral_feedback()
        course = random.choice(COURSES_LIST)
        faculty = random.choice(FACULTY_LIST)
        records.append({
            "text": text,
            "faculty": faculty,
            "course": f"{course['code']} - {course['name']}",
            "rating": rating,
            "true_label": "Neutral",
        })

    # Shuffle to intermix categories
    random.shuffle(records)
    return records


def main() -> None:
    print(f"Generating 2,400 synthetic feedback rows...")
    records = generate_dataset(total_records=2400)

    with open(CSV_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=["text", "faculty", "course", "rating", "true_label"]
        )
        writer.writeheader()
        writer.writerows(records)

    print(f"Successfully generated {len(records)} records at: {CSV_FILE}")
    pos = sum(1 for r in records if r["true_label"] == "Positive")
    neg = sum(1 for r in records if r["true_label"] == "Negative")
    neu = sum(1 for r in records if r["true_label"] == "Neutral")
    print(f"Distribution: Positive={pos} ({pos/len(records):.1%}), Negative={neg} ({neg/len(records):.1%}), Neutral={neu} ({neu/len(records):.1%})")


if __name__ == "__main__":
    main()
