from flask import Flask, render_template, request, jsonify
import pandas as pd
import re
import os


app = Flask(__name__)


# ============================================================
# CONFIGURATION
# ============================================================

CSV_FILE = "job_market_skill_demand_eda (1).csv"


# ============================================================
# DATASET LOADING
# ============================================================

def load_dataset():

    if not os.path.exists(CSV_FILE):

        print("=" * 70)
        print("DATASET ERROR")
        print("=" * 70)
        print("CSV file not found:")
        print(CSV_FILE)
        print("=" * 70)

        return pd.DataFrame()

    try:

        data = pd.read_csv(CSV_FILE)

        # Remove unwanted spaces from column names
        data.columns = (
            data.columns
            .astype(str)
            .str.strip()
        )

        # Remove BOM if present
        data.columns = [
            column.replace("\ufeff", "")
            for column in data.columns
        ]

        # Clean string columns
        for column in data.columns:

            if data[column].dtype == "object":

                data[column] = (
                    data[column]
                    .astype(str)
                    .str.strip()
                )

                data[column] = (
                    data[column]
                    .replace(
                        ["nan", "NaN", "None", ""],
                        pd.NA
                    )
                )

        print("=" * 70)
        print("JOB MARKET SKILL DEMAND ANALYZER")
        print("=" * 70)
        print("Dataset loaded successfully!")
        print("Rows:", len(data))
        print("Columns:", data.columns.tolist())
        print("=" * 70)

        return data

    except Exception as error:

        print("=" * 70)
        print("DATASET LOADING ERROR")
        print("=" * 70)
        print(error)
        print("=" * 70)

        return pd.DataFrame()


df = load_dataset()


# ============================================================
# BASIC HELPERS
# ============================================================

def clean_text(value):

    if value is None:
        return ""

    if pd.isna(value):
        return ""

    return str(value).strip()


def safe_list(values):

    result = []

    for value in values:

        value = clean_text(value)

        if value:
            result.append(value)

    return result


# ============================================================
# JOB TITLES
# ============================================================

def get_job_titles():

    if (
        df.empty
        or "job_title" not in df.columns
    ):
        return []

    values = (
        df["job_title"]
        .dropna()
        .astype(str)
        .str.strip()
    )

    values = values[
        values != ""
    ]

    return sorted(
        values.unique().tolist(),
        key=lambda x: x.lower()
    )


# ============================================================
# INDUSTRIES
# ============================================================

def get_industries():

    if (
        df.empty
        or "industry" not in df.columns
    ):
        return []

    values = (
        df["industry"]
        .dropna()
        .astype(str)
        .str.strip()
    )

    values = values[
        values != ""
    ]

    return sorted(
        values.unique().tolist(),
        key=lambda x: x.lower()
    )


# ============================================================
# LOCATIONS
# ============================================================

def get_locations():

    if (
        df.empty
        or "location" not in df.columns
    ):
        return []

    values = (
        df["location"]
        .dropna()
        .astype(str)
        .str.strip()
    )

    values = values[
        values != ""
    ]

    # Remove duplicates
    unique_locations = values.unique().tolist()

    # Sort locations
    unique_locations = sorted(
        unique_locations,
        key=lambda x: x.lower()
    )

    return unique_locations


# ============================================================
# SKILLS LIST
# ============================================================

def get_skills_list():

    if (
        df.empty
        or "skills_required" not in df.columns
    ):
        return []

    skills = set()

    for value in df["skills_required"].dropna():

        parts = re.split(
            r"[,;|]+",
            str(value)
        )

        for skill in parts:

            skill = skill.strip()

            if skill:
                skills.add(skill)

    return sorted(
        skills,
        key=lambda x: x.lower()
    )


# ============================================================
# SKILL FREQUENCY
# ============================================================

def skill_frequency():

    if (
        df.empty
        or "skills_required" not in df.columns
    ):
        return {}

    counts = {}

    for value in df["skills_required"].dropna():

        parts = re.split(
            r"[,;|]+",
            str(value)
        )

        for skill in parts:

            skill = skill.strip()

            if not skill:
                continue

            key = skill.lower()

            if key not in counts:

                counts[key] = {
                    "name": skill,
                    "count": 0
                }

            counts[key]["count"] += 1

    sorted_skills = sorted(
        counts.values(),
        key=lambda item: item["count"],
        reverse=True
    )

    return {
        item["name"]: item["count"]
        for item in sorted_skills
    }


# ============================================================
# SALARY HELPER
# ============================================================

def get_salary_stats(data):

    average_salary = 0
    min_salary = 0
    max_salary = 0

    if (
        data.empty
        or "salary_usd" not in data.columns
    ):
        return (
            average_salary,
            min_salary,
            max_salary
        )

    salary = pd.to_numeric(
        data["salary_usd"],
        errors="coerce"
    ).dropna()

    if len(salary) == 0:

        return (
            average_salary,
            min_salary,
            max_salary
        )

    average_salary = round(
        float(salary.mean()),
        2
    )

    min_salary = round(
        float(salary.min()),
        2
    )

    max_salary = round(
        float(salary.max()),
        2
    )

    return (
        average_salary,
        min_salary,
        max_salary
    )


# ============================================================
# EXPERIENCE HELPER
# ============================================================

def get_average_experience(data):

    if (
        data.empty
        or "experience_years" not in data.columns
    ):
        return 0

    experience = pd.to_numeric(
        data["experience_years"],
        errors="coerce"
    ).dropna()

    if len(experience) == 0:
        return 0

    return round(
        float(experience.mean()),
        2
    )


# ============================================================
# CAREER ANALYSIS
# ============================================================

def calculate_career_result(
    target_role,
    user_skills,
    experience
):

    target_role = clean_text(
        target_role
    )

    # --------------------------------------------------------
    # FIND ROLE
    # --------------------------------------------------------

    role_df = pd.DataFrame()

    if (
        not df.empty
        and "job_title" in df.columns
        and target_role
    ):

        role_series = (
            df["job_title"]
            .astype(str)
            .str.strip()
        )

        role_df = df[
            role_series.str.lower()
            == target_role.lower()
        ].copy()

        # Partial match
        if role_df.empty:

            role_df = df[
                role_series.str.lower()
                .str.contains(
                    re.escape(
                        target_role.lower()
                    ),
                    na=False
                )
            ].copy()

    # --------------------------------------------------------
    # REQUIRED SKILLS
    # --------------------------------------------------------

    required_skill_map = {}

    if (
        not role_df.empty
        and "skills_required" in role_df.columns
    ):

        for value in role_df[
            "skills_required"
        ].dropna():

            parts = re.split(
                r"[,;|]+",
                str(value)
            )

            for skill in parts:

                skill = skill.strip()

                if not skill:
                    continue

                key = skill.lower()

                if key not in required_skill_map:

                    required_skill_map[key] = skill

    required_skills = list(
        required_skill_map.values()
    )

    # --------------------------------------------------------
    # USER SKILLS
    # --------------------------------------------------------

    if not isinstance(
        user_skills,
        list
    ):

        user_skills = []

    user_skills = [
        clean_text(skill)
        for skill in user_skills
        if clean_text(skill)
    ]

    normalized_user_skills = [
        skill.lower()
        for skill in user_skills
    ]

    # --------------------------------------------------------
    # MATCH SKILLS
    # --------------------------------------------------------

    matched_skills = []
    missing_skills = []

    for required_skill in required_skills:

        required_lower = (
            required_skill.lower()
        )

        found = False

        for user_skill in normalized_user_skills:

            if (
                required_lower == user_skill
                or required_lower in user_skill
                or user_skill in required_lower
            ):

                found = True
                break

        if found:

            matched_skills.append(
                required_skill
            )

        else:

            missing_skills.append(
                required_skill
            )

    # --------------------------------------------------------
    # FALLBACK SKILLS
    # --------------------------------------------------------

    if not required_skills:

        required_skills = get_skills_list()[:10]

        matched_skills = []
        missing_skills = []

        for skill in required_skills:

            skill_lower = skill.lower()

            if any(
                skill_lower == user_skill.lower()
                for user_skill in user_skills
            ):

                matched_skills.append(
                    skill
                )

            else:

                missing_skills.append(
                    skill
                )

    # --------------------------------------------------------
    # SKILL SCORE
    # --------------------------------------------------------

    if required_skills:

        skill_score = (
            len(matched_skills)
            /
            len(required_skills)
        ) * 100

    else:

        skill_score = 0

    # --------------------------------------------------------
    # EXPERIENCE SCORE
    # --------------------------------------------------------

    average_required_experience = (
        get_average_experience(role_df)
    )

    try:

        experience = float(
            experience
        )

    except Exception:

        experience = 0

    experience = max(
        experience,
        0
    )

    if average_required_experience <= 0:

        experience_score = 100

    elif (
        experience
        >= average_required_experience
    ):

        experience_score = 100

    else:

        experience_score = (
            experience
            /
            average_required_experience
        ) * 100

        experience_score = min(
            experience_score,
            100
        )

    # --------------------------------------------------------
    # FINAL SCORE
    # --------------------------------------------------------

    final_score = (
        skill_score * 0.75
        +
        experience_score * 0.25
    )

    final_score = round(
        min(
            max(
                final_score,
                0
            ),
            100
        ),
        1
    )

    # --------------------------------------------------------
    # RECOMMENDATION
    # --------------------------------------------------------

    if final_score >= 80:

        recommendation = "Excellent Match"

        message = (
            "Your skills and experience are strongly "
            "aligned with this job role."
        )

    elif final_score >= 60:

        recommendation = "Good Match"

        message = (
            "You have a good foundation. Developing "
            "the missing skills can improve your "
            "career opportunities."
        )

    elif final_score >= 40:

        recommendation = "Moderate Match"

        message = (
            "You have some relevant skills, but "
            "additional preparation is recommended."
        )

    else:

        recommendation = "Needs Improvement"

        message = (
            "Focus on the recommended skills to "
            "improve your suitability for this role."
        )

    # --------------------------------------------------------
    # SALARY
    # --------------------------------------------------------

    (
        average_salary,
        min_salary,
        max_salary
    ) = get_salary_stats(role_df)

    # --------------------------------------------------------
    # ROLE EXPERIENCE
    # --------------------------------------------------------

    role_average_experience = (
        get_average_experience(
            role_df
        )
    )

    # --------------------------------------------------------
    # JOB COUNT
    # --------------------------------------------------------

    role_job_count = len(
        role_df
    )

    # --------------------------------------------------------
    # RESULT
    # --------------------------------------------------------

    return {

        "job_role": target_role,

        "experience": experience,

        "selected_skills":
            user_skills,

        "required_skills":
            required_skills,

        "matched_skills":
            matched_skills,

        "missing_skills":
            missing_skills,

        "skill_score":
            round(
                skill_score,
                1
            ),

        "experience_score":
            round(
                experience_score,
                1
            ),

        "final_score":
            final_score,

        "recommendation":
            recommendation,

        "message":
            message,

        "average_salary":
            average_salary,

        "min_salary":
            min_salary,

        "max_salary":
            max_salary,

        "role_average_experience":
            role_average_experience,

        "role_job_count":
            role_job_count
    }


# ============================================================
# DASHBOARD
# ============================================================

@app.route("/")
@app.route("/dashboard")
def home():

    total_jobs = len(df)

    total_roles = (
        int(
            df["job_title"]
            .nunique()
        )
        if "job_title" in df.columns
        else 0
    )

    total_skills = len(
        get_skills_list()
    )

    total_industries = (
        int(
            df["industry"]
            .nunique()
        )
        if "industry" in df.columns
        else 0
    )

    total_locations = (
        int(
            df["location"]
            .nunique()
        )
        if "location" in df.columns
        else 0
    )

    # --------------------------------------------------------
    # JOB ROLES
    # --------------------------------------------------------

    if "job_title" in df.columns:

        counts = (
            df["job_title"]
            .dropna()
            .value_counts()
            .head(10)
        )

        job_labels = safe_list(
            counts.index.tolist()
        )

        job_values = [
            int(value)
            for value in counts.values.tolist()
        ]

    else:

        job_labels = []
        job_values = []

    # --------------------------------------------------------
    # INDUSTRIES
    # --------------------------------------------------------

    if "industry" in df.columns:

        counts = (
            df["industry"]
            .dropna()
            .value_counts()
            .head(10)
        )

        industry_labels = safe_list(
            counts.index.tolist()
        )

        industry_values = [
            int(value)
            for value in counts.values.tolist()
        ]

    else:

        industry_labels = []
        industry_values = []

    # --------------------------------------------------------
    # REMOTE OPTIONS
    # --------------------------------------------------------

    if "remote_option" in df.columns:

        counts = (
            df["remote_option"]
            .dropna()
            .value_counts()
        )

        remote_labels = safe_list(
            counts.index.tolist()
        )

        remote_values = [
            int(value)
            for value in counts.values.tolist()
        ]

    else:

        remote_labels = []
        remote_values = []

    # --------------------------------------------------------
    # COMPANY SIZE
    # --------------------------------------------------------

    if "company_size" in df.columns:

        counts = (
            df["company_size"]
            .dropna()
            .value_counts()
        )

        company_labels = safe_list(
            counts.index.tolist()
        )

        company_values = [
            int(value)
            for value in counts.values.tolist()
        ]

    else:

        company_labels = []
        company_values = []

    # --------------------------------------------------------
    # SALARY
    # --------------------------------------------------------

    (
        average_salary,
        min_salary,
        max_salary
    ) = get_salary_stats(df)

    # --------------------------------------------------------
    # EXPERIENCE
    # --------------------------------------------------------

    average_experience = (
        get_average_experience(df)
    )

    # --------------------------------------------------------
    # SKILLS
    # --------------------------------------------------------

    skill_counts = skill_frequency()

    top_skills = list(
        skill_counts.keys()
    )[:10]

    top_skill_values = [
        int(
            skill_counts[skill]
        )
        for skill in top_skills
    ]

    # --------------------------------------------------------
    # DROPDOWN DATA
    # --------------------------------------------------------

    job_titles = get_job_titles()
    industries = get_industries()
    locations = get_locations()
    skills = get_skills_list()

    print(
        "Locations loaded:",
        len(locations)
    )

    # --------------------------------------------------------
    # RENDER
    # --------------------------------------------------------

    return render_template(

        "index.html",

        total_jobs=total_jobs,

        total_roles=total_roles,

        total_skills=total_skills,

        total_industries=
            total_industries,

        total_locations=
            total_locations,

        average_salary=
            average_salary,

        min_salary=
            min_salary,

        max_salary=
            max_salary,

        average_experience=
            average_experience,

        job_labels=
            job_labels,

        job_values=
            job_values,

        industry_labels=
            industry_labels,

        industry_values=
            industry_values,

        remote_labels=
            remote_labels,

        remote_values=
            remote_values,

        company_labels=
            company_labels,

        company_values=
            company_values,

        top_skills=
            top_skills,

        top_skill_values=
            top_skill_values,

        job_titles=
            job_titles,

        industries=
            industries,

        locations=
            locations,

        skills=
            skills
    )


# ============================================================
# CAREER ANALYZER
# ============================================================

@app.route(
    "/career",
    methods=["GET", "POST"]
)
def career():

    if request.method == "POST":

        target_role = request.form.get(
            "job_role",
            ""
        ).strip()

        experience_text = request.form.get(
            "experience",
            "0"
        ).strip()

        selected_skills = (
            request.form.getlist(
                "skills"
            )
        )

        # ----------------------------------------------------
        # VALIDATE ROLE
        # ----------------------------------------------------

        if not target_role:

            return render_template(

                "career.html",

                job_titles=
                    get_job_titles(),

                skills=
                    get_skills_list(),

                error=
                    "Please select a target job role."
            )

        # ----------------------------------------------------
        # EXPERIENCE
        # ----------------------------------------------------

        try:

            experience = float(
                experience_text
            )

        except Exception:

            experience = 0

        experience = max(
            experience,
            0
        )

        # ----------------------------------------------------
        # ANALYZE
        # ----------------------------------------------------

        result = calculate_career_result(

            target_role,

            selected_skills,

            experience
        )

        # ----------------------------------------------------
        # RESULT
        # ----------------------------------------------------

        return render_template(

            "career_result.html",

            job_role=
                result["job_role"],

            experience=
                result["experience"],

            selected_skills=
                result["selected_skills"],

            required_skills=
                result["required_skills"],

            matched_skills=
                result["matched_skills"],

            missing_skills=
                result["missing_skills"],

            skill_score=
                result["skill_score"],

            experience_score=
                result["experience_score"],

            final_score=
                result["final_score"],

            recommendation=
                result["recommendation"],

            message=
                result["message"],

            average_salary=
                result["average_salary"],

            min_salary=
                result["min_salary"],

            max_salary=
                result["max_salary"],

            role_average_experience=
                result[
                    "role_average_experience"
                ],

            role_job_count=
                result[
                    "role_job_count"
                ]
        )

    # --------------------------------------------------------
    # GET
    # --------------------------------------------------------

    return render_template(

        "career.html",

        job_titles=
            get_job_titles(),

        skills=
            get_skills_list(),

        error=None
    )


# ============================================================
# CAREER API
# ============================================================

@app.route(
    "/analyze-career",
    methods=["POST"]
)
def analyze_career():

    try:

        data = (
            request.get_json(
                silent=True
            )
            or {}
        )

        target_role = str(
            data.get(
                "target_role",
                ""
            )
        ).strip()

        user_skills = data.get(
            "skills",
            []
        )

        experience = data.get(
            "experience",
            0
        )

        if not target_role:

            return jsonify({

                "success": False,

                "message":
                    "Please select a target job role."

            }), 400

        if not isinstance(
            user_skills,
            list
        ):

            user_skills = []

        try:

            experience = float(
                experience
            )

        except Exception:

            experience = 0

        result = calculate_career_result(

            target_role,

            user_skills,

            experience
        )

        result["success"] = True

        return jsonify(
            result
        )

    except Exception as error:

        return jsonify({

            "success": False,

            "message":
                str(error)

        }), 500


# ============================================================
# SEARCH JOBS
# ============================================================

@app.route("/search-jobs", methods=["GET"])
@app.route("/api/search-jobs", methods=["GET"])
def search_jobs():

    try:

        query = request.args.get("query", "").strip()
        location = request.args.get("location", "").strip()
        industry = request.args.get("industry", "").strip()

        filtered = df.copy()

        # --------------------------------------------
        # SEARCH JOB TITLE
        # --------------------------------------------

        if query:

            if "job_title" in filtered.columns:

                filtered = filtered[
                    filtered["job_title"]
                    .fillna("")
                    .astype(str)
                    .str.contains(
                        query,
                        case=False,
                        na=False,
                        regex=False
                    )
                ]

        # --------------------------------------------
        # SEARCH LOCATION
        # --------------------------------------------

        if location:

            if "location" in filtered.columns:

                filtered = filtered[
                    filtered["location"]
                    .fillna("")
                    .astype(str)
                    .str.contains(
                        location,
                        case=False,
                        na=False,
                        regex=False
                    )
                ]

        # --------------------------------------------
        # SEARCH INDUSTRY
        # --------------------------------------------

        if industry:

            if "industry" in filtered.columns:

                filtered = filtered[
                    filtered["industry"]
                    .fillna("")
                    .astype(str)
                    .str.contains(
                        industry,
                        case=False,
                        na=False,
                        regex=False
                    )
                ]

        # --------------------------------------------
        # LIMIT RESULTS
        # --------------------------------------------

        filtered = filtered.head(100)

        # --------------------------------------------
        # CONVERT DATAFRAME TO JSON
        # --------------------------------------------

        records = []

        for _, row in filtered.iterrows():

            record = {}

            for column in filtered.columns:

                value = row[column]

                if pd.isna(value):

                    record[column] = None

                elif hasattr(value, "item"):

                    try:
                        record[column] = value.item()

                    except Exception:
                        record[column] = str(value)

                else:

                    record[column] = str(value)

            records.append(record)

        # --------------------------------------------
        # RESPONSE
        # --------------------------------------------

        return jsonify({

            "success": True,

            "count": len(records),

            "jobs": records

        })

    except Exception as e:

        print("Search Error:", e)

        return jsonify({

            "success": False,

            "count": 0,

            "jobs": [],

            "message": str(e)

        }), 500
        # ----------------------------------------------------
        # JOB TITLE
        # ----------------------------------------------------

        if (
            query
            and "job_title"
            in filtered.columns
        ):

            filtered = filtered[
                filtered["job_title"]
                .astype(str)
                .str.strip()
                .str.lower()
                .str.contains(
                    re.escape(query),
                    na=False
                )
            ]

        # ----------------------------------------------------
        # LOCATION
        # ----------------------------------------------------

        if (
            location
            and "location"
            in filtered.columns
        ):

            filtered = filtered[
                filtered["location"]
                .astype(str)
                .str.strip()
                .str.lower()
                .str.contains(
                    re.escape(location),
                    na=False
                )
            ]

        # ----------------------------------------------------
        # INDUSTRY
        # ----------------------------------------------------

        if (
            industry
            and "industry"
            in filtered.columns
        ):

            filtered = filtered[
                filtered["industry"]
                .astype(str)
                .str.strip()
                .str.lower()
                .str.contains(
                    re.escape(industry),
                    na=False
                )
            ]

        # ----------------------------------------------------
        # LIMIT
        # ----------------------------------------------------

        filtered = filtered.head(100)

        # ----------------------------------------------------
        # RECORDS
        # ----------------------------------------------------

        records = []

        for _, row in filtered.iterrows():

            record = {}

            for column in filtered.columns:

                value = row[column]

                if pd.isna(value):

                    value = None

                elif hasattr(
                    value,
                    "item"
                ):

                    try:

                        value = value.item()

                    except Exception:

                        value = str(value)

                else:

                    value = str(value)

                record[column] = value

            records.append(
                record
            )

        return jsonify({

            "success": True,

            "count":
                len(records),

            "jobs":
                records

        })

    except Exception as error:

        return jsonify({

            "success": False,

            "message":
                str(error)

        }), 500


# ============================================================
# STATS API
# ============================================================

@app.route("/api/stats")
def api_stats():

    (
        average_salary,
        min_salary,
        max_salary
    ) = get_salary_stats(df)

    return jsonify({

        "total_jobs":
            len(df),

        "total_roles":
            int(
                df["job_title"]
                .nunique()
            )
            if "job_title"
            in df.columns
            else 0,

        "total_skills":
            len(
                get_skills_list()
            ),

        "total_industries":
            int(
                df["industry"]
                .nunique()
            )
            if "industry"
            in df.columns
            else 0,

        "total_locations":
            int(
                df["location"]
                .nunique()
            )
            if "location"
            in df.columns
            else 0,

        "average_salary":
            average_salary,

        "min_salary":
            min_salary,

        "max_salary":
            max_salary,

        "average_experience":
            get_average_experience(df)
    })


# ============================================================
# HEALTH CHECK
# ============================================================

@app.route("/health")
def health():

    return jsonify({

        "status":
            "running",

        "dataset_loaded":
            not df.empty,

        "rows":
            len(df),

        "columns":
            df.columns.tolist(),

        "job_titles":
            len(
                get_job_titles()
            ),

        "industries":
            len(
                get_industries()
            ),

        "locations":
            len(
                get_locations()
            ),

        "skills":
            len(
                get_skills_list()
            )
    })


# ============================================================
# RUN APPLICATION
# ============================================================

if __name__ == "__main__":

    print()

    print("=" * 70)

    print(
        "JOB MARKET SKILL DEMAND ANALYZER"
    )

    print("=" * 70)

    print(
        "Dataset:",
        CSV_FILE
    )

    print(
        "Total Jobs:",
        len(df)
    )

    print(
        "Total Job Roles:",
        len(
            get_job_titles()
        )
    )

    print(
        "Total Skills:",
        len(
            get_skills_list()
        )
    )

    print(
        "Total Industries:",
        len(
            get_industries()
        )
    )

    print(
        "Total Locations:",
        len(
            get_locations()
        )
    )

    print("=" * 70)

    print(
        "Server:"
    )

    print(
        "http://127.0.0.1:5000"
    )

    print()

    print(
        "Dashboard:"
    )

    print(
        "http://127.0.0.1:5000/"
    )

    print()

    print(
        "Career Analyzer:"
    )

    print(
        "http://127.0.0.1:5000/career"
    )

    print()

    print(
        "Health Check:"
    )

    print(
        "http://127.0.0.1:5000/health"
    )

    print("=" * 70)

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )