from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField
from wtforms.validators import DataRequired, Email, Length, EqualTo
from wtforms import DateField, TimeField, TextAreaField, SelectField, IntegerField

class RegisterForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=255)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=8, max=128)])
    confirm = PasswordField("Confirm Password", validators=[DataRequired(), EqualTo("password")])
    submit = SubmitField("Register")

class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=255)])
    password = PasswordField("Password", validators=[DataRequired()])
    remember = BooleanField("Remember me")
    submit = SubmitField("Log In")

class EmployeeForm(FlaskForm):
    first_name = StringField("First Name", validators=[DataRequired(), Length(max=120)])
    last_name = StringField("Last Name", validators=[DataRequired(), Length(max=120)])
    employee_code = StringField("Employee Code", validators=[DataRequired(), Length(max=50)])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=255)])
    department = StringField("Department", validators=[Length(max=120)])
    designation = StringField("Designation", validators=[Length(max=120)])
    date_joined = DateField("Date Joined", format="%Y-%m-%d")
    is_active = BooleanField("Active")
    submit = SubmitField("Save")

class AttendanceForm(FlaskForm):
    employee_id = IntegerField("Employee ID", validators=[DataRequired()])
    work_date = DateField("Work Date", format="%Y-%m-%d")
    check_in = TimeField("Check In", format="%H:%M", validators=[])
    check_out = TimeField("Check Out", format="%H:%M", validators=[])
    status = SelectField("Status", choices=[("Present","Present"),("Absent","Absent"),("Leave","Leave"),("Holiday","Holiday")])
    notes = TextAreaField("Notes", validators=[Length(max=255)])
    submit = SubmitField("Save")