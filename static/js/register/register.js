// Register feature JS — owned by this feature only.
document.addEventListener("DOMContentLoaded", function () {
    const usernameField = document.getElementById("username");
    if (usernameField) {
        usernameField.focus();
    }

    const role = document.getElementById("role");
    const station = document.getElementById("station");
    const barangay = document.getElementById("barangay");
    if (!role || !station || !barangay) {
        return;
    }

    // Show a dropdown only when the chosen role needs it
    function toggle(select, show) {
        select.closest(".field").style.display = show ? "" : "none";
        select.required = show;
    }

    function update() {
        toggle(station, role.value === "officer");
        toggle(barangay, role.value === "barangay_desk");
    }

    role.addEventListener("change", update);
    update();
});