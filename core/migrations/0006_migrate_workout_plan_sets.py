
from django.db import migrations


def migrate_plan_sets(apps, schema_editor):
    WorkoutPlanExercise = apps.get_model("core", "WorkoutPlanExercise")
    WorkoutPlanSet = apps.get_model("core", "WorkoutPlanSet")

    for plan_exercise in WorkoutPlanExercise.objects.all().iterator():
        number_of_sets = plan_exercise.sets or 1
        repetitions = plan_exercise.repetitions or 10

        for set_number in range(1, number_of_sets + 1):
            WorkoutPlanSet.objects.create(
                workout_plan_exercise_id=plan_exercise.id,
                set_number=set_number,
                repetitions=repetitions,
                suggested_weight=plan_exercise.suggested_weight,
            )


def reverse_migrate_plan_sets(apps, schema_editor):
    WorkoutPlanSet = apps.get_model("core", "WorkoutPlanSet")
    WorkoutPlanSet.objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0005_workoutplanset"),
    ]

    operations = [
        migrations.RunPython(
            migrate_plan_sets,
            reverse_migrate_plan_sets,
        ),
    ]
