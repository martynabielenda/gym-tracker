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

    function updateExercises() {
        const selectedCategory = categorySelect.value;

        exerciseSelect.innerHTML = "";

        const placeholder = document.createElement("option");
        placeholder.value = "";

        if (!selectedCategory) {
            placeholder.textContent = "Najpierw wybierz kategorię";
            exerciseSelect.appendChild(placeholder);
            exerciseSelect.disabled = true;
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
    }

    categorySelect.addEventListener("change", updateExercises);

    updateExercises();
});