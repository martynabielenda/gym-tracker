const addExerciseButton = document.getElementById("add-exercise");
const exercisesContainer = document.getElementById("exercises-container");
const exerciseOptionsTemplate = document.getElementById("exercise-options-template");
const categoryOptionsTemplate = document.getElementById("category-options-template");

let exerciseCounter = 0;

addExerciseButton.addEventListener("click", function () {
    const exerciseId = exerciseCounter++;

    const exerciseCard = document.createElement("div");
    exerciseCard.classList.add("card", "mb-4", "exercise-card");
    exerciseCard.dataset.exerciseId = exerciseId;

    exerciseCard.innerHTML = `
        <div class="card-body">

            <div class="d-flex justify-content-between align-items-center mb-3">
                <h5></h5>

                <button type="button"
                        class="btn btn-outline-danger btn-sm remove-exercise">
                    Usuń ćwiczenie
                </button>
            </div>

            <div class="mb-3">
                <label class="form-label">Wybierz kategorię</label>

                <select class="form-select category-select" required>
                    <option value="">Wybierz kategorię</option>
                </select>
            </div>

            <div class="mb-3">
                <label class="form-label">Wybierz ćwiczenie</label>

                <select name="exercise_${exerciseId}"
                        class="form-select exercise-select"
                        required
                        disabled>
                    <option value="">Najpierw wybierz kategorię</option>
                </select>
            </div>

            <div class="mb-3">
                <label class="form-label">Notatki do ćwiczenia</label>

                <textarea name="exercise_notes_${exerciseId}"
                          class="form-control"
                          rows="2"
                          placeholder="Opcjonalne notatki"></textarea>
            </div>

            <div class="sets-container"></div>

            <button type="button"
                    class="btn btn-outline-success btn-sm add-set">
                + Dodaj serię
            </button>

        </div>
    `;

    const categorySelect = exerciseCard.querySelector(".category-select");
    const exerciseSelect = exerciseCard.querySelector(".exercise-select");

    categorySelect.appendChild(
        categoryOptionsTemplate.content.cloneNode(true)
    );

    exercisesContainer.appendChild(exerciseCard);

    categorySelect.addEventListener("change", function () {
        const selectedCategory = categorySelect.value;

        exerciseSelect.innerHTML = "";

        const placeholder = document.createElement("option");
        placeholder.value = "";
        placeholder.textContent = selectedCategory
            ? "Wybierz ćwiczenie"
            : "Najpierw wybierz kategorię";

        exerciseSelect.appendChild(placeholder);

        if (!selectedCategory) {
            exerciseSelect.disabled = true;
            exerciseCard.dataset.measurementType = "";
            exerciseCard.querySelector(".sets-container").innerHTML = "";
            return;
        }

        const allExercises =
            exerciseOptionsTemplate.content.querySelectorAll("option");

        allExercises.forEach(function (option) {
            if (option.dataset.category === selectedCategory) {
                exerciseSelect.appendChild(option.cloneNode(true));
            }
        });

        exerciseSelect.disabled = false;
        exerciseCard.dataset.measurementType = "";
        exerciseCard.querySelector(".sets-container").innerHTML = "";
    });

    exerciseSelect.addEventListener("change", function () {
        const selectedOption =
            exerciseSelect.options[exerciseSelect.selectedIndex];

        const measurementType =
            selectedOption.dataset.measurementType || "";

        exerciseCard.dataset.measurementType = measurementType;

        const setsContainer = exerciseCard.querySelector(".sets-container");
        setsContainer.innerHTML = "";
        setsContainer.dataset.nextSetId = "0";

        if (exerciseSelect.value) {
            addSet(exerciseCard);
        }
    });

    exerciseCard.querySelector(".remove-exercise").addEventListener(
        "click",
        function () {
            exerciseCard.remove();
            updateExerciseNumbers();
        }
    );

    exerciseCard.querySelector(".add-set").addEventListener(
        "click",
        function () {
            if (!exerciseCard.dataset.measurementType) {
                alert("Najpierw wybierz ćwiczenie.");
                return;
            }

            addSet(exerciseCard);
        }
    );

    updateExerciseNumbers();
});


function addSet(exerciseCard) {
    const setsContainer = exerciseCard.querySelector(".sets-container");
    const exerciseId = exerciseCard.dataset.exerciseId;
    const measurementType = exerciseCard.dataset.measurementType;

    if (!measurementType) {
        return;
    }

    const setId = Number(setsContainer.dataset.nextSetId || "0");
    setsContainer.dataset.nextSetId = String(setId + 1);

    const setRow = document.createElement("div");
    setRow.classList.add("card", "card-body", "mb-3", "set-row");

    let fieldsHTML = "";

    if (measurementType === "strength") {
        fieldsHTML = `
            <div class="row g-3">
                <div class="col-md-4">
                    <label class="form-label">Powtórzenia</label>
                    <input type="number"
                           name="repetitions_${exerciseId}_${setId}"
                           class="form-control"
                           min="1"
                           required
                           placeholder="Liczba powtórzeń">
                </div>

                <div class="col-md-4">
                    <label class="form-label">Ciężar (kg)</label>
                    <input type="number"
                           name="weight_${exerciseId}_${setId}"
                           class="form-control weight-input"
                           min="0"
                           step="0.01"
                           placeholder="Np. 40">
                </div>

                <div class="col-md-4 d-flex align-items-end">
                    <div class="form-check mb-2">
                        <input type="checkbox"
                               name="no_additional_weight_${exerciseId}_${setId}"
                               class="form-check-input no-additional-weight-input">

                        <label class="form-check-label">
                            Bez dodatkowego ciężaru
                        </label>
                    </div>
                </div>
            </div>
        `;
    }

    if (measurementType === "time") {
        fieldsHTML = `
            <div class="row g-3">
                <div class="col-md-6">
                    <label class="form-label">Czas (sekundy)</label>
                    <input type="number"
                           name="duration_seconds_${exerciseId}_${setId}"
                           class="form-control"
                           min="1"
                           required
                           placeholder="Np. 60">
                </div>
            </div>
        `;
    }

    if (measurementType === "cardio") {
        fieldsHTML = `
            <div class="row g-3">
                <div class="col-md-4">
                    <label class="form-label">Czas (minuty)</label>
                    <input type="number"
                           name="duration_minutes_${exerciseId}_${setId}"
                           class="form-control"
                           min="1"
                           placeholder="Np. 30">
                </div>

                <div class="col-md-4">
                    <label class="form-label">Dystans (km)</label>
                    <input type="number"
                           name="distance_km_${exerciseId}_${setId}"
                           class="form-control"
                           min="0"
                           step="0.01"
                           placeholder="Np. 5">
                </div>

                <div class="col-md-4">
                    <label class="form-label">Prędkość (km/h)</label>
                    <input type="number"
                           name="speed_kmh_${exerciseId}_${setId}"
                           class="form-control"
                           min="0"
                           step="0.01"
                           placeholder="Np. 10">
                </div>

                <div class="col-md-4">
                    <label class="form-label">Nachylenie (%)</label>
                    <input type="number"
                           name="incline_percent_${exerciseId}_${setId}"
                           class="form-control"
                           min="0"
                           step="0.01"
                           placeholder="Np. 5">
                </div>

                <div class="col-md-4">
                    <label class="form-label">Poziom urządzenia</label>
                    <input type="number"
                           name="equipment_level_${exerciseId}_${setId}"
                           class="form-control"
                           min="0"
                           placeholder="Np. 7">
                </div>

                <div class="col-md-4">
                    <label class="form-label">Piętra</label>
                    <input type="number"
                           name="floors_${exerciseId}_${setId}"
                           class="form-control"
                           min="0"
                           placeholder="Np. 12">
                </div>
            </div>
        `;
    }

    setRow.innerHTML = `
        <div class="d-flex justify-content-between align-items-center mb-3">
            <strong class="set-label"></strong>

            <button type="button"
                    class="btn btn-outline-danger btn-sm remove-set">
                Usuń serię
            </button>
        </div>

        ${fieldsHTML}
    `;

    setsContainer.appendChild(setRow);

    const checkbox = setRow.querySelector(".no-additional-weight-input");
    const weightInput = setRow.querySelector(".weight-input");

    if (checkbox && weightInput) {
        checkbox.addEventListener("change", function () {
            weightInput.disabled = checkbox.checked;
            weightInput.required = !checkbox.checked;

            if (checkbox.checked) {
                weightInput.value = "";
            }
        });
    }

    setRow.querySelector(".remove-set").addEventListener(
        "click",
        function () {
            setRow.remove();
            updateSetNumbers(setsContainer);
        }
    );

    updateSetNumbers(setsContainer);
}


function updateSetNumbers(setsContainer) {
    const sets = setsContainer.querySelectorAll(".set-row");

    sets.forEach((set, index) => {
        set.querySelector(".set-label").textContent =
            `Seria ${index + 1}`;
    });
}


function updateExerciseNumbers() {
    const cards =
        exercisesContainer.querySelectorAll(".exercise-card");

    cards.forEach((card, index) => {
        card.querySelector("h5").textContent =
            `Ćwiczenie ${index + 1}`;
    });
}
