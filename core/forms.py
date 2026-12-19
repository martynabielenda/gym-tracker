
from datetime import date

from django import forms
from django.db import models
from django.forms import inlineformset_factory

from core.models import (
    Workout,
    Exercise,
    ExerciseSet,
    WorkoutExercise,
    WorkoutPlan,
    WorkoutPlanExercise,
    WorkoutPlanSet,
    PlannedWorkout,
)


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

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if not self.instance.pk and not self.initial.get("workout_date"):
            self.initial["workout_date"] = date.today()


class ExerciseForm(forms.ModelForm):
    class Meta:
        model = Exercise
        fields = ["name", "category", "description"]

        widgets = {
            "name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Np. Przysiady ze sztangą"
            }),
            "category": forms.Select(attrs={
                "class": "form-select"
            }),
            "description": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "Opis ćwiczenia (opcjonalnie)"
            }),
        }


class ExerciseSetForm(forms.ModelForm):
    class Meta:
        model = ExerciseSet
        fields = [
            "repetitions",
            "weight",
            "no_additional_weight"
        ]

        widgets = {
            "repetitions": forms.NumberInput(attrs={
                "class": "form-control",
                "min": "1",
                "placeholder": "Liczba powtórzeń"
            }),
            "weight": forms.NumberInput(attrs={
                "class": "form-control",
                "min": "0",
                "step": "0.5",
                "placeholder": "Ciężar w kg"
            }),
            "no_additional_weight": forms.CheckboxInput(attrs={
                "class": "form-check-input"
            }),
        }

    def clean(self):
        cleaned_data = super().clean()

        no_weight = cleaned_data.get("no_additional_weight")
        weight = cleaned_data.get("weight")

        if no_weight:
            cleaned_data["weight"] = None
        elif weight is None:
            self.add_error(
                "weight",
                "Podaj ciężar lub zaznacz brak dodatkowego obciążenia."
            )

        return cleaned_data


class WorkoutExerciseForm(forms.ModelForm):
    class Meta:
        model = WorkoutExercise
        fields = ["exercise", "notes"]

        widgets = {
            "exercise": forms.Select(attrs={
                "class": "form-select"
            }),
            "notes": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 2,
                "placeholder": "Notatki do ćwiczenia (opcjonalnie)"
            }),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop("user")
        super().__init__(*args, **kwargs)

        self.fields["exercise"].queryset = Exercise.objects.filter(
            models.Q(user__isnull=True) |
            models.Q(user=user)
        ).select_related("category").order_by("category__name", "name")


class WorkoutPlanForm(forms.ModelForm):
    class Meta:
        model = WorkoutPlan
        fields = ["name", "description"]

        widgets = {
            "name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Np. Plan treningowy Push"
            }),
            "description": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "Opis planu (opcjonalnie)"
            }),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)

    def clean_name(self):
        name = self.cleaned_data["name"].strip()

        if not self.user:
            raise forms.ValidationError(
                "Nie udało się ustalić użytkownika."
            )

        existing_plans = WorkoutPlan.objects.filter(
            user=self.user,
            name__iexact=name,
        )

        if self.instance.pk:
            existing_plans = existing_plans.exclude(
                pk=self.instance.pk
            )

        if existing_plans.exists():
            raise forms.ValidationError(
                "Masz już plan treningowy o tej nazwie. Wybierz inną nazwę."
            )

        return name



class WorkoutPlanExerciseForm(forms.ModelForm):
    class Meta:
        model = WorkoutPlanExercise
        fields = ["exercise", "notes"]

        widgets = {
            "exercise": forms.Select(attrs={
                "class": "form-select"
            }),
            "notes": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 2,
                "placeholder": "Notatki do ćwiczenia (opcjonalnie)"
            }),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop("user")
        super().__init__(*args, **kwargs)

        self.fields["exercise"].queryset = Exercise.objects.filter(
            models.Q(user__isnull=True) |
            models.Q(user=user)
        ).select_related("category").order_by(
            "category__name",
            "name"
        )


class WorkoutPlanSetForm(forms.ModelForm):
    class Meta:
        model = WorkoutPlanSet
        fields = ["repetitions", "suggested_weight"]

        widgets = {
            "repetitions": forms.NumberInput(attrs={
                "class": "form-control",
                "min": "1",
                "placeholder": "Liczba powtórzeń"
            }),
            "suggested_weight": forms.NumberInput(attrs={
                "class": "form-control",
                "min": "0",
                "step": "0.5",
                "placeholder": "Ciężar w kg (opcjonalnie)"
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if not self.instance.pk:
            self.initial["repetitions"] = None
            self.fields["repetitions"].initial = None


WorkoutPlanSetFormSet = inlineformset_factory(
    WorkoutPlanExercise,
    WorkoutPlanSet,
    form=WorkoutPlanSetForm,
    extra=0,
    can_delete=True,
    min_num=1,
    validate_min=True,
)


class PlannedWorkoutForm(forms.ModelForm):
    class Meta:
        model = PlannedWorkout
        fields = [
            "workout_plan",
            "date",
            "time",
            "location",
            "notes",
            "status",
        ]

        widgets = {
            "workout_plan": forms.Select(attrs={
                "class": "form-select"
            }),
            "date": forms.DateInput(attrs={
                "class": "form-control",
                "type": "date"
            }),
            "time": forms.TimeInput(attrs={
                "class": "form-control",
                "type": "time"
            }),
            "location": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Np. Siłownia, dom, park"
            }),
            "notes": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "Dodatkowe informacje (opcjonalnie)"
            }),
            "status": forms.Select(attrs={
                "class": "form-select"
            }),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop("user")
        super().__init__(*args, **kwargs)

        self.fields["workout_plan"].queryset = WorkoutPlan.objects.filter(
            user=user
        ).order_by("name")

        if not self.instance.pk and not self.initial.get("date"):
            self.initial["date"] = date.today()
