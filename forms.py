from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, SelectField, DateField, FloatField, TextAreaField
from wtforms.validators import DataRequired, Length, NumberRange

class LoginForm(FlaskForm):
    username = StringField("Username", validators=[DataRequired(), Length(max=80)])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Log In")

class NewRequestForm(FlaskForm):
    kind = SelectField("Leave Type", choices=[("annual","Annual"),("sick","Sick")], validators=[DataRequired()])
    mode = SelectField("Request Mode", choices=[("hourly","Hourly"),("day","Full Day")], default="hourly", validators=[DataRequired()])
    start_date = DateField("Start Date", validators=[DataRequired()])
    end_date = DateField("End Date", validators=[DataRequired()])
    hours = FloatField("Hours (if Hourly) or Total Hours (if Day mode)", validators=[NumberRange(min=0.25)], default=8.0)
    reason = TextAreaField("Reason", validators=[Length(max=1000)])
    submit = SubmitField("Submit Request")
