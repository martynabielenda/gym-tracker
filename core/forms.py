from django import forms
from core.models import Workout


class WorkoutForm(forms.ModelForm):
    class Meta:
        model = Workout
        fields = ["name", "workout_date", "duration", "notes"]

        widgets = {
            "name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Np. Trening siłowy"
            }),
            "workout_date": forms.DateInput(attrs={
                "class": "form-control",
                "type": "date"
            }),
            "duration": forms.NumberInput(attrs={
                "class": "form-control",
                "placeholder": "Czas w minutach",
                "min": "1"
            }),
            "notes": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "Dodatkowe informacje..."
            }),
        }