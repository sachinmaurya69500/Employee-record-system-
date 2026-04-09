document.addEventListener("DOMContentLoaded", () => {
  setupEmployeeFormValidation("addEmployeeForm");
  setupEmployeeFormValidation("editEmployeeForm");
  setupEditModal();
});

function setupEditModal() {
  const editButtons = document.querySelectorAll(".edit-employee-btn");
  const editForm = document.getElementById("editEmployeeForm");
  if (!editButtons.length || !editForm) {
    return;
  }

  editButtons.forEach((button) => {
    button.addEventListener("click", () => {
      const id = button.dataset.employeeId;
      editForm.action = `/employees/${id}/edit`;

      setField(editForm, "full_name", button.dataset.fullName || "");
      setField(editForm, "email", button.dataset.email || "");
      setField(editForm, "department", button.dataset.department || "");
      setField(editForm, "job_title", button.dataset.jobTitle || "");
      setField(editForm, "salary", button.dataset.salary || "");
      setField(editForm, "date_of_joining", button.dataset.dateOfJoining || "");
      setField(editForm, "profile_picture_url", button.dataset.profilePictureUrl || "");
    });
  });
}

function setField(form, name, value) {
  const field = form.querySelector(`[name="${name}"]`);
  if (field) {
    field.value = value;
    field.classList.remove("is-invalid");
  }
}

function setupEmployeeFormValidation(formId) {
  const form = document.getElementById(formId);
  if (!form) {
    return;
  }

  form.addEventListener("submit", (event) => {
    const emailField = form.querySelector('[name="email"]');
    const salaryField = form.querySelector('[name="salary"]');

    const emailValid = validateEmail(emailField);
    const salaryValid = validateSalary(salaryField);

    if (!emailValid || !salaryValid) {
      event.preventDefault();
      event.stopPropagation();
    }
  });
}

function validateEmail(field) {
  if (!field) {
    return true;
  }

  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  const isValid = emailRegex.test(field.value.trim());
  toggleValidity(field, isValid);
  return isValid;
}

function validateSalary(field) {
  if (!field) {
    return true;
  }

  const value = field.value.trim();
  const numericValue = Number(value);
  const isValid = value !== "" && Number.isFinite(numericValue) && numericValue >= 0;
  toggleValidity(field, isValid);
  return isValid;
}

function toggleValidity(field, valid) {
  field.classList.toggle("is-invalid", !valid);
}
