from flask import Flask, render_template, request, redirect, flash, session
from database import get_connection
import mysql.connector

app = Flask(__name__)
app.secret_key = "diksha123"


# ----------------------------------
# HOME PAGE
# ----------------------------------
@app.route("/")
def home():
    return render_template("index.html")


# ----------------------------------
# REGISTRATION PAGE
# ----------------------------------
@app.route("/register")
def register_page():
    return render_template("registration.html")


@app.route("/register", methods=["POST"])
def register_submit():
    name = request.form["name"]
    email = request.form["email"]
    password = request.form["password"]
    phone = request.form["phone"]
    age = request.form["age"]
    gender = request.form["gender"]
    con = get_connection()
    cur = con.cursor()

    cur.execute("SELECT * FROM patients WHERE email=%s", (email,))
    existing = cur.fetchone()

    if existing:
        flash("Email already exists!", "error")
        con.close()
        return redirect("/register")

    sql = """
        INSERT INTO patients (Name, Email, Password, Phone, Age, Gender)
        VALUES (%s, %s, %s, %s, %s, %s)
    """
    cur.execute(sql, (name, email, password, phone, age, gender))
    con.commit()
    con.close()

    return redirect("/success")


@app.route("/success")
def success_page():
    return render_template("success.html")


# ----------------------------------
# LOGIN
# ----------------------------------
@app.route("/login")
def login_page():
  return render_template("login.html")


@app.route("/login", methods=["POST"])
def login_submit():
    email = request.form["email"]
    password = request.form["password"]

    con = get_connection()
    cur = con.cursor(dictionary=True)
    cur.execute("SELECT * FROM patients WHERE Email=%s AND Password=%s", (email, password))
    patient = cur.fetchone()
    con.close()

    if patient:
        session["Patients_id"] = patient["Patients_id"]
        session["Name"] = patient["Name"]
        return redirect("/dashboard")
    else:
        flash("Invalid Credentials!", "error")
        return redirect("/login")


# ----------------------------------
# DASHBOARD
# ----------------------------------
@app.route("/dashboard")
def dashboard():
    patient_id = session.get("Patients_id")
    name = session.get("Name")

    if not patient_id:
        return redirect("/login")

    con = get_connection()
    cur = con.cursor()

    cur.execute("SELECT COUNT(*) FROM appointments WHERE Patients_id=%s AND Status='booked'", (patient_id,))
    upcoming = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM appointments WHERE Patients_id=%s AND Status='completed'", (patient_id,))
    completed = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM appointments WHERE Patients_id=%s AND Status='cancelled'", (patient_id,))
    cancelled = cur.fetchone()[0]

    con.close()

    return render_template("dashboard.html",
                           name=name,
                           upcoming=upcoming,
                           completed=completed,
                           cancelled=cancelled)
# ----------------------------------
# DOCTOR LIST
# ----------------------------------
@app.route("/doctor_list")
def doctor_list():
    try:
        con = get_connection()
        cur = con.cursor(dictionary=True)

        cur.execute("SELECT * FROM doctors")
        doctors = cur.fetchall()

        con.close()

        return render_template("doctors.html", doctors=doctors)
    except Exception as e:
        print("Doctor List Error:", e)
        return "Something went wrong!"

# ----------------------------------
# BOOK APPOINTMENT (GET)
# ----------------------------------
@app.route("/book_appointment")
def book_appointment_page():
    patient_id = session.get("Patients_id")

    if not patient_id:
        return redirect("/login")

    con = get_connection()
    cur = con.cursor(dictionary=True)

    cur.execute("SELECT Doctor_id, Name FROM doctors")
    doctors = cur.fetchall()

    con.close()

    return render_template("book_appointment.html", doctors=doctors)


# ----------------------------------
# BOOK APPOINTMENT (POST)
# ----------------------------------
@app.route("/book_appointment", methods=["POST"])
def book_appointment_submit():
    patient_id = session.get("Patients_id")
   
    if not patient_id:
        flash("Please login first!", "error")
        return redirect("/login")

    doctor_id = request.form["doctor_id"]
    date = request.form["date"]
    time = request.form["time"]

    con = get_connection()
    cur = con.cursor()

    sql = """
        INSERT INTO appointments (Patients_id, Doctor_id, Date, Time, Status, booked_at)
        VALUES (%s, %s, %s, %s, 'booked', NOW())
    """
    cur.execute(sql, (patient_id, doctor_id, date, time))
    con.commit()
    con.close()

    return redirect("/appointment_success")

# ----------------------------------
# APPOINTMENT SUCCESS PAGE
# ----------------------------------
@app.route("/appointment_success")
def appointment_success():
    return render_template("appointment_success.html")

# ----------------------------------
# MY APPOINTMENTS PAGE
# ----------------------------------
@app.route("/my_appointment")
def my_appointment():
    patient_id = session.get("Patients_id")
    if not patient_id:
        return redirect("/login")

    con = get_connection()
    cur = con.cursor(dictionary=True)

    sql = """
        SELECT a.Appointment_id, a.Date, a.Time, a.Status,
               d.Name AS DoctorName, d.Specialization
        FROM appointments a
        JOIN doctors d ON a.Doctor_id = d.Doctor_id
        WHERE a.Patients_id=%s
        ORDER BY a.Date DESC
    """
    cur.execute(sql, (patient_id,))
    appointments = cur.fetchall()
    con.close()

    return render_template("my_appointment.html", appointments=appointments)
# ----------------------------------
# CANCEL APPOINTMENT
# ----------------------------------
@app.route("/cancel_appointment/<int:appointment_id>")
def cancel_appointment(appointment_id):
    patient_id = session.get("Patients_id")

    if not patient_id:
        return redirect("/login")

    try:
        con = get_connection()
        cur = con.cursor()

        sql = "UPDATE appointments SET Status=%s WHERE Appointment_id=%s AND Patients_id=%s"
        cur.execute(sql, ("cancelled", appointment_id, patient_id))

        con.commit()
        con.close()

        flash("Appointment cancelled successfully!", "success")

    except Exception as e:
        print("Cancel Error:", e)
        flash("Something went wrong!", "error")

    return redirect("/my_appointment")

# -----------------------------------------
# EDIT PROFILE - SHOW FORM
# -----------------------------------------
@app.route("/edit_profile", methods=["GET"])
def edit_profile_page():
    # Check login
    if "Patients_id" not in session:
        return redirect("/login")

    patient_id = session["Patients_id"]

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM patients WHERE Patients_id = %s", (patient_id,))
    patient = cursor.fetchone()

    conn.close()

    return render_template("edit_profile.html", patient=patient)


# -----------------------------------------
# EDIT PROFILE - SAVE CHANGES
# -----------------------------------------
@app.route("/edit_profile", methods=["POST"])
def update_profile():
    if "Patients_id" not in session:
        return redirect("/login")

    patient_id = session["Patients_id"]

    name = request.form["name"]
    email = request.form["email"]
    password = request.form["password"]
    phone = request.form["phone"]
    age = request.form["age"]
    gender = request.form["gender"]

    conn = get_connection()
    cursor = conn.cursor()

    update_query = """
        UPDATE patients 
        SET Name=%s, Email=%s, Password=%s, Phone=%s, Age=%s, Gender=%s
        WHERE Patients_id=%s
    """

    cursor.execute(update_query, (name, email, password, phone, age, gender, patient_id))
    conn.commit()

    conn.close()

    flash("Profile updated successfully!")

    return redirect("/profile?updates=1")  

# ----------------------------------
# PROFILE PAGE
# ----------------------------------
@app.route("/profile")
def profile():
    patient_id = session.get("Patients_id")

    if not patient_id:
        return redirect("/login")

    con = get_connection()
    cur = con.cursor(dictionary=True)

    cur.execute("SELECT * FROM patients WHERE Patients_id=%s", (patient_id,))
    patient = cur.fetchone()

    con.close()

    return render_template("profile.html", patient=patient)

#-------------------------------
# PATIENTS LOGOUT
#------------------------------

@app.route("/logout")
def logout():
    session.clear()      
    return redirect("/login")  

# ----------------------------------
# ADMIN LOGIN
# ----------------------------------
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            "SELECT * FROM admin WHERE Username=%s AND Password=%s",
            (username, password)
        )
        
        admin = cursor.fetchone()
        conn.close()

        # If admin found
        if admin:
            session["Admin_id"] = admin["Admin_id"]
            session["Username"] = admin["Username"]
            return redirect("/admin/dashboard")
        else:
            return render_template("admin_login.html", msg="Invalid Credentials")

    # If method = GET
    return render_template("admin_login.html")

# ----------------------------------
# ADMIN DASHBOARD ROUTE
# ----------------------------------

@app.route("/admin/dashboard")
def admin_dashboard():

    if "Username" not in session:
        return redirect("/admin/login")
    
    username = session["Username"]

    con = get_connection()
    cur = con.cursor()

    # Total Patients
    cur.execute("SELECT COUNT(*) FROM patients")
    total_patients = cur.fetchone()[0]

    # Total Doctors
    cur.execute("SELECT COUNT(*) FROM doctors")
    total_doctors = cur.fetchone()[0]

    # Total Appointments
    cur.execute("SELECT COUNT(*) FROM appointments")
    total_appointments = cur.fetchone()[0]

    return render_template(
        "admin_dashboard.html",
        total_patients=total_patients,
        total_doctors=total_doctors,
        total_appointments=total_appointments,
        username=username
    )

# ----------------------------------
# ADMIN MANAGE DOCTORS ROUTE
# ----------------------------------

@app.route("/admin/doctors")
def manage_doctors():
    if "Admin_id" not in session:
        return redirect("/admin/login")

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM doctors")
    doctors = cursor.fetchall()
    conn.close()

    return render_template("manage_doctors.html", doctors=doctors)

# DELETE DOCTOR

@app.route("/admin/delete_doctor/<int:id>", methods=["POST"])
def delete_doctor(id):
    try:
        conn = get_connection()
        cur = conn.cursor()

        # Step 1: Delete all appointments of this doctor
        cur.execute("DELETE FROM appointments WHERE Doctor_id = %s", (id,))

        # Step 2: Delete the doctor
        cur.execute("DELETE FROM doctors WHERE Doctor_id = %s", (id,))

        conn.commit()
        flash("Doctor deleted successfully!", "success")

    except Exception as e:
        print("Error deleting doctor:", e)
        flash("Error deleting doctor!", "error")

    finally:
        cur.close()
        conn.close()

    return redirect('/admin/doctors')

#ADMIN MANAGE PATIENTS

@app.route('/admin/patients')
def manage_patients():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT Patients_id, Name, Phone, Age, Gender, created_at FROM patients")
    patients = cursor.fetchall()
    return render_template("manage_patients.html", patients=patients)

#DELETE PATIENTS
@app.route('/delete_patient/<int:id>', methods=["POST"])
def delete_patient(id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM appointments WHERE Patients_id=%s", (id,))
    cursor.execute("DELETE FROM patients WHERE Patients_id=%s", (id,))
    conn.commit()
    return render_template("delete_success.html")

#ADMIN MANAGE APPOINTMENTS
@app.route('/admin/appointments')
def manage_appointments():
    conn = get_connection()
    cursor = conn.cursor()
    query = """
        SELECT 
            a.Appointment_id,
            p.Name AS patient_name,
            d.Name AS doctor_name,
            a.Date,
            a.Time,
            a.Status
        FROM appointments a
        JOIN patients p ON a.Patients_id = p.Patients_id
        JOIN doctors d ON a.Doctor_id = d.Doctor_id
        ORDER BY a.Appointment_id DESC
    """
    cursor.execute(query)
    data = cursor.fetchall()
    
    return render_template("manage_appointment.html", appointments=data)

#DELETE APPOINTMENT 
@app.route('/delete-appointment/<int:id>', methods=['POST'])
def delete_appointment(id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM appointments WHERE Appointment_id=%s", (id,))
    conn.commit()
    return render_template('delete_appointment.html')

# ----------------------------------
# ADMIN LOGOUT
# ----------------------------------

@app.route("/admin/logout")
def admin_logout():
    session.clear()   # all session data remove
    return redirect("/admin/login")


#-----------------------------------
# DOCTOR LOGIN
#-----------------------------------

@app.route('/doctor_login')
def doctor_login():
    return render_template("doctor_login.html")


@app.route('/doctor_login', methods=['POST'])
def doctor_login_post():
    email = request.form['email']
    password = request.form['password']

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT Doctor_id, Name FROM doctors WHERE Email=%s AND Password=%s", 
                   (email, password))
    doctor = cursor.fetchone()

    if doctor:
        session['doctor_id'] = doctor[0]
        session['doctor_name'] = doctor[1]
        return redirect(f'/doctor/dashboard/{doctor[0]}')
    else:
        flash("Invalid Email or Password")
        return redirect('/doctor_login')
    
#-----------------------------------
# DOCTOR DASHBOARD
#-----------------------------------

@app.route('/doctor/dashboard/<int:doctor_id>')
def doctor_dashboard(doctor_id):
    
    conn = get_connection()
    cursor = conn.cursor()

    # doctor profile
    cursor.execute("SELECT Name, Specialization, Experience, Phone, Email FROM doctors WHERE Doctor_id=%s", (doctor_id,))
    doctor = cursor.fetchone()

    # count analytics
    cursor.execute("SELECT COUNT(*) FROM appointments WHERE Doctor_id=%s", (doctor_id,))
    total_appointments = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM appointments WHERE Doctor_id=%s AND Status='completed'", (doctor_id,))
    completed = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM appointments WHERE Doctor_id=%s AND Status='cancelled'", (doctor_id,))
    cancelled = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM appointments WHERE Doctor_id=%s AND Date = CURDATE()", (doctor_id,))
    today = cursor.fetchone()[0]

    return render_template(
        "doctor_dashboard.html",
        doctor=doctor,
        total=total_appointments,
        completed=completed,
        cancelled=cancelled,
        today=today,
        doctor_id=doctor_id
    )

#----------------------------------------
# DOCTOR EDIT AND UPDATE PROFILE
#----------------------------------------

@app.route('/doctor/edit-profile/<int:id>')
def edit_doctor_profile(id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT Doctor_id, Name, Specialization, Experience, Phone, Email FROM doctors WHERE Doctor_id=%s", (id,))
    doctor = cursor.fetchone()
    return render_template("doctor_edit_profile.html",doctor=doctor)

@app.route('/doctor/update-profile/<int:id>', methods=['POST'])
def update_doctor_profile(id):
    name = request.form['name']
    specialization = request.form['specialization']
    experience = request.form['experience']
    phone = request.form['phone']
    email = request.form['email']
 
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE doctors 
        SET Name=%s, Specialization=%s, Experience=%s, Phone=%s, Email=%s 
        WHERE Doctor_id=%s
    """, (name, specialization, experience, phone, email, id))
    
    conn.commit()

    return redirect(f"/doctor/update-success/{id}")

#----------------------------
# DOCTOR UPDATE SUCCESSFULLY
#----------------------------

@app.route('/doctor/update-success/<int:doctor_id>')
def update_success(doctor_id):
    return render_template("doctor_update_success.html",doctor_id=doctor_id)

#----------------------------
# DOCTOR MANAGE APPOINTMENTS
#----------------------------

@app.route('/doctor/appointments/<int:doctor_id>')
def doctor_appointments(doctor_id):
    conn = get_connection()
    cursor = conn.cursor()
    query = """
        SELECT a.Appointment_id, p.Name, p.Phone, a.Date, a.Time, a.Status
        FROM appointments a
        JOIN patients p ON a.Patients_id = p.Patients_id
        WHERE a.Doctor_id = %s
        ORDER BY a.Date DESC, a.Time DESC
    """
    cursor.execute(query, (doctor_id,))
    appointments = cursor.fetchall()

    return render_template("doctor_manage_appointments.html", appointments=appointments, doctor_id=doctor_id)

#-----------------------------
# DOCTOR COMPLETE APPOINTMENT
#-----------------------------
@app.route("/doctor/complete/<int:id>", methods=["GET", "POST"])
def complete_appointment(id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT Status FROM appointments WHERE Appointment_id=%s", (id,))
    row = cursor.fetchone()

    if not row:
        return "Invalid Appointment ID"

    status = row[0]

    if status == "cancelled":
        return render_template("message.html",
                               msg="Cannot complete. Patient already cancelled the appointment.")

    if status == "completed":
        return render_template("message.html",
                               msg="This appointment is already completed.")

    cursor.execute("UPDATE appointments SET Status='completed' WHERE Appointment_id=%s", (id,))
    conn.commit()

    return render_template("message.html",
                           msg="Appointment marked as Completed.")

#---------------------------------
# PATIENTS CANCELLED APPOINTMENT
#---------------------------------
@app.route("/patient/cancel/<int:id>", methods=["GET", "POST"])
def patients_cancel_appointment(id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT Status FROM appointments WHERE Appointment_id=%s", (id,))
    row = cursor.fetchone()

    if not row:
        return "Invalid Appointment ID"

    status = row[0]

    if status == "completed":
        return render_template("message.html",
                               msg="Cannot cancel. Doctor already completed this appointment.")

    if status == "cancelled":
        return render_template("message.html",
                               msg="This appointment is already cancelled.")

    cursor.execute("UPDATE appointments SET Status='cancelled' WHERE Appointment_id=%s", (id,))
    conn.commit()

    return render_template("message.html",
                           msg="Appointment cancelled successfully.")

#---------------------------------
# DOCTOR UPDATE APPOINTMENT STATUS
#---------------------------------
@app.route("/doctor/update-appointment/<int:id>", methods=["POST"])
def doctor_update_appointment(id):
    new_status = request.form.get("status")

    conn = get_connection()
    cursor = conn.cursor()

    # Get current status + the doctor_id also
    cursor.execute("SELECT Status, Doctor_id FROM appointments WHERE Appointment_id=%s", (id,))
    row = cursor.fetchone()

    if not row:
        return render_template("message.html", msg="Invalid Appointment ID.", doctor_id=0)

    current_status = row[0]
    doctor_id = row[1]  # ❤ This is important

    # RULES
    if current_status == "cancelled" and new_status == "completed":
        return render_template("message.html",
            msg="You cannot mark this appointment as COMPLETED because the patient has already CANCELLED it.",
            doctor_id=doctor_id
        )

    if current_status == "completed" and new_status == "cancelled":
        return render_template("message.html",
            msg="You cannot CANCEL this appointment because it is already COMPLETED.",
            doctor_id=doctor_id
        )

    if current_status == new_status:
        return render_template("message.html",
            msg=f"No change. Appointment is already {current_status}.",
            doctor_id=doctor_id
        )

    # Update
    cursor.execute("UPDATE appointments SET Status=%s WHERE Appointment_id=%s",
                   (new_status, id))
    conn.commit()

    return render_template("message.html",
                           msg=f"Appointment updated to {new_status.upper()}",
                           doctor_id=doctor_id)

#---------------------------------
# MESSAGE
#---------------------------------

@app.route('/doctor/messages/<int:doctor_id>')
def doctor_messages(doctor_id):
    return render_template("message.html", doctor_id=doctor_id)

#---------------------------------
# DOCTOR LOGOUT
#---------------------------------
@app.route('/doctor/logout')
def doctor_logout():
    session.pop('doctor_id', None)
    session.pop('doctor_name', None)
    return redirect('/doctor_login')

if __name__ == "__main__":
    app.run(debug=True)

