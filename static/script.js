// Ask for confirmation before deleting an employee
document.querySelectorAll(".delete-form").forEach(function (form) {
  form.addEventListener("submit", function (event) {
    if (!confirm("Are you sure you want to delete this employee?")) {
      event.preventDefault();
    }
  });
});

// Simple client side check: join date cannot be in the future
var form = document.getElementById("employee-form");
if (form) {
  form.addEventListener("submit", function (event) {
    var joinDate = form.querySelector("[name=join_date]").value;
    if (joinDate && new Date(joinDate) > new Date()) {
      alert("Join date cannot be in the future.");
      event.preventDefault();
    }
  });
}
