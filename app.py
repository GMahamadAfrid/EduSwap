
from flask import Flask, render_template, request, redirect, url_for, flash

app = Flask(__name__)
app.secret_key = "eduswap_secret_key"


@app.route('/', methods=['GET', 'POST'])
def home():

    if request.method == 'POST':

        login_id = request.form.get('login_id', '').strip()
        password = request.form.get('password', '')

        if '@' in login_id:
            login_type = 'Email'
        else:
            login_type = 'Mobile Number'

        # Authentication will be connected to your database here.
        flash(f'{login_type} login submitted. Database authentication is not connected yet.')

        return redirect(url_for('home'))

    return render_template('login.html')


@app.route('/profile')
def profile():
    return render_template('profile.html')




@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        account_type = request.form.get('account_type', '')
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip()
        mobile = request.form.get('mobile', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        if account_type not in ['student', 'professional']:
            flash('Please select a valid account type.')
            return redirect(url_for('register'))

        if not all([full_name, email, mobile, password, confirm_password]):
            flash('Please fill in all common fields.')
            return redirect(url_for('register'))

        if password != confirm_password:
            flash('Passwords do not match!')
            return redirect(url_for('register'))

        if len(password) < 8:
            flash('Password must contain at least 8 characters.')
            return redirect(url_for('register'))

        if account_type == 'student':

            student_id = request.form.get('student_id', '').strip()
            college = request.form.get('college', '').strip()
            department = request.form.get('department', '').strip()
            year = request.form.get('year', '')

            if not all([student_id, college, department, year]):
                flash('Please complete all student details.')
                return redirect(url_for('register'))

        else:

            job_title = request.form.get('job_title', '').strip()
            company = request.form.get('company', '').strip()
            industry = request.form.get('industry', '').strip()
            experience = request.form.get('experience', '')

            if not all([job_title, company, industry, experience]):
                flash('Please complete all professional details.')
                return redirect(url_for('register'))

        flash('Registration details received! Database connection is pending.')
        return redirect(url_for('register'))

    return render_template('register.html')




@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')


@app.route('/matches')
def matches():
    return render_template('matches.html')


if __name__ == '__main__':
    app.run(debug=True)
