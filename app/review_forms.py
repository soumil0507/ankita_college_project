from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, IntegerField, SelectField, DateField, HiddenField, SubmitField
from wtforms.validators import DataRequired, Optional, NumberRange

STATUS_CHOICES = [("draft", "Draft"), ("submitted", "Submitted"), ("finalized", "Finalized")]
RATING_CHOICES = [(str(i), str(i)) for i in range(1, 6)]

class ReviewSelfForm(FlaskForm):
    review_type = HiddenField(default="self")
    period_start = DateField("Period Start", validators=[DataRequired()])
    period_end   = DateField("Period End", validators=[DataRequired()])
    rating = SelectField("Rating (1-5)", choices=RATING_CHOICES, validators=[Optional()])
    strengths = TextAreaField("Strengths", validators=[Optional()])
    improvements = TextAreaField("Improvements", validators=[Optional()])
    goals = TextAreaField("Goals", validators=[Optional()])
    status = SelectField("Status", choices=STATUS_CHOICES, default="draft", validators=[DataRequired()])
    submit = SubmitField("Save")

class ReviewHRForm(FlaskForm):
    review_type = HiddenField(default="hr")
    employee_id = IntegerField("Employee ID", validators=[DataRequired()])
    period_start = DateField("Period Start", validators=[DataRequired()])
    period_end   = DateField("Period End", validators=[DataRequired()])
    rating = SelectField("Rating (1-5)", choices=RATING_CHOICES, validators=[Optional()])
    strengths = TextAreaField("Strengths", validators=[Optional()])
    improvements = TextAreaField("Improvements", validators=[Optional()])
    goals = TextAreaField("Goals", validators=[Optional()])
    status = SelectField("Status", choices=STATUS_CHOICES, default="draft", validators=[DataRequired()])
    submit = SubmitField("Save")
