from datetime import date

from django import forms
from django.db import models
from django.forms import inlineformset_factory

from core.models import (
    Workout,
    Exercise,
    Category,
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
        fields = [
            "name",
            "category",
            "measurement_type",
            "description",
        ]

        widgets = {
            "name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Np. Przysiady ze sztangą"
            }),
            "category": forms.Select(attrs={
                "class": "form-select"
            }),
            "measurement_type": forms.Select(attrs={
                "class": "form-select"
            }),
            "description": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "Opis ćwiczenia (opcjonalnie)"
            }),
        }

        labels = {
            "measurement_type": "Rodzaj pomiaru",
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)

        if self.user is not None:
            self.fields["category"].queryset = (
                self.fields["category"].queryset.filter(
                    models.Q(user__isnull=True) |
                    models.Q(user=self.user)
                ).order_by("name")
            )
        else:
            self.fields["category"].queryset = (
                self.fields["category"].queryset.filter(
                    user__isnull=True
                ).order_by("name")
            )

class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name", "description"]

        widgets = {
            "name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Np. Trening funkcjonalny",
            }),
            "description": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 2,
                "placeholder": "Opis kategorii (opcjonalnie)",
            }),
        }

        labels = {
            "name": "Nazwa kategorii",
            "description": "Opis",
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)

    def clean_name(self):
        name = self.cleaned_data["name"].strip()

        if not name:
            raise forms.ValidationError("Podaj nazwę kategorii.")

        if self.user is None:
            raise forms.ValidationError(
                "Nie udało się ustalić użytkownika."
            )

        existing = Category.objects.filter(
            user=self.user,
            name__iexact=name,
        )

        if existing.exists():
            raise forms.ValidationError(
                "Masz już własną kategorię o tej nazwie."
            )

        return name

class ExerciseSetForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        self.exercise = kwargs.pop("exercise", None)
        super().__init__(*args, **kwargs)

        if self.exercise is None and self.instance.pk:
            self.exercise = self.instance.workout_exercise.exercise

        self.measurement_type = (
            self.exercise.measurement_type
            if self.exercise
            else "strength"
        )

    class Meta:
        model = ExerciseSet
        fields = [
            "repetitions",
            "weight",
            "no_additional_weight",
            "duration_seconds",
            "duration_minutes",
            "distance_km",
            "speed_kmh",
            "incline_percent",
            "equipment_level",
            "floors",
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
            "duration_seconds": forms.NumberInput(attrs={
                "class": "form-control",
                "min": "1",
                "placeholder": "Czas w sekundach"
            }),
            "duration_minutes": forms.NumberInput(attrs={
                "class": "form-control",
                "min": "1",
                "placeholder": "Czas w minutach"
            }),
            "distance_km": forms.NumberInput(attrs={
                "class": "form-control",
                "min": "0",
                "step": "0.01",
                "placeholder": "Dystans w km"
            }),
            "speed_kmh": forms.NumberInput(attrs={
                "class": "form-control",
                "min": "0",
                "step": "0.01",
                "placeholder": "Prędkość w km/h"
            }),
            "incline_percent": forms.NumberInput(attrs={
                "class": "form-control",
                "min": "0",
                "step": "0.01",
                "placeholder": "Nachylenie w %"
            }),
            "equipment_level": forms.NumberInput(attrs={
                "class": "form-control",
                "min": "0",
                "placeholder": "Poziom urządzenia"
            }),
            "floors": forms.NumberInput(attrs={
                "class": "form-control",
                "min": "0",
                "placeholder": "Liczba pięter"
            }),
        }

    def clean(self):
        cleaned_data = super().clean()

        measurement_type = self.measurement_type

        if measurement_type == "strength":
            repetitions = cleaned_data.get("repetitions")
            no_weight = cleaned_data.get("no_additional_weight")
            weight = cleaned_data.get("weight")

            if repetitions is None:
                self.add_error(
                    "repetitions",
                    "Podaj liczbę powtórzeń."
                )

            if no_weight:
                cleaned_data["weight"] = None
            elif weight is None:
                self.add_error(
                    "weight",
                    "Podaj ciężar lub zaznacz brak dodatkowego obciążenia."
                )

            cleaned_data["duration_seconds"] = None
            cleaned_data["duration_minutes"] = None
            cleaned_data["distance_km"] = None
            cleaned_data["speed_kmh"] = None
            cleaned_data["incline_percent"] = None
            cleaned_data["equipment_level"] = None
            cleaned_data["floors"] = None

        elif measurement_type == "time":
            if cleaned_data.get("duration_seconds") is None:
                self.add_error(
                    "duration_seconds",
                    "Podaj czas trwania ćwiczenia w sekundach."
                )

            cleaned_data["repetitions"] = None
            cleaned_data["weight"] = None
            cleaned_data["no_additional_weight"] = False
            cleaned_data["duration_minutes"] = None
            cleaned_data["distance_km"] = None
            cleaned_data["speed_kmh"] = None
            cleaned_data["incline_percent"] = None
            cleaned_data["equipment_level"] = None
            cleaned_data["floors"] = None

        elif measurement_type == "cardio":
            cardio_fields = [
                "duration_minutes",
                "distance_km",
                "speed_kmh",
                "incline_percent",
                "equipment_level",
                "floors",
            ]

            has_cardio_value = any(
                cleaned_data.get(field_name) is not None
                for field_name in cardio_fields
            )

            if not has_cardio_value:
                self.add_error(
                    None,
                    "Podaj przynajmniej jeden parametr cardio."
                )

            cleaned_data["repetitions"] = None
            cleaned_data["weight"] = None
            cleaned_data["no_additional_weight"] = False
            cleaned_data["duration_seconds"] = None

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
    def __init__(self, *args, **kwargs):
        self.measurement_type = kwargs.pop(
            "measurement_type",
            "strength"
        )
        super().__init__(*args, **kwargs)

        if not self.instance.pk:
            self.initial["repetitions"] = None
            self.fields["repetitions"].initial = None

    class Meta:
        model = WorkoutPlanSet
        fields = [
            "repetitions",
            "suggested_weight",
            "duration_seconds",
            "duration_minutes",
            "distance_km",
            "speed_kmh",
            "incline_percent",
            "equipment_level",
            "floors",
        ]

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
            "duration_seconds": forms.NumberInput(attrs={
                "class": "form-control",
                "min": "1",
                "placeholder": "Czas w sekundach"
            }),
            "duration_minutes": forms.NumberInput(attrs={
                "class": "form-control",
                "min": "1",
                "placeholder": "Czas w minutach"
            }),
            "distance_km": forms.NumberInput(attrs={
                "class": "form-control",
                "min": "0",
                "step": "0.01",
                "placeholder": "Dystans w km"
            }),
            "speed_kmh": forms.NumberInput(attrs={
                "class": "form-control",
                "min": "0",
                "step": "0.01",
                "placeholder": "Prędkość w km/h"
            }),
            "incline_percent": forms.NumberInput(attrs={
                "class": "form-control",
                "min": "0",
                "step": "0.01",
                "placeholder": "Nachylenie w %"
            }),
            "equipment_level": forms.NumberInput(attrs={
                "class": "form-control",
                "min": "0",
                "placeholder": "Poziom urządzenia"
            }),
            "floors": forms.NumberInput(attrs={
                "class": "form-control",
                "min": "0",
                "placeholder": "Liczba pięter"
            }),
        }

    def clean(self):
        cleaned_data = super().clean()

        measurement_type = self.measurement_type

        if measurement_type == "strength":
            if cleaned_data.get("repetitions") is None:
                self.add_error(
                    "repetitions",
                    "Podaj docelową liczbę powtórzeń."
                )

            cleaned_data["duration_seconds"] = None
            cleaned_data["duration_minutes"] = None
            cleaned_data["distance_km"] = None
            cleaned_data["speed_kmh"] = None
            cleaned_data["incline_percent"] = None
            cleaned_data["equipment_level"] = None
            cleaned_data["floors"] = None

        elif measurement_type == "time":
            if cleaned_data.get("duration_seconds") is None:
                self.add_error(
                    "duration_seconds",
                    "Podaj docelowy czas ćwiczenia w sekundach."
                )

            cleaned_data["repetitions"] = None
            cleaned_data["suggested_weight"] = None
            cleaned_data["duration_minutes"] = None
            cleaned_data["distance_km"] = None
            cleaned_data["speed_kmh"] = None
            cleaned_data["incline_percent"] = None
            cleaned_data["equipment_level"] = None
            cleaned_data["floors"] = None

        elif measurement_type == "cardio":
            cardio_fields = [
                "duration_minutes",
                "distance_km",
                "speed_kmh",
                "incline_percent",
                "equipment_level",
                "floors",
            ]

            has_cardio_value = any(
                cleaned_data.get(field_name) is not None
                for field_name in cardio_fields
            )

            if not has_cardio_value:
                self.add_error(
                    None,
                    "Podaj przynajmniej jeden docelowy parametr cardio."
                )

            cleaned_data["repetitions"] = None
            cleaned_data["suggested_weight"] = None
            cleaned_data["duration_seconds"] = None

        return cleaned_data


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
