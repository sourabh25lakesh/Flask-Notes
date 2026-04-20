from flask import Flask, render_template, request, redirect, url_for, flash, send_file
from db import get_db_connection
from weasyprint import HTML
import io

app = Flask(__name__)
app.secret_key = "supersecretkey"


@app.route("/")
def index():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM notes WHERE is_deleted=FALSE ORDER BY id DESC")
    notes = cursor.fetchall()

    cursor.execute("SELECT COUNT(*) as total FROM notes WHERE is_deleted=FALSE")
    count = cursor.fetchone()["total"]

    conn.close()
    return render_template("index.html", notes=notes, count=count)


@app.route("/add", methods=["GET", "POST"])
def add_note():
    if request.method == "POST":
        title = request.form["title"]
        content = request.form["content"]

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("INSERT INTO notes (title, content) VALUES (%s, %s)",(title, content))
        conn.commit()
        conn.close()

        flash("Note added successfully!", "success")
        return redirect(url_for("index"))

    return render_template("add_note.html")


@app.route("/edit/<int:id>", methods=["GET", "POST"])
def edit_note(id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM notes WHERE id=%s AND is_deleted=FALSE",(id,))
    note = cursor.fetchone()

    if not note:
        conn.close()
        return "Note not found", 404

    if request.method == "POST":
        title = request.form["title"]
        content = request.form["content"]

        cursor.execute("UPDATE notes SET title=%s, content=%s WHERE id=%s",(title, content, id))

        conn.commit()
        conn.close()

        flash("Note updated successfully!", "info")
        return redirect(url_for("index"))

    conn.close()
    return render_template("edit_note.html", note=note)


@app.route("/delete/<int:id>", methods=["GET", "POST"])
def delete_note(id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM notes WHERE id=%s AND is_deleted=FALSE",(id,))
    note = cursor.fetchone()

    if not note:
        conn.close()
        return "Note not found", 404

    if request.method == "POST":
        cursor.execute("UPDATE notes SET is_deleted=TRUE WHERE id=%s",(id,))
        conn.commit()
        conn.close()

        flash("Note moved to history!", "danger")
        return redirect(url_for("index"))

    conn.close()
    return render_template("delete_note.html", note=note)


@app.route("/history")
def history():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM notes WHERE is_deleted=TRUE ORDER BY id DESC")
    deleted_notes = cursor.fetchall()

    
    cursor.execute("SELECT COUNT(*) as total FROM notes WHERE is_deleted=TRUE")
    count = cursor.fetchone()["total"]

    conn.close()
    return render_template("history.html", notes=deleted_notes, count=count)


@app.route("/restore/<int:id>", methods=["POST"])
def restore_note(id):
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("UPDATE notes SET is_deleted=FALSE WHERE id=%s", (id,))
    conn.commit()
    conn.close()

    flash("Note restored successfully!", "success")
    return redirect(url_for("history"))


@app.route("/permanent_delete/<int:id>", methods=["POST"])
def permanent_delete(id):
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM notes WHERE id=%s", (id,))

    conn.commit()
    conn.close()

    flash("Note permanently deleted!", "danger")
    return redirect(url_for("history"))


@app.route("/download/<int:id>")
def download_note_txt(id):

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM notes WHERE id=%s AND is_deleted=FALSE", (id,))
    note = cursor.fetchone()
    conn.close()

    if not note:
        return "Note not found", 404
    
    content = f"""
    Title: {note['title']}

    content:
    {note['content']}

    Created At: {note['created_at']}"""

    file = io.BytesIO()
    file.write(content.encode("utf-8"))
    file.seek(0)

    return  send_file(file, as_attachment=True, download_name=f"note_{id}.txt", mimetype="text/plain")


@app.route("/download_pdf/<int:id>")
def download_note_pdf(id):

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM notes WHERE id=%s AND is_deleted=FALSE", (id,))
    note = cursor.fetchone()
    conn.close()

    if not note:
        return "Note not found", 404

    
    html = render_template("pdf_note.html", note=note)

    
    pdf = HTML(string=html).write_pdf()

    
    pdf_file = io.BytesIO(pdf)

    return send_file(
        pdf_file,
        as_attachment=True,
        download_name=f"note_{id}.pdf",
        mimetype="application/pdf"
    )


if __name__ == "__main__":
    app.run(debug=True)
