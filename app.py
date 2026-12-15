from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
from pathlib import Path

BASE = Path(__file__).resolve().parent
DB = BASE / "instance" / "esports_manager.db"
app = Flask(__name__)
app.secret_key = "esports-manager-demo-key"

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    return con

def all_rows(sql, params=()):
    with db() as con:
        return con.execute(sql, params).fetchall()

def run(sql, params=()):
    with db() as con:
        cur = con.execute(sql, params)
        con.commit()
        return cur.lastrowid

@app.route("/")
def dashboard():
    stats = all_rows("""
      SELECT
       (SELECT COUNT(*) FROM teams) teams,
       (SELECT COUNT(*) FROM players) players,
       (SELECT COUNT(*) FROM games) games,
       (SELECT COUNT(*) FROM tournaments) tournaments,
       (SELECT COUNT(*) FROM match_results) results
    """)[0]
    upcoming = all_rows("""
      SELECT t.*, g.game_name FROM tournaments t
      JOIN games g ON t.game_id=g.game_id
      ORDER BY t.start_date DESC LIMIT 6
    """)
    leaderboard = all_rows("""
      SELECT tm.team_name, SUM(mr.points) total_points, SUM(mr.wins) total_wins
      FROM teams tm LEFT JOIN match_results mr ON tm.team_id=mr.team_id
      GROUP BY tm.team_id ORDER BY total_points DESC, total_wins DESC LIMIT 5
    """)
    return render_template("dashboard.html", stats=stats, upcoming=upcoming, leaderboard=leaderboard)

@app.route("/teams", methods=["GET","POST"])
def teams():
    if request.method == "POST":
        name=request.form["team_name"].strip()
        tag=request.form["team_tag"].strip().upper()
        region=request.form["region"].strip()
        if not name or not tag:
            flash("กรุณากรอกชื่อทีมและ Team Tag", "error")
        else:
            try:
                run("INSERT INTO teams(team_name,team_tag,region) VALUES (?,?,?)",(name,tag,region))
                flash("เพิ่มทีมเรียบร้อยแล้ว","success")
            except sqlite3.IntegrityError:
                flash("Team Tag นี้มีอยู่แล้ว","error")
        return redirect(url_for("teams"))
    rows=all_rows("SELECT * FROM teams ORDER BY team_name")
    return render_template("teams.html", teams=rows)

@app.post("/teams/<int:team_id>/delete")
def delete_team(team_id):
    try:
        run("DELETE FROM teams WHERE team_id=?",(team_id,))
        flash("ลบทีมเรียบร้อยแล้ว","success")
    except sqlite3.IntegrityError:
        flash("ไม่สามารถลบทีมที่มีผู้เล่นหรือผลการแข่งขันเชื่อมอยู่ได้","error")
    return redirect(url_for("teams"))

@app.route("/players", methods=["GET","POST"])
def players():
    if request.method=="POST":
        data=(request.form["player_name"].strip(),request.form["game_id"],request.form.get("team_id") or None,
              request.form["role"].strip(),request.form["join_date"] or None)
        if not data[0] or not data[1]:
            flash("กรุณากรอกชื่อผู้เล่นและเลือกเกม","error")
        else:
            run("INSERT INTO players(player_name,game_id,team_id,role,join_date) VALUES (?,?,?,?,?)",data)
            flash("เพิ่มผู้เล่นเรียบร้อยแล้ว","success")
        return redirect(url_for("players"))
    rows=all_rows("""SELECT p.*,g.game_name,t.team_name FROM players p
                     JOIN games g ON p.game_id=g.game_id LEFT JOIN teams t ON p.team_id=t.team_id
                     ORDER BY p.player_name""")
    teams_data=all_rows("SELECT * FROM teams ORDER BY team_name")
    games_data=all_rows("SELECT * FROM games ORDER BY game_name")
    return render_template("players.html",players=rows,teams=teams_data,games=games_data)

@app.route("/games", methods=["GET","POST"])
def games():
    if request.method=="POST":
        data=(request.form["game_name"].strip(),request.form["genre"].strip(),request.form["platform"].strip())
        if not data[0]:
            flash("กรุณากรอกชื่อเกม","error")
        else:
            try:
                run("INSERT INTO games(game_name,genre,platform) VALUES (?,?,?)",data)
                flash("เพิ่มเกมเรียบร้อยแล้ว","success")
            except sqlite3.IntegrityError:
                flash("มีชื่อเกมนี้อยู่แล้ว","error")
        return redirect(url_for("games"))
    rows=all_rows("SELECT * FROM games ORDER BY game_name")
    return render_template("games.html",games=rows)

@app.post("/games/<int:game_id>/delete")
def delete_game(game_id):
    try:
        run("DELETE FROM games WHERE game_id=?",(game_id,))
        flash("ลบเกมเรียบร้อยแล้ว","success")
    except sqlite3.IntegrityError:
        flash("ไม่สามารถลบเกมที่มีผู้เล่นหรือรายการแข่งขันเชื่อมอยู่ได้","error")
    return redirect(url_for("games"))

@app.route("/tournaments", methods=["GET","POST"])
def tournaments():
    if request.method=="POST":
        data=(request.form["tournament_name"].strip(),request.form["game_id"],request.form["start_date"],
              request.form["end_date"] or None,request.form["location"].strip(),request.form["status"])
        if not data[0] or not data[1] or not data[2]:
            flash("กรุณากรอกชื่อรายการ เกม และวันเริ่มแข่งขัน","error")
        else:
            run("""INSERT INTO tournaments(tournament_name,game_id,start_date,end_date,location,status)
                   VALUES (?,?,?,?,?,?)""",data)
            flash("เพิ่มรายการแข่งขันเรียบร้อยแล้ว","success")
        return redirect(url_for("tournaments"))
    rows=all_rows("""SELECT t.*,g.game_name FROM tournaments t JOIN games g ON t.game_id=g.game_id
                     ORDER BY t.start_date DESC""")
    games_data=all_rows("SELECT * FROM games ORDER BY game_name")
    return render_template("tournaments.html",tournaments=rows,games=games_data)

@app.post("/tournaments/<int:tournament_id>/delete")
def delete_tournament(tournament_id):
    try:
        run("DELETE FROM tournaments WHERE tournament_id=?",(tournament_id,))
        flash("ลบรายการแข่งขันเรียบร้อยแล้ว","success")
    except sqlite3.IntegrityError:
        flash("ไม่สามารถลบรายการที่มีผลการแข่งขันเชื่อมอยู่ได้","error")
    return redirect(url_for("tournaments"))

@app.route("/results", methods=["GET","POST"])
def results():
    if request.method=="POST":
        data=(request.form["tournament_id"],request.form["team_id"],request.form["rank"] or None,
              request.form["points"],request.form["wins"],request.form["losses"])
        try:
            run("""INSERT INTO match_results(tournament_id,team_id,rank,points,wins,losses)
                   VALUES (?,?,?,?,?,?)""",data)
            flash("บันทึกผลการแข่งขันเรียบร้อยแล้ว","success")
        except sqlite3.IntegrityError:
            flash("ทีมนี้มีผลในรายการแข่งขันนี้แล้ว หรือข้อมูลอ้างอิงไม่ถูกต้อง","error")
        return redirect(url_for("results"))
    rows=all_rows("""SELECT mr.*,t.tournament_name,tm.team_name FROM match_results mr
                     JOIN tournaments t ON mr.tournament_id=t.tournament_id
                     JOIN teams tm ON mr.team_id=tm.team_id
                     ORDER BY t.start_date DESC,mr.rank""")
    tourneys=all_rows("SELECT * FROM tournaments ORDER BY start_date DESC")
    teams_data=all_rows("SELECT * FROM teams ORDER BY team_name")
    return render_template("results.html",results=rows,tournaments=tourneys,teams=teams_data)

@app.post("/results/<int:result_id>/delete")
def delete_result(result_id):
    run("DELETE FROM match_results WHERE result_id=?",(result_id,))
    flash("ลบผลการแข่งขันเรียบร้อยแล้ว","success")
    return redirect(url_for("results"))

@app.route("/reports")
def reports():
    games_summary=all_rows("""SELECT g.game_name,COUNT(DISTINCT p.player_id) players,
                       COUNT(DISTINCT t.tournament_id) tournaments
                       FROM games g LEFT JOIN players p ON g.game_id=p.game_id
                       LEFT JOIN tournaments t ON g.game_id=t.game_id
                       GROUP BY g.game_id ORDER BY players DESC""")
    leaderboard=all_rows("""SELECT tm.team_name,tm.team_tag,COALESCE(SUM(mr.points),0) points,
                       COALESCE(SUM(mr.wins),0) wins,COUNT(mr.result_id) events
                       FROM teams tm LEFT JOIN match_results mr ON tm.team_id=mr.team_id
                       GROUP BY tm.team_id ORDER BY points DESC,wins DESC""")
    return render_template("reports.html",games_summary=games_summary,leaderboard=leaderboard)

if __name__=="__main__":
    DB.parent.mkdir(exist_ok=True)
    app.run(debug=True)
