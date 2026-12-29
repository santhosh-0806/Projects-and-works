import os
import sys

sys.path.insert(
    0,
    os.path.dirname(__file__)
)

from flask import (Flask, abort, flash, jsonify, redirect, render_template, request, session, url_for)

from database import (
    fetch_all,
    fetch_one,
    execute
)

from werkzeug.security import (
    check_password_hash
)

from functools import wraps


app = Flask(__name__)

app.secret_key = os.getenv(
    "SECRET_KEY",
    "carboniq-secret"
)


# =====================================================
# AUTH
# =====================================================

def login_required(function):

    @wraps(function)
    def wrapper(*args, **kwargs):

        if "user_id" not in session:
            return redirect(
                url_for("login")
            )

        return function(*args, **kwargs)

    return wrapper



def role_required(*roles):
    """Allow only users whose session role is in the given list."""
    from functools import wraps
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if "user_id" not in session:
                return redirect(url_for("login"))
            if session.get("role") not in roles:
                abort(403)
            return fn(*args, **kwargs)
        return wrapper
    return decorator


def admin_required(function):

    @wraps(function)
    def wrapper(*args, **kwargs):

        if "user_id" not in session:
            return redirect(
                url_for("login")
            )

        if session.get("role") != "admin":

            flash(
                "Administrator access required.",
                "error"
            )

            return redirect(
                url_for("dashboard")
            )

        return function(*args, **kwargs)

    return wrapper


@app.context_processor
def global_context():

    return {
        "current_user":
            session.get("user_name"),

        "current_role":
            session.get("role")
    }


# =====================================================
# LOGIN
# =====================================================


@app.context_processor
def inject_current_role():
    return {
        "current_role": session.get("role"),
        "current_user": session.get("name") or session.get("email"),
    }

@app.route(
    "/login",
    methods=["GET", "POST"]
)
def login():

    if request.method == "POST":

        email = request.form[
            "email"
        ].strip()

        password = request.form[
            "password"
        ]

        user = fetch_one(
            """
            SELECT *
            FROM users
            WHERE email=%s
            AND active=TRUE
            """,
            (email,)
        )

        if (
            user
            and check_password_hash(
                user["password_hash"],
                password
            )
        ):

            session["user_id"] = user["id"]
            session["email"] = user["email"]
            session["name"]  = user["name"]
            session["role"]  = user["role"]

            session["user_name"] = \
                user["name"]

            session["role"] = \
                user["role"]

            return redirect(
                url_for("dashboard")
            )

        flash(
            "Invalid login credentials.",
            "error"
        )

    return render_template(
        "login.html"
    )


@app.route("/logout")
def logout():

    session.clear()

    return redirect(
        url_for("login")
    )


# =====================================================
# DASHBOARD
# =====================================================

@app.route("/")
@login_required
def dashboard():

    stats = fetch_one(
        """
        SELECT

            COUNT(*) AS transactions,

            COALESCE(
                SUM(credits),
                0
            ) AS credits,

            COALESCE(
                SUM(price_usd),
                0
            ) AS volume,

            COALESCE(
                SUM(co2e_tons),
                0
            ) AS co2

        FROM transactions
        """
    )

    recent = fetch_all(
        """
        SELECT *
        FROM transactions
        ORDER BY
            created_at DESC NULLS LAST
        LIMIT 10
        """
    )

    blockchain = fetch_all(
        """
        SELECT
            COALESCE(
                blockchain,
                'Unknown'
            ) AS blockchain,

            COUNT(*) AS transactions,

            COALESCE(
                SUM(credits),
                0
            ) AS credits,

            COALESCE(
                SUM(price_usd),
                0
            ) AS volume

        FROM transactions

        GROUP BY blockchain

        ORDER BY credits DESC
        """
    )

    projects = fetch_all(
        """
        SELECT
            project_name,
            COUNT(*) AS transactions,
            SUM(credits) AS credits,
            SUM(price_usd) AS volume

        FROM transactions

        WHERE project_name IS NOT NULL

        GROUP BY project_name

        ORDER BY credits DESC

        LIMIT 6
        """
    )

    return render_template(
        "dashboard.html",
        stats=stats,
        recent=recent,
        blockchain=blockchain,
        projects=projects
    )


# =====================================================
# TRANSACTIONS

@app.route("/transactions")
@login_required
def transactions():
    search     = (request.args.get("search") or "").strip()
    status     = (request.args.get("status") or "").strip()
    blockchain = (request.args.get("blockchain") or "").strip()
    page       = request.args.get("page", 1, type=int)

    from database import list_transactions, distinct_column

    rows, total, total_pages = list_transactions(
        search=search, status=status, blockchain=blockchain,
        page=page, per_page=25,
    )

    statuses   = distinct_column("status")
    blockchains= distinct_column("blockchain")

    return render_template(
        "transactions.html",
        transactions=rows,
        total=total,
        page=page,
        total_pages=total_pages,
        search=search,
        selected_status=status,
        selected_blockchain=blockchain,
        statuses=statuses,
        blockchains=blockchains,
        current_role=session.get("role"),
    )



@app.route("/transactions/new", methods=["GET", "POST"])
@admin_required
def new_transaction():
    if request.method == "POST":
        try:
            values = transaction_form_values()
            existing = fetch_one(
                "SELECT id FROM transactions WHERE transaction_id=%s",
                (values[0],)
            )
            if existing:
                flash("That transaction ID already exists.", "error")
                return render_template(
                    "transaction_form.html",
                    record=request.form,
                    mode="new"
                )

            execute("""
                INSERT INTO transactions (
                    transaction_id, tx_hash, project_name, blockchain,
                    buyer, credits, price_usd, co2e_tons, status,
                    credit_class, vintage_year, created_at, source
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                    COALESCE(%s::timestamp, NOW()), 'MANUAL_APP'
                )
            """, values)

            flash("Transaction added successfully.", "success")
            return redirect(url_for("transactions"))

        except ValueError as error:
            flash(str(error), "error")
            return render_template(
                "transaction_form.html", record=request.form, mode="new"
            )

    return render_template(
        "transaction_form.html", record={}, mode="new"
    )


@app.route("/transactions/edit/<int:row_id>", methods=["GET", "POST"])
@admin_required
def edit_transaction(row_id):
    existing = fetch_one(
        "SELECT * FROM transactions WHERE id=%s", (row_id,)
    )
    if not existing:
        flash("Transaction not found.", "error")
        return redirect(url_for("transactions"))

    if request.method == "POST":
        try:
            values = transaction_form_values()
            duplicate = fetch_one("""
                SELECT id FROM transactions
                WHERE transaction_id=%s AND id<>%s
            """, (values[0], row_id))

            if duplicate:
                flash("That transaction ID is already used by another record.", "error")
                return render_template(
                    "transaction_form.html",
                    record=request.form, mode="edit", row_id=row_id
                )

            execute("""
                UPDATE transactions SET
                    transaction_id=%s, tx_hash=%s, project_name=%s,
                    blockchain=%s, buyer=%s, credits=%s, price_usd=%s,
                    co2e_tons=%s, status=%s, credit_class=%s,
                    vintage_year=%s,
                    created_at=COALESCE(%s::timestamp, created_at)
                WHERE id=%s
            """, values + (row_id,))

            flash("Transaction updated successfully.", "success")
            return redirect(url_for("transactions"))

        except ValueError as error:
            flash(str(error), "error")
            return render_template(
                "transaction_form.html",
                record=request.form, mode="edit", row_id=row_id
            )

    return render_template(
        "transaction_form.html", record=existing,
        mode="edit", row_id=row_id
    )


@app.route("/transactions/delete/<int:row_id>", methods=["POST"])
@admin_required
def delete_transaction(row_id):
    execute("DELETE FROM transactions WHERE id=%s", (row_id,))
    flash("Transaction deleted.", "success")
    return redirect(url_for("transactions"))


# PROJECTS
# =====================================================

@app.route("/projects")
@login_required
def projects():

    rows = fetch_all(
        """
        SELECT
            p.*,

            COUNT(t.id)
                AS transaction_count,

            COALESCE(
                SUM(t.credits),
                0
            ) AS traded_credits

        FROM projects p

        LEFT JOIN transactions t
        ON t.project_id=p.id

        GROUP BY p.id

        ORDER BY p.created_at DESC
        """
    )

    return render_template(
        "projects.html",
        projects=rows
    )


# =====================================================
# ANALYTICS
# =====================================================

@app.route("/analytics")
@login_required
def analytics():

    daily = fetch_all(
        """
        SELECT

            DATE(created_at) AS day,

            COUNT(*) AS transactions,

            COALESCE(
                SUM(credits),
                0
            ) AS credits,

            COALESCE(
                SUM(price_usd),
                0
            ) AS volume,

            COALESCE(
                SUM(co2e_tons),
                0
            ) AS co2

        FROM transactions

        WHERE created_at IS NOT NULL

        GROUP BY DATE(created_at)

        ORDER BY day
        """
    )

    blockchain = fetch_all(
        """
        SELECT

            COALESCE(
                blockchain,
                'Unknown'
            ) AS blockchain,

            COUNT(*) AS transactions,

            SUM(credits) AS credits,

            SUM(price_usd) AS volume

        FROM transactions

        GROUP BY blockchain

        ORDER BY credits DESC
        """
    )

    return render_template(
        "analytics.html",
        daily=daily,
        blockchain=blockchain
    )


# =====================================================
# BIG DATA
# =====================================================

@app.route("/bigdata")
@login_required
def bigdata():

    analytics = fetch_all(
        """
        SELECT *
        FROM carbon_analytics
        ORDER BY window_start DESC
        LIMIT 50
        """
    )

    return render_template(
        "bigdata.html",
        analytics=analytics
    )


# =====================================================
# API
# =====================================================

@app.route("/api/dashboard")
@login_required
def api_dashboard():

    stats = fetch_one(
        """
        SELECT

            COUNT(*) AS transactions,

            COALESCE(
                SUM(credits),
                0
            ) AS credits,

            COALESCE(
                SUM(price_usd),
                0
            ) AS volume,

            COALESCE(
                SUM(co2e_tons),
                0
            ) AS co2

        FROM transactions
        """
    )

    return jsonify(
        dict(stats)
    )


@app.route("/api/chart/daily")
@login_required
def api_daily():

    rows = fetch_all(
        """
        SELECT

            DATE(created_at) AS day,

            COUNT(*) AS transactions,

            COALESCE(
                SUM(credits),
                0
            ) AS credits,

            COALESCE(
                SUM(price_usd),
                0
            ) AS volume,

            COALESCE(
                SUM(co2e_tons),
                0
            ) AS co2

        FROM transactions

        WHERE created_at IS NOT NULL

        GROUP BY DATE(created_at)

        ORDER BY day
        """
    )

    return jsonify([
        {
            "day":
                str(row["day"]),

            "transactions":
                int(row["transactions"]),

            "credits":
                float(row["credits"]),

            "volume":
                float(row["volume"]),

            "co2":
                float(row["co2"])
        }

        for row in rows
    ])


@app.route("/api/chart/blockchain")
@login_required
def api_blockchain():

    rows = fetch_all(
        """
        SELECT

            COALESCE(
                blockchain,
                'Unknown'
            ) AS blockchain,

            COUNT(*) AS transactions,

            COALESCE(
                SUM(credits),
                0
            ) AS credits

        FROM transactions

        GROUP BY blockchain

        ORDER BY credits DESC
        """
    )

    return jsonify([
        {
            "blockchain":
                row["blockchain"],

            "transactions":
                int(row["transactions"]),

            "credits":
                float(row["credits"])
        }

        for row in rows
    ])


@app.route("/api/live")
@login_required
def api_live():

    rows = fetch_all(
        """
        SELECT

            transaction_id,
            project_name,
            blockchain,
            buyer,
            credits,
            price_usd,
            status,
            created_at

        FROM transactions

        ORDER BY
            created_at DESC NULLS LAST

        LIMIT 15
        """
    )

    return jsonify([
        {
            "transaction_id":
                row["transaction_id"],

            "project_name":
                row["project_name"],

            "blockchain":
                row["blockchain"],

            "buyer":
                row["buyer"],

            "credits":
                float(row["credits"] or 0),

            "price_usd":
                float(row["price_usd"] or 0),

            "status":
                row["status"],

            "created_at":
                str(row["created_at"])
        }

        for row in rows
    ])


@app.errorhandler(403)
def forbidden(_e):
    return render_template("403.html"), 403


if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )
