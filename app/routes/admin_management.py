
from flask import Blueprint, render_template, request, redirect, url_for, flash
from sqlalchemy.exc import IntegrityError

from app.models import db, Faculty, Course, FacultyCourse
from app.routes.auth import login_required

admin_management_bp = Blueprint("admin_management", __name__)


@admin_management_bp.route("/admin/faculty", methods=["GET", "POST"])
@login_required
def manage_faculty():

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        department = request.form.get("department", "").strip()
        title = request.form.get("title", "").strip()

        if not name or not department or not title:
            flash("All fields are required.", "danger")
            return redirect(url_for("admin_management.manage_faculty"))

        if len(name) > 100 or len(department) > 100 or len(title) > 50:
            flash("One or more fields are too long.", "danger")
            return redirect(url_for("admin_management.manage_faculty"))

        new_faculty = Faculty(
            name=name,
            department=department,
            title=title
        )

        try:
            db.session.add(new_faculty)
            db.session.commit()
            flash("Faculty added successfully!", "success")

        except IntegrityError:
            db.session.rollback()
            flash("A faculty member with this name already exists.", "danger")

        return redirect(url_for("admin_management.manage_faculty"))

    faculty_list = Faculty.query.order_by(Faculty.name).all()

    return render_template(
        "manage_faculty.html",
        faculty_list=faculty_list
    )


@admin_management_bp.route("/admin/courses", methods=["GET", "POST"])
@login_required
def manage_courses():

    if request.method == "POST":
        code = request.form.get("code", "").strip().upper()
        name = request.form.get("name", "").strip()
        department = request.form.get("department", "").strip()
        semester = request.form.get("semester", "").strip()

        # Validate inputs
        if not code or not name or not department or not semester:
            flash("All fields are required.", "danger")
            return redirect(url_for("admin_management.manage_courses"))

        if (
            len(code) > 20
            or len(name) > 150
            or len(department) > 100
            or len(semester) > 20
        ):
            flash("One or more fields are too long.", "danger")
            return redirect(url_for("admin_management.manage_courses"))

        # Check whether course code already exists
        existing_course = Course.query.filter_by(code=code).first()

        if existing_course:
            flash("Course code already exists!", "danger")
            return redirect(url_for("admin_management.manage_courses"))

        # Create new course
        new_course = Course(
            code=code,
            name=name,
            department=department,
            semester=semester
        )

        try:
            db.session.add(new_course)
            db.session.commit()
            flash("Course added successfully!", "success")

        except IntegrityError:
            db.session.rollback()
            flash("Unable to add course. Course code may already exist.", "danger")

        return redirect(url_for("admin_management.manage_courses"))

    # Display all courses
    course_list = Course.query.order_by(Course.name).all()

    return render_template(
        "manage_courses.html",
        course_list=course_list
    )



@admin_management_bp.route("/admin/assign-courses", methods=["GET", "POST"])
@login_required
def assign_courses():

    if request.method == "POST":
        faculty_id = request.form.get("faculty_id", type=int)
        course_id = request.form.get("course_id", type=int)

        # Validate selected faculty and course
        faculty = db.session.get(Faculty, faculty_id) if faculty_id else None
        course = db.session.get(Course, course_id) if course_id else None

        if not faculty or not course:
            flash("Please select a valid faculty and course.", "danger")
            return redirect(url_for("admin_management.assign_courses"))

        # Avoid duplicate assignments
        existing = FacultyCourse.query.filter_by(
            faculty_id=faculty_id,
            course_id=course_id
        ).first()

        if existing:
            flash("This course is already assigned to the faculty.", "danger")
            return redirect(url_for("admin_management.assign_courses"))

        assignment = FacultyCourse(
            faculty_id=faculty_id,
            course_id=course_id
        )

        try:
            db.session.add(assignment)
            db.session.commit()
            flash("Course assigned successfully!", "success")

        except IntegrityError:
            db.session.rollback()
            flash("This assignment already exists.", "danger")

        return redirect(url_for("admin_management.assign_courses"))

    faculty_list = Faculty.query.order_by(Faculty.name).all()
    course_list = Course.query.order_by(Course.name).all()

    assignments = (
        db.session.query(FacultyCourse, Faculty, Course)
        .join(Faculty, FacultyCourse.faculty_id == Faculty.id)
        .join(Course, FacultyCourse.course_id == Course.id)
        .order_by(Faculty.name, Course.name)
        .all()
    )

    return render_template(
        "assign_courses.html",
        faculty_list=faculty_list,
        course_list=course_list,
        assignments=assignments
    )

