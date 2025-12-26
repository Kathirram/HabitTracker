from flask import Flask, render_template, request, jsonify
from models import init_db, db_session, Habit, Entry
from datetime import datetime, timedelta, date
import calendar

app = Flask(__name__)
init_db()


def week_bounds_from_date(d: date):
    start = d - timedelta(days=d.weekday())  # Monday
    end = start + timedelta(days=6)
    return start, end

def month_bounds_from_date(d: date):
    start = d.replace(day=1)
    last_day = calendar.monthrange(d.year, d.month)[1]
    end = d.replace(day=last_day)
    return start, end


@app.route("/")
def index():
    return render_template("index.html")

@app.route("/analytics")
def analytics_page():
    return render_template("analytics.html")


@app.route("/api/week", methods=["GET"])
def get_week():
    date_str = request.args.get("date")
    base = datetime.strptime(date_str, "%Y-%m-%d").date() if date_str else date.today()

    start, end = week_bounds_from_date(base)
    days = [(start + timedelta(days=i)).isoformat() for i in range(7)]

    habits = []
    for h in db_session.query(Habit).order_by(Habit.id).all():
        row = {"id": h.id, "name": h.name, "entries": {}, "weekly_total": 0}
        for d in days:
            e = db_session.query(Entry).filter_by(habit_id=h.id, date=d).first()
            val = e.count if e else 0
            row["entries"][d] = val
            row["weekly_total"] += val
        habits.append(row)

    daily_sums = []
    for d in days:
        values = db_session.query(Entry.count).filter_by(date=d).all()
        daily_sums.append(sum(v[0] for v in values) if values else 0)

    return jsonify({
        "start": start.isoformat(),
        "end": end.isoformat(),
        "days": days,
        "habits": habits,
        "daily_sums": daily_sums
    })


@app.route("/api/month", methods=["GET"])
def get_month():
    date_str = request.args.get("date")
    base = datetime.strptime(date_str, "%Y-%m-%d").date() if date_str else date.today()

    start, end = month_bounds_from_date(base)

    total_entries = db_session.query(Entry).filter(
        Entry.date >= start.isoformat(),
        Entry.date <= end.isoformat()
    ).all()

    completed = sum(e.count for e in total_entries)
    days_in_month = (end - start).days + 1

    return jsonify({
        "month": base.strftime("%B %Y"),
        "total_days": days_in_month,
        "total_completed": completed,
        "average_per_day": round(completed / days_in_month, 2) if days_in_month else 0
    })


@app.route("/api/search", methods=["GET"])
def search_habits():
    query = request.args.get("q", "").lower()
    habits = db_session.query(Habit).filter(Habit.name.ilike(f"%{query}%")).all()
    return jsonify([{"id": h.id, "name": h.name} for h in habits])


@app.route("/api/habit", methods=["POST"])
def add_habit():
    data = request.json
    name = data.get("name", "").strip()
    if not name:
        return jsonify({"error": "Habit name required"}), 400

    h = Habit(name=name)
    db_session.add(h)
    db_session.commit()
    return jsonify({"id": h.id, "name": h.name})


@app.route("/api/entry", methods=["POST"])
def set_entry():
    data = request.json
    habit_id = data.get("habit_id")
    date_str = data.get("date")
    value = int(data.get("value", 1))

    if not habit_id or not date_str:
        return jsonify({"error": "habit_id and date required"}), 400

    try:
        datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        return jsonify({"error": "Invalid date format"}), 400

    e = db_session.query(Entry).filter_by(habit_id=habit_id, date=date_str).first()
    if e:
        e.count = value
    else:
        db_session.add(Entry(habit_id=habit_id, date=date_str, count=value))

    db_session.commit()
    return jsonify({"success": True})


@app.route("/api/habit/<int:hid>", methods=["DELETE"])
def delete_habit(hid):
    h = db_session.query(Habit).get(hid)
    if not h:
        return jsonify({"error": "Habit not found"}), 404

    db_session.query(Entry).filter_by(habit_id=hid).delete()
    db_session.delete(h)
    db_session.commit()
    return jsonify({"success": True})


@app.route("/api/analytics", methods=["GET"])
def analytics():
    base = date.today()
    start, end = week_bounds_from_date(base)
    days = [(start + timedelta(days=i)).isoformat() for i in range(7)]

    data = []
    for h in db_session.query(Habit).all():
        total = sum(
            e.count for e in db_session.query(Entry)
            .filter(Entry.habit_id == h.id, Entry.date.in_(days))
            .all()
        )
        data.append({
            "habit_id": h.id,
            "name": h.name,
            "weekly_total": total,
            "completion_rate": round(total / 7, 2)
        })

    data.sort(key=lambda x: x["completion_rate"], reverse=True)

    return jsonify({
        "top": data[:3],
        "bottom": data[-3:]
    })

if __name__ == "__main__":
    app.run(debug=True)
