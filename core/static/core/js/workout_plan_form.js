document.addEventListener("DOMContentLoaded", function () {
    const categorySelect = document.getElementById("category-select");
    const exerciseSelect = document.getElementById("id_exercise");
    const exerciseTemplate = document.getElementById("plan-exercise-options");

    if (!categorySelect || !exerciseSelect || !exerciseTemplate) {
        console.error("Nie znaleziono wymaganych elementów formularza planu treningowego.");
        return;
    }

    const allExercises = Array.from(
        exerciseTemplate.content.querySelectorAll("option")
    );

    function updateSetFields() {
        const selectedOption = exerciseSelect.selectedOptions[0];
        const measurementType = selectedOption
            ? selectedOption.dataset.measurementType
            : null;

        document.querySelectorAll("[data-set-field]").forEach(function (wrapper) {
            const fieldName = wrapper.dataset.setField;

            let shouldShow = false;

            if (measurementType === "strength") {
                shouldShow = [
                    "repetitions",
                    "suggested_weight"
                ].includes(fieldName);
            } else if (measurementType === "time") {
                shouldShow = [
                    "duration_seconds"
                ].includes(fieldName);
            } else if (measurementType === "cardio") {
                shouldShow = [
                    "duration_minutes",
                    "distance_km",
                    "speed_kmh",
                    "incline_percent",
                    "equipment_level",
                    "floors"
                ].includes(fieldName);
            }

            wrapper.hidden = !shouldShow;

            const input = wrapper.querySelector("input, select, textarea");

            if (input) {
                input.disabled = !shouldShow;
                input.required = false;
            }
        });
    }

    function updateExercises() {
        const selectedCategory = categorySelect.value;

        exerciseSelect.innerHTML = "";

        const placeholder = document.createElement("option");
        placeholder.value = "";

        if (!selectedCategory) {
            placeholder.textContent = "Najpierw wybierz kategorię";
            exerciseSelect.appendChild(placeholder);
            exerciseSelect.disabled = true;
            updateSetFields();
            return;
        }

        placeholder.textContent = "Wybierz ćwiczenie";
        exerciseSelect.appendChild(placeholder);

        const matchingExercises = allExercises.filter(function (option) {
            return option.dataset.category === selectedCategory;
        });

        matchingExercises.forEach(function (option) {
            exerciseSelect.appendChild(option.cloneNode(true));
        });

        exerciseSelect.disabled = matchingExercises.length === 0;

        if (matchingExercises.length === 0) {
            placeholder.textContent = "Brak ćwiczeń w tej kategorii";
        }

        updateSetFields();
    }

    categorySelect.addEventListener("change", updateExercises);
    exerciseSelect.addEventListener("change", updateSetFields);

    updateExercises();
});
